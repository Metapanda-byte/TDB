import requests
import time
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np
import os

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDA2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def load_historical_data(ticker, company_id):
    """Load 10 years of historical data"""
    print(f"  Loading historical data for {ticker}...")
    
    # Check current coverage
    earliest = supabase.table('financial_statements') \
        .select('period_end') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .order('period_end', desc=False) \
        .limit(1) \
        .execute()
    
    if earliest.data and earliest.data[0]['period_end'] < '2016-01-01':
        print(f"    ✅ Already has sufficient historical data")
        return True
    
    # Load income statements
    url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?period=quarter&limit=40&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            loaded = 0
            
            for item in data:
                date = item.get('date')
                
                existing = supabase.table('financial_statements') \
                    .select('id') \
                    .eq('company_id', company_id) \
                    .eq('period_end', date) \
                    .eq('statement_type', 'income') \
                    .execute()
                
                if not existing.data:
                    try:
                        result = supabase.table('financial_statements').insert({
                            'company_id': company_id,
                            'period_end': date,
                            'period_type': 'quarterly',
                            'statement_type': 'income',
                            'data': item,
                            'reported_currency': item.get('reportedCurrency', 'USD'),
                        }).execute()
                        loaded += 1
                    except:
                        pass
            
            print(f"    ✅ Loaded {loaded} income quarters")
            
            # Load balance sheets
            time.sleep(0.5)
            url = f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/{ticker}?period=quarter&limit=40&apikey={FMP_API_KEY}"
            response = requests.get(url, timeout=30)
            
            if response.ok:
                data = response.json()
                loaded = 0
                
                for item in data:
                    date = item.get('date')
                    
                    existing = supabase.table('financial_statements') \
                        .select('id') \
                        .eq('company_id', company_id) \
                        .eq('period_end', date) \
                        .eq('statement_type', 'balance') \
                        .execute()
                    
                    if not existing.data:
                        try:
                            result = supabase.table('financial_statements').insert({
                                'company_id': company_id,
                                'period_end': date,
                                'period_type': 'quarterly',
                                'statement_type': 'balance',
                                'data': item,
                                'reported_currency': item.get('reportedCurrency', 'USD'),
                            }).execute()
                            loaded += 1
                        except:
                            pass
                
                print(f"    ✅ Loaded {loaded} balance sheets")
                return True
        
    except Exception as e:
        print(f"    ❌ Error: {e}")
        return False

def calculate_ltm_for_company(ticker, company_id):
    """Calculate LTM metrics for all possible periods"""
    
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
    
    for i in range(3, len(quarters)):
        as_of_date = quarters[i]['period_end']
        
        existing = supabase.table('ltm_time_series') \
            .select('id') \
            .eq('company_id', company_id) \
            .eq('as_of_date', as_of_date) \
            .execute()
        
        if existing.data:
            continue
        
        ltm_revenue = 0
        ltm_ebitda = 0
        ltm_operating_income = 0
        ltm_net_income = 0
        
        for j in range(4):
            q_data = quarters[i-j]['data']
            ltm_revenue += q_data.get('revenue', 0)
            ltm_ebitda += q_data.get('ebitda', 0)
            ltm_operating_income += q_data.get('operatingIncome', 0)
            ltm_net_income += q_data.get('netIncome', 0)
        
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
        except:
            pass
    
    return ltm_records

