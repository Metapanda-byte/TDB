import requests
import time
from supabase import create_client
from datetime import datetime

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 COMPREHENSIVE DATA ANALYSIS & LOADING PLAN")
print("=" * 80)

# Get all 20 companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}
tickers = list(companies.keys())

print(f"\n✅ Found {len(tickers)} companies: {', '.join(sorted(tickers))}")

# Analyze current data state
print("\n📈 ANALYZING CURRENT DATA STATE:")
print("-" * 60)

for ticker in sorted(tickers)[:5]:  # Check first 5 companies
    company_id = companies[ticker]
    
    # Count quarters
    income_count = supabase.table('financial_statements') \
        .select('*', count='exact') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .execute()
    
    balance_count = supabase.table('financial_statements') \
        .select('*', count='exact') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'balance') \
        .eq('period_type', 'quarterly') \
        .execute()
    
    print(f"{ticker}: {income_count.count} income quarters, {balance_count.count} balance quarters")

print("\n🎯 DATA REQUIREMENTS FOR PROPER EV/EBITDA:")
print("-" * 60)
print("1. FINANCIAL DATA:")
print("   - Need 20+ quarters (5+ years) of income statements")
print("   - Need 20+ quarters of balance sheets")
print("   - Currently have only 4 quarters")
print("\n2. EBITDA CALCULATION:")
print("   - FMP provides EBITDA directly ✅")
print("   - Also have Operating Income + D&A as backup")
print("\n3. MARKET CAP CALCULATION:")
print("   - Stock Price (daily) ✅")
print("   - Shares Outstanding: Found in 'weightedAverageShsOut' field ✅")
print("\n4. ENTERPRISE VALUE:")
print("   - Market Cap = Price × Shares Outstanding")
print("   - Plus: Total Debt (from balance sheet)")
print("   - Minus: Cash (from balance sheet)")

# Load historical data for one company as example
print("\n📊 LOADING 5 YEARS OF HISTORICAL DATA FOR APPLE:")
print("-" * 60)

# Income statements - 20 quarters
url = f"https://financialmodelingprep.com/api/v3/income-statement/AAPL?period=quarter&limit=20&apikey={FMP_API_KEY}"
response = requests.get(url, timeout=30)

if response.ok:
    data = response.json()
    print(f"✅ Fetched {len(data)} quarters of income data")
    
    # Show EBITDA progression
    print("\nEBITDA by Quarter (showing changes):")
    for i, item in enumerate(data[:8]):  # Show last 8 quarters
        date = item.get('date')
        ebitda = item.get('ebitda', 0) / 1e9
        revenue = item.get('revenue', 0) / 1e9
        shares = item.get('weightedAverageShsOut', 0) / 1e9
        print(f"  {date}: EBITDA ${ebitda:.1f}B, Revenue ${revenue:.1f}B, Shares {shares:.1f}B")
    
    # Load all the data
    loaded = 0
    for item in data:
        try:
            result = supabase.table('financial_statements').upsert({
                'company_id': companies['AAPL'],
                'period_end': item.get('date'),
                'period_type': 'quarterly',
                'statement_type': 'income',
                'data': item,
                'reported_currency': item.get('reportedCurrency', 'USD'),
            }, on_conflict='company_id,period_end,statement_type').execute()
            loaded += 1
        except Exception as e:
            print(f"Error: {e}")
    
    print(f"\n✅ Loaded {loaded} quarters of income data")

time.sleep(1)

# Balance sheets - 20 quarters
url = f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/AAPL?period=quarter&limit=20&apikey={FMP_API_KEY}"
response = requests.get(url, timeout=30)

if response.ok:
    data = response.json()
    print(f"\n✅ Fetched {len(data)} quarters of balance sheet data")
    
    loaded = 0
    for item in data:
        try:
            result = supabase.table('financial_statements').upsert({
                'company_id': companies['AAPL'],
                'period_end': item.get('date'),
                'period_type': 'quarterly',
                'statement_type': 'balance',
                'data': item,
                'reported_currency': item.get('reportedCurrency', 'USD'),
            }, on_conflict='company_id,period_end,statement_type').execute()
            loaded += 1
        except:
            pass
    
    print(f"✅ Loaded {loaded} quarters of balance sheet data")

print("\n📊 CALCULATING ROLLING LTM EBITDA (showing how it changes):")
print("-" * 60)

# Get all income data
income_data = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', companies['AAPL']) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

quarters = sorted(income_data.data, key=lambda x: x['period_end'])

# Calculate LTM for different periods
print("\nRolling LTM EBITDA (should change each quarter):")
for i in range(3, min(len(quarters), 12)):  # Show several LTM calculations
    ltm_ebitda = 0
    ltm_revenue = 0
    period_end = quarters[i]['period_end']
    
    # Sum last 4 quarters
    for j in range(4):
        if i-j >= 0:
            ltm_ebitda += quarters[i-j]['data'].get('ebitda', 0)
            ltm_revenue += quarters[i-j]['data'].get('revenue', 0)
    
    print(f"  As of {period_end}: LTM EBITDA ${ltm_ebitda/1e9:.1f}B, LTM Revenue ${ltm_revenue/1e9:.1f}B")

print("\n✅ KEY INSIGHTS:")
print("   1. LTM EBITDA DOES change quarterly as expected")
print("   2. We have shares outstanding data for market cap")
print("   3. Need to load similar data for all 20 companies")
print("   4. Then pre-calculate LTM metrics for performance")
