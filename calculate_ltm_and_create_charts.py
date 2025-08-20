import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np
import os

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def calculate_ltm_for_company(ticker, company_id):
    """Calculate LTM metrics for all possible periods"""
    
    # Get all income statements
    income_data = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=False) \
        .execute()
    
    if len(income_data.data) < 4:
        return 0
    
    quarters = income_data.data
    ltm_records = 0
    
    # Calculate LTM for each possible 4-quarter window
    for i in range(3, len(quarters)):
        as_of_date = quarters[i]['period_end']
        
        # Check if LTM already exists
        existing = supabase.table('ltm_time_series') \
            .select('id') \
            .eq('company_id', company_id) \
            .eq('as_of_date', as_of_date) \
            .execute()
        
        if existing.data:
            continue
        
        # Calculate LTM sums
        ltm_revenue = 0
        ltm_ebitda = 0
        ltm_operating_income = 0
        ltm_net_income = 0
        
        # Sum the last 4 quarters
        for j in range(4):
            q_data = quarters[i-j]['data']
            ltm_revenue += q_data.get('revenue', 0)
            ltm_ebitda += q_data.get('ebitda', 0)
            ltm_operating_income += q_data.get('operatingIncome', 0)
            ltm_net_income += q_data.get('netIncome', 0)
        
        # Insert LTM record
        try:
            result = supabase.table('ltm_time_series').insert({
                'company_id': company_id,
                'as_of_date': as_of_date,
                'ltm_revenue': ltm_revenue,
                'ltm_ebitda': ltm_ebitda,
                'ltm_operating_income': ltm_operating_income,
                'ltm_net_income': ltm_net_income,
                'quarters_included': 4
            }).execute()
            ltm_records += 1
        except Exception as e:
            pass
    
    return ltm_records

def create_ev_ebitda_chart(ticker, company_id, save_dir='charts'):
    """Create 10-year EV/EBITDA chart for a company"""
    
    print(f"\n📊 Creating chart for {ticker}...")
    
    # Get all financial data
    income_data = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=False) \
        .execute()
    
    balance_data = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'balance') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=False) \
        .execute()
    
    ltm_data = supabase.table('ltm_time_series') \
        .select('as_of_date, ltm_ebitda') \
        .eq('company_id', company_id) \
        .order('as_of_date', desc=False) \
        .execute()
    
    market_data = supabase.table('market_data') \
        .select('date, close') \
        .eq('company_id', company_id) \
        .gte('date', '2015-01-01') \
        .order('date', desc=False) \
        .execute()
    
    if not market_data.data or not ltm_data.data:
        print(f"  ⚠️ Insufficient data for {ticker}")
        return False
    
    # Create lookups
    shares_by_quarter = {}
    for stmt in income_data.data:
        date = stmt['period_end']
        shares = stmt['data'].get('weightedAverageShsOut', 0)
        if shares > 0:
            shares_by_quarter[date] = shares
    
    balance_by_quarter = {}
    for stmt in balance_data.data:
        date = stmt['period_end']
        balance_by_quarter[date] = {
            'debt': stmt['data'].get('totalDebt', 0),
            'cash': stmt['data'].get('cashAndCashEquivalents', 0)
        }
    
    ltm_by_date = {}
    for record in ltm_data.data:
        ltm_by_date[record['as_of_date']] = record['ltm_ebitda']
    
    # Calculate daily EV/EBITDA
    dates = []
    ev_ebitda_values = []
    ltm_ebitda_values = []
    
    quarter_dates = sorted(set(shares_by_quarter.keys()) & set(balance_by_quarter.keys()) & set(ltm_by_date.keys()))
    
    for price_data in market_data.data:
        date_str = price_data['date']
        stock_price = price_data['close']
        
        # Find relevant quarter
        relevant_quarter = None
        for q_date in reversed(quarter_dates):
            if q_date <= date_str:
                relevant_quarter = q_date
                break
        
        if not relevant_quarter:
            continue
        
        # Get data
        shares = shares_by_quarter.get(relevant_quarter, 0)
        debt = balance_by_quarter[relevant_quarter]['debt']
        cash = balance_by_quarter[relevant_quarter]['cash']
        ltm_ebitda = ltm_by_date.get(relevant_quarter, 0)
        
        if shares <= 0 or ltm_ebitda <= 0:
            continue
        
        # Calculate EV/EBITDA
        market_cap = stock_price * shares
        enterprise_value = market_cap + debt - cash
        ev_ebitda = enterprise_value / ltm_ebitda
        
        dates.append(datetime.strptime(date_str, '%Y-%m-%d'))
        ev_ebitda_values.append(ev_ebitda)
        ltm_ebitda_values.append(ltm_ebitda / 1e9)
    
    if not dates:
        print(f"  ⚠️ No valid data points for {ticker}")
        return False
    
    # Create chart
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)
    
    # EV/EBITDA Multiple
    ax1.plot(dates, ev_ebitda_values, color='#1f77b4', linewidth=1.5, alpha=0.9)
    ax1.set_ylabel('EV/EBITDA Multiple', fontweight='bold', fontsize=12)
    ax1.set_title(f'{ticker} - 10-Year Rolling EV/EBITDA Multiple', fontweight='bold', fontsize=14)
    ax1.grid(True, alpha=0.3)
    
    # Add average line
    avg_multiple = np.mean(ev_ebitda_values)
    ax1.axhline(y=avg_multiple, color='red', linestyle='--', alpha=0.7, linewidth=2)
    ax1.text(dates[0], avg_multiple + 0.5, f'10Y Avg: {avg_multiple:.1f}x', 
             color='red', fontweight='bold', fontsize=10)
    
    # Add min/max markers
    min_idx = np.argmin(ev_ebitda_values)
    max_idx = np.argmax(ev_ebitda_values)
    ax1.plot(dates[min_idx], ev_ebitda_values[min_idx], 'go', markersize=8)
    ax1.plot(dates[max_idx], ev_ebitda_values[max_idx], 'ro', markersize=8)
    
    # LTM EBITDA
    ax2.plot(dates, ltm_ebitda_values, color='#ff7f0e', linewidth=2, alpha=0.9)
    ax2.set_ylabel('LTM EBITDA ($B)', fontweight='bold', fontsize=12)
    ax2.set_xlabel('Date', fontweight='bold', fontsize=12)
    ax2.grid(True, alpha=0.3)
    
    # Format x-axis
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    # Save chart
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    filename = f'{save_dir}/{ticker}_10yr_ev_ebitda.png'
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    
    # Print summary
    print(f"  ✅ Chart created: {filename}")
    print(f"     EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
    print(f"     Average: {avg_multiple:.1f}x")
    print(f"     Current: {ev_ebitda_values[-1]:.1f}x")
    
    return True

# Main execution
print("📊 CALCULATING LTM METRICS AND CREATING 10-YEAR CHARTS")
print("=" * 80)

# Get companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Process first batch of 5 companies
batch1_tickers = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT']

print("\n📈 BATCH 1: Processing first 5 companies")
print("-" * 60)

for ticker in batch1_tickers:
    if ticker in companies:
        company_id = companies[ticker]
        
        # Calculate LTM metrics
        print(f"\n[{ticker}] Calculating LTM metrics...")
        ltm_count = calculate_ltm_for_company(ticker, company_id)
        print(f"  ✅ Added {ltm_count} new LTM records")
        
        # Create chart
        create_ev_ebitda_chart(ticker, company_id)

print("\n✅ Batch 1 complete! Charts saved in 'charts' directory")
print("\nNext: Process remaining companies in batches...")
