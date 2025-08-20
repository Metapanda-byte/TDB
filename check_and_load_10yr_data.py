import requests
import time
from supabase import create_client
from datetime import datetime, timedelta

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("�� CHECKING AND LOADING 10-YEAR HISTORICAL DATA")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Target date - 10 years ago
target_date = datetime.now() - timedelta(days=365*10)
target_date_str = target_date.strftime('%Y-%m-%d')

print(f"Target: Data back to {target_date_str}")
print(f"Found {len(companies)} companies\n")

# Check data coverage for each company
companies_needing_data = []

for ticker in sorted(companies.keys())[:20]:  # Focus on first 20 companies
    company_id = companies[ticker]
    
    # Check earliest income statement
    earliest = supabase.table('financial_statements') \
        .select('period_end') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .order('period_end', desc=False) \
        .limit(1) \
        .execute()
    
    if earliest.data:
        earliest_date = earliest.data[0]['period_end']
        print(f"{ticker}: Earliest data from {earliest_date}", end="")
        
        if earliest_date > target_date_str:
            print(" ❌ Need more historical data")
            companies_needing_data.append(ticker)
        else:
            print(" ✅ Has 10+ years")
    else:
        print(f"{ticker}: No data found ❌")
        companies_needing_data.append(ticker)

print(f"\n📊 {len(companies_needing_data)} companies need more historical data")

# Load 10 years of data for companies that need it
if companies_needing_data:
    print("\nLoading 10-year historical data...")
    
    for ticker in companies_needing_data[:5]:  # Process first 5 for demo
        print(f"\n[{ticker}] Loading 40 quarters of data...")
        company_id = companies[ticker]
        
        # Load income statements (40 quarters = 10 years)
        url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?period=quarter&limit=40&apikey={FMP_API_KEY}"
        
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
                
                print(f"  ✅ Loaded {loaded} new quarters")
                
                # Also load balance sheets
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
                    
                    print(f"  ✅ Loaded {loaded} new balance sheets")
                
                time.sleep(0.5)
                
        except Exception as e:
            print(f"  ❌ Error: {e}")

print("\n✅ Data check and loading complete!")
print("\nNext step: Calculate LTM metrics for all historical periods")