def create_ev_ebitda_chart(ticker, company_id, save_dir='charts'):
    """Create 10-year EV/EBITDA chart for a company"""
    
    print(f"\n📊 Creating chart for {ticker}...")
    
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
        .execute()
    
    if not market_data.data or not ltm_data.data:
        print(f"  ⚠️ Insufficient market data for {ticker}")
        # Try loading recent market data
        print(f"  Attempting to load market data...")
        try:
            url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?from=2015-01-01&to=2025-08-23&apikey={FMP_API_KEY}"
            response = requests.get(url, timeout=30)
            
            if response.ok:
                data = response.json()
                historical = data.get('historical', [])
                loaded = 0
                
                for price_data in historical:
                    try:
                        result = supabase.table('market_data').insert({
                            'company_id': company_id,
                            'date': price_data['date'],
                            'open': price_data.get('open', 0),
                            'high': price_data.get('high', 0),
                            'low': price_data.get('low', 0),
                            'close': price_data.get('close', 0),
                            'volume': price_data.get('volume', 0),
                            'adj_close': price_data.get('adjClose', price_data.get('close', 0))
                        }).execute()
                        loaded += 1
                    except:
                        pass
                
                print(f"    ✅ Loaded {loaded} days of market data")
                
                # Re-fetch market data
                market_data = supabase.table('market_data') \
                    .select('date, close') \
                    .eq('company_id', company_id) \
                    .gte('date', '2015-01-01') \
                    .order('date', desc=False) \
                    .execute()
                    
        except Exception as e:
            print(f"    ❌ Failed to load market data: {e}")
            return False
    
    if not market_data.data or not ltm_data.data:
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
    stock_prices = []
    
    quarter_dates = sorted(set(shares_by_quarter.keys()) & set(balance_by_quarter.keys()) & set(ltm_by_date.keys()))
    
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
        
        # Filter out extreme outliers
        if ev_ebitda > 0 and ev_ebitda < 200:
            dates.append(datetime.strptime(date_str, '%Y-%m-%d'))
            ev_ebitda_values.append(ev_ebitda)
            stock_prices.append(stock_price)
    
    if not dates:
        print(f"  ⚠️ No valid data points for {ticker}")
        return False
    
    # Create chart
    fig, ax = plt.subplots(figsize=(14, 8))
    
    ax.plot(dates, ev_ebitda_values, color='#1f77b4', linewidth=1.5, alpha=0.9)
    ax.set_ylabel('EV/EBITDA Multiple', fontweight='bold', fontsize=12)
    ax.set_xlabel('Date', fontweight='bold', fontsize=12)
    ax.set_title(f'{ticker} - 10-Year Rolling EV/EBITDA Multiple', fontweight='bold', fontsize=14)
    ax.grid(True, alpha=0.3)
    
    # Add average line
    avg_multiple = np.mean(ev_ebitda_values)
    ax.axhline(y=avg_multiple, color='red', linestyle='--', alpha=0.7, linewidth=2)
    ax.text(dates[0], avg_multiple + 0.5, f'10Y Avg: {avg_multiple:.1f}x', 
             color='red', fontweight='bold', fontsize=10)
    
    # Set reasonable y-axis limits
    y_min = max(0, np.percentile(ev_ebitda_values, 5) - 5)
    y_max = min(100, np.percentile(ev_ebitda_values, 95) + 5)
    ax.set_ylim(y_min, y_max)
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    filename = f'{save_dir}/{ticker}_10yr_ev_ebitda.png'
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    
    print(f"  ✅ Chart created: {filename}")
    print(f"     EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
    print(f"     Average: {avg_multiple:.1f}x")
    print(f"     Current: {ev_ebitda_values[-1]:.1f}x")
    
    return True

# Main execution
print("📊 PROCESSING BATCH 2 COMPANIES")
print("=" * 80)

# Get companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Process next batch
batch2_tickers = ['CRM', 'CVX', 'DIS', 'GOOGL', 'GS']

print("\n📈 BATCH 2: Processing next 5 companies")
print("-" * 60)

for ticker in batch2_tickers:
    if ticker in companies:
        company_id = companies[ticker]
        
        print(f"\n[{ticker}] Processing...")
        
        # Load historical data
        load_historical_data(ticker, company_id)
        time.sleep(0.5)
        
        # Calculate LTM metrics
        ltm_count = calculate_ltm_for_company(ticker, company_id)
        print(f"  ✅ Added {ltm_count} new LTM records")
        
        # Create chart
        create_ev_ebitda_chart(ticker, company_id)

print("\n✅ Batch 2 complete!")
print("\nCharts are saved in the 'charts' directory")
