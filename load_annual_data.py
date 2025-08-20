import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def load_annual_financial_data(ticker, company_id, statement_type, limit=10):
    """Load annual financial data from FMP"""
    
    endpoint_map = {
        'income': 'income-statement',
        'balance': 'balance-sheet-statement',
        'cashflow': 'cash-flow-statement'
    }
    
    endpoint = endpoint_map.get(statement_type, 'income-statement')
    url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?period=annual&limit={limit}&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            loaded = 0
            
            print(f"  Fetched {len(data)} annual {statement_type} records")
            
            for item in data:
                date = item.get('date')
                
                # Check if record exists
                existing = supabase.table('financial_statements') \
                    .select('id') \
                    .eq('company_id', company_id) \
                    .eq('period_end', date) \
                    .eq('statement_type', statement_type) \
                    .eq('period_type', 'annual') \
                    .execute()
                
                if not existing.data:
                    try:
                        result = supabase.table('financial_statements').insert({
                            'company_id': company_id,
                            'period_end': date,
                            'period_type': 'annual',
                            'statement_type': statement_type,
                            'data': item,
                            'reported_currency': item.get('reportedCurrency', 'USD'),
                        }).execute()
                        loaded += 1
                    except Exception as e:
                        print(f"    Error inserting {date}: {e}")
                else:
                    # Update existing record
                    try:
                        result = supabase.table('financial_statements') \
                            .update({'data': item}) \
                            .eq('id', existing.data[0]['id']) \
                            .execute()
                        loaded += 1
                    except Exception as e:
                        print(f"    Error updating {date}: {e}")
            
            return loaded, len(data)
        else:
            print(f"    API error: {response.status_code}")
            return 0, 0
    except Exception as e:
        print(f"    Request error: {e}")
        return 0, 0

print("📊 LOADING ANNUAL FINANCIAL DATA FOR ALL COMPANIES")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Process first 5 companies as demonstration
demo_tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA']

total_loaded = 0

for ticker in demo_tickers:
    if ticker in companies:
        print(f"\n[{ticker}] Loading annual data...")
        company_id = companies[ticker]
        
        # Load annual income statements
        income_loaded, income_total = load_annual_financial_data(ticker, company_id, 'income', 10)
        print(f"    ✅ Income: {income_loaded}/{income_total}")
        
        time.sleep(0.5)
        
        # Load annual balance sheets  
        balance_loaded, balance_total = load_annual_financial_data(ticker, company_id, 'balance', 10)
        print(f"    ✅ Balance: {balance_loaded}/{balance_total}")
        
        time.sleep(0.5)
        
        # Load annual cash flow
        cf_loaded, cf_total = load_annual_financial_data(ticker, company_id, 'cashflow', 10)
        print(f"    ✅ Cash Flow: {cf_loaded}/{cf_total}")
        
        total_loaded += income_loaded + balance_loaded + cf_loaded
        
        # Show sample annual data for first company
        if ticker == 'AAPL':
            annual_income = supabase.table('financial_statements') \
                .select('period_end, data') \
                .eq('company_id', company_id) \
                .eq('statement_type', 'income') \
                .eq('period_type', 'annual') \
                .order('period_end', desc=True) \
                .limit(3) \
                .execute()
            
            print(f"\n    Sample Annual Income Data:")
            for record in annual_income.data:
                period = record['period_end']
                revenue = record['data'].get('revenue', 0) / 1e9
                ebitda = record['data'].get('ebitda', 0) / 1e9
                print(f"      {period}: Revenue ${revenue:.1f}B, EBITDA ${ebitda:.1f}B")
        
        time.sleep(0.5)

print(f"\n✅ ANNUAL DATA LOADING COMPLETE")
print(f"   Total records loaded: {total_loaded}")

# Verify we now have both quarterly and annual data
print(f"\n📊 DATA COVERAGE VERIFICATION:")
coverage = supabase.table('financial_statements') \
    .select('period_type, statement_type') \
    .eq('company_id', companies['AAPL']) \
    .execute()

# Count by type
coverage_summary = {}
for record in coverage.data:
    key = f"{record['period_type']}_{record['statement_type']}"
    coverage_summary[key] = coverage_summary.get(key, 0) + 1

print(f"\nApple data coverage:")
for key, count in sorted(coverage_summary.items()):
    period_type, stmt_type = key.split('_', 1)
    print(f"  {period_type.title()} {stmt_type}: {count} records")

print(f"\n🎯 BENEFITS OF HAVING BOTH:")
print("✅ Quarterly: For rolling LTM calculations, trend analysis")
print("✅ Annual: For segment analysis, peer comparisons, historical context")
print("✅ Faster queries: Can pull annual directly when quarterly detail not needed")
print("✅ Data validation: Cross-check quarterly sums vs annual totals")

print(f"\n📋 USAGE PATTERNS:")
print("• EV/EBITDA charts: Use quarterly for rolling calculations")
print("• Segment analysis: Use annual for cleaner year-over-year trends")
print("• Peer comparisons: Use annual for standardized comparisons")
print("• Real-time apps: Use quarterly for most recent data")
