import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np
import os

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def create_ev_ebitda_chart(ticker, company_id, save_dir='charts'):
    """Create 10-year EV/EBITDA chart for a company"""
    
    print(f"  Creating chart for {ticker}...", end='')
    
    # Get all required data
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
        .limit(3000) \
        .execute()
    
    if not market_data.data or not ltm_data.data:
        print(f" ⚠️ Insufficient data")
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
    
    quarter_dates = sorted(set(shares_by_quarter.keys()) & set(balance_by_quarter.keys()) & set(ltm_by_date.keys()))
    
    if not quarter_dates:
        print(f" ⚠️ No valid quarter data")
        return False
    
    for price_data in market_data.data:
        date_str = price_data['date']
        stock_price = price_data['close']
        
        relevant_quarter = None
        for q_date in reversed(quarter_dates):
            if q_date <= date_str:
                relevant_quarter = q_date
                break
        
        if not relevant_quarter:
            continue
        
        shares = shares_by_quarter.get(relevant_quarter, 0)
        debt = balance_by_quarter[relevant_quarter]['debt']
        cash = balance_by_quarter[relevant_quarter]['cash']
        ltm_ebitda = ltm_by_date.get(relevant_quarter, 0)
        
        if shares <= 0 or ltm_ebitda <= 0:
            continue
        
        market_cap = stock_price * shares
        enterprise_value = market_cap + debt - cash
        ev_ebitda = enterprise_value / ltm_ebitda
        
        # Filter outliers
        if 0 < ev_ebitda < 200:
            dates.append(datetime.strptime(date_str, '%Y-%m-%d'))
            ev_ebitda_values.append(ev_ebitda)
    
    if len(dates) < 100:  # Need at least 100 data points
        print(f" ⚠️ Insufficient data points ({len(dates)})")
        return False
    
    # Create chart
    fig, ax = plt.subplots(figsize=(12, 6))
    
    ax.plot(dates, ev_ebitda_values, color='#1f77b4', linewidth=1.2, alpha=0.9)
    ax.set_ylabel('EV/EBITDA Multiple', fontweight='bold')
    ax.set_title(f'{ticker} - Rolling EV/EBITDA (10Y)', fontweight='bold', fontsize=14)
    ax.grid(True, alpha=0.3)
    
    # Add average line
    avg_multiple = np.mean(ev_ebitda_values)
    ax.axhline(y=avg_multiple, color='red', linestyle='--', alpha=0.7, linewidth=1.5)
    ax.text(dates[0], avg_multiple + 0.5, f'Avg: {avg_multiple:.1f}x', 
             color='red', fontweight='bold', fontsize=9)
    
    # Set reasonable y-axis limits
    y_min = max(0, np.percentile(ev_ebitda_values, 5) - 2)
    y_max = min(100, np.percentile(ev_ebitda_values, 95) + 2)
    ax.set_ylim(y_min, y_max)
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    filename = f'{save_dir}/{ticker}_10yr_ev_ebitda.png'
    plt.savefig(filename, dpi=200, bbox_inches='tight')
    plt.close()
    
    print(f" ✅ Range: {min(ev_ebitda_values):.1f}x-{max(ev_ebitda_values):.1f}x, Avg: {avg_multiple:.1f}x")
    
    return True

# Main execution
print("📊 CREATING 10-YEAR EV/EBITDA CHARTS FOR ALL COMPANIES")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Define all tickers we want to process
all_tickers = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
               'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

# Check which charts already exist
existing_charts = []
if os.path.exists('charts'):
    existing_charts = [f.replace('_10yr_ev_ebitda.png', '') for f in os.listdir('charts') if f.endswith('.png')]

print(f"\nExisting charts: {len(existing_charts)}")
print(f"Total companies: {len(all_tickers)}")
print(f"To process: {len(all_tickers) - len(existing_charts)}\n")

# Process companies
success_count = 0
failed_tickers = []

for ticker in all_tickers:
    if ticker in existing_charts:
        print(f"✓ {ticker} - Already exists")
        success_count += 1
        continue
    
    if ticker in companies:
        company_id = companies[ticker]
        
        # First calculate any missing LTM data
        income_data = supabase.table('financial_statements') \
            .select('period_end, data') \
            .eq('company_id', company_id) \
            .eq('statement_type', 'income') \
            .eq('period_type', 'quarterly') \
            .order('period_end', desc=False) \
            .execute()
        
        if len(income_data.data) >= 4:
            # Calculate LTM for any missing periods
            quarters = income_data.data
            ltm_added = 0
            
            for i in range(3, len(quarters)):
                as_of_date = quarters[i]['period_end']
                
                existing = supabase.table('ltm_time_series') \
                    .select('id') \
                    .eq('company_id', company_id) \
                    .eq('as_of_date', as_of_date) \
                    .execute()
                
                if not existing.data:
                    ltm_revenue = 0
                    ltm_ebitda = 0
                    
                    for j in range(4):
                        q_data = quarters[i-j]['data']
                        ltm_revenue += q_data.get('revenue', 0)
                        ltm_ebitda += q_data.get('ebitda', 0)
                    
                    try:
                        result = supabase.table('ltm_time_series').insert({
                            'company_id': company_id,
                            'as_of_date': as_of_date,
                            'ltm_revenue': ltm_revenue,
                            'ltm_ebitda': ltm_ebitda,
                            'ltm_operating_income': 0,
                            'ltm_net_income': 0,
                            'quarters_included': 4
                        }).execute()
                        ltm_added += 1
                    except:
                        pass
            
            if ltm_added > 0:
                print(f"  {ticker} - Added {ltm_added} LTM records")
        
        # Create chart
        if create_ev_ebitda_chart(ticker, company_id):
            success_count += 1
        else:
            failed_tickers.append(ticker)
    else:
        print(f"✗ {ticker} - Not found in database")
        failed_tickers.append(ticker)

print(f"\n{'=' * 80}")
print(f"✅ Success: {success_count}/{len(all_tickers)} charts created")

if failed_tickers:
    print(f"❌ Failed: {', '.join(failed_tickers)}")

print(f"\nAll charts saved in 'charts' directory")
