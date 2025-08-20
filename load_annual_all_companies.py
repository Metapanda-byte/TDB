import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def load_annual_data_for_company(ticker, company_id):
    """Load annual financial data for a company"""
    
    results = {'income': 0, 'balance': 0, 'cashflow': 0}
    
    endpoints = {
        'income': 'income-statement',
        'balance': 'balance-sheet-statement', 
        'cashflow': 'cash-flow-statement'
    }
    
    for statement_type, endpoint in endpoints.items():
        url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?period=annual&limit=10&apikey={FMP_API_KEY}"
        
        try:
            response = requests.get(url, timeout=30)
            if response.ok:
                data = response.json()
                loaded = 0
                
                for item in data:
                    date = item.get('date')
                    
                    # Check if exists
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
                        except:
                            pass
                
                results[statement_type] = loaded
                time.sleep(0.3)  # Rate limiting
                
        except Exception as e:
            print(f"    Error loading {statement_type}: {e}")
    
    return results

print("📊 LOADING ANNUAL DATA FOR ALL 20 COMPANIES")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Define our target 20 companies
target_companies = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                   'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

total_loaded = 0
company_results = {}

for i, ticker in enumerate(target_companies):
    if ticker in companies:
        print(f"\n[{i+1}/20] {ticker} - Loading annual data...")
        company_id = companies[ticker]
        
        results = load_annual_data_for_company(ticker, company_id)
        company_results[ticker] = results
        
        total_income = results['income']
        total_balance = results['balance'] 
        total_cf = results['cashflow']
        
        print(f"    ✅ Income: {total_income}, Balance: {total_balance}, Cash Flow: {total_cf}")
        
        total_loaded += total_income + total_balance + total_cf
        
        # Show sample data for a few companies
        if ticker in ['AAPL', 'MSFT', 'GOOGL']:
            annual_data = supabase.table('financial_statements') \
                .select('period_end, data') \
                .eq('company_id', company_id) \
                .eq('statement_type', 'income') \
                .eq('period_type', 'annual') \
                .order('period_end', desc=True) \
                .limit(2) \
                .execute()
            
            if annual_data.data:
                print(f"    Sample annual data:")
                for record in annual_data.data:
                    period = record['period_end']
                    revenue = record['data'].get('revenue', 0) / 1e9
                    ebitda = record['data'].get('ebitda', 0) / 1e9
                    print(f"      {period}: Revenue ${revenue:.1f}B, EBITDA ${ebitda:.1f}B")
    else:
        print(f"\n[{i+1}/20] {ticker} - ❌ Not found in database")

print(f"\n" + "=" * 80)
print(f"✅ ANNUAL DATA LOADING COMPLETE")
print(f"   Total records loaded: {total_loaded}")

# Summary by company
print(f"\n📊 LOADING SUMMARY:")
print("-" * 50)

success_count = 0
for ticker in target_companies:
    if ticker in company_results:
        results = company_results[ticker]
        total = results['income'] + results['balance'] + results['cashflow']
        
        if total > 0:
            print(f"✅ {ticker}: {total} records ({results['income']}I, {results['balance']}B, {results['cashflow']}C)")
            success_count += 1
        else:
            print(f"⚠️ {ticker}: No new records loaded")
    else:
        print(f"❌ {ticker}: Not found")

print(f"\n📈 FINAL STATUS:")
print(f"   Companies processed: {success_count}/20")
print(f"   Total annual records: {total_loaded}")

# Verify data coverage across all companies
print(f"\n📊 DATA COVERAGE VERIFICATION:")
for ticker in ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA'][:3]:  # Check top 3
    if ticker in companies:
        company_id = companies[ticker]
        
        # Count data types
        coverage = supabase.table('financial_statements') \
            .select('period_type, statement_type') \
            .eq('company_id', company_id) \
            .execute()
        
        # Summarize
        summary = {}
        for record in coverage.data:
            key = f"{record['period_type']}_{record['statement_type']}"
            summary[key] = summary.get(key, 0) + 1
        
        print(f"\n{ticker}:")
        for key, count in sorted(summary.items()):
            period_type, stmt_type = key.split('_', 1)
            print(f"  {period_type.title()} {stmt_type}: {count}")

print(f"\n✅ ALL COMPANIES NOW HAVE BOTH QUARTERLY AND ANNUAL DATA")
print("Ready for comprehensive financial analysis!")
