import requests
import time
from supabase import create_client
from datetime import datetime

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def load_financial_data(ticker, company_id, statement_type, limit=20):
    """Load financial data using insert instead of upsert to avoid constraint issues"""
    
    endpoint_map = {
        'income': 'income-statement',
        'balance': 'balance-sheet-statement',
        'cashflow': 'cash-flow-statement'
    }
    
    endpoint = endpoint_map.get(statement_type, 'income-statement')
    url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?period=quarter&limit={limit}&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            loaded = 0
            
            for item in data:
                date = item.get('date')
                
                # First check if record exists
                existing = supabase.table('financial_statements') \
                    .select('id') \
                    .eq('company_id', company_id) \
                    .eq('period_end', date) \
                    .eq('statement_type', statement_type) \
                    .execute()
                
                if not existing.data:
                    # Insert new record
                    try:
                        result = supabase.table('financial_statements').insert({
                            'company_id': company_id,
                            'period_end': date,
                            'period_type': 'quarterly',
                            'statement_type': statement_type,
                            'data': item,
                            'reported_currency': item.get('reportedCurrency', 'USD'),
                        }).execute()
                        loaded += 1
                    except Exception as e:
                        print(f"    Insert error: {e}")
                else:
                    # Update existing record
                    try:
                        result = supabase.table('financial_statements') \
                            .update({'data': item}) \
                            .eq('id', existing.data[0]['id']) \
                            .execute()
                        loaded += 1
                    except Exception as e:
                        print(f"    Update error: {e}")
            
            return loaded, len(data)
        else:
            print(f"    API error: {response.status_code}")
            return 0, 0
    except Exception as e:
        print(f"    Request error: {e}")
        return 0, 0

print("📊 LOADING COMPREHENSIVE FINANCIAL DATA FOR ALL COMPANIES")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Sort tickers for consistent processing
tickers = sorted(companies.keys())

print(f"\n✅ Loading data for {len(tickers)} companies")

# Process each company
for i, ticker in enumerate(tickers):
    print(f"\n[{i+1}/{len(tickers)}] Processing {ticker}:")
    company_id = companies[ticker]
    
    # Load income statements (20 quarters)
    print(f"  Loading income statements...")
    income_loaded, income_total = load_financial_data(ticker, company_id, 'income', 20)
    print(f"    ✅ Loaded {income_loaded}/{income_total} quarters")
    
    time.sleep(0.5)  # Rate limiting
    
    # Load balance sheets (20 quarters)
    print(f"  Loading balance sheets...")
    balance_loaded, balance_total = load_financial_data(ticker, company_id, 'balance', 20)
    print(f"    ✅ Loaded {balance_loaded}/{balance_total} quarters")
    
    time.sleep(0.5)  # Rate limiting
    
    # Show sample EBITDA progression for first few companies
    if i < 3:
        # Get income data to show EBITDA changes
        income_data = supabase.table('financial_statements') \
            .select('period_end, data') \
            .eq('company_id', company_id) \
            .eq('statement_type', 'income') \
            .order('period_end', desc=True) \
            .limit(4) \
            .execute()
        
        if income_data.data:
            print(f"  Sample EBITDA by quarter:")
            for stmt in income_data.data:
                date = stmt['period_end']
                ebitda = stmt['data'].get('ebitda', 0) / 1e9
                revenue = stmt['data'].get('revenue', 0) / 1e9
                shares = stmt['data'].get('weightedAverageShsOut', 0) / 1e9
                print(f"    {date}: EBITDA ${ebitda:.1f}B, Revenue ${revenue:.1f}B, Shares {shares:.1f}B")

print("\n✅ DATA LOADING COMPLETE!")
print("\n📊 NEXT STEPS:")
print("1. Pre-calculate LTM metrics for all quarter-end dates")
print("2. Create optimized views for EV/EBITDA calculations")
print("3. Generate rolling EV/EBITDA charts for all 20 companies")
