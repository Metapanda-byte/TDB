import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 Loading REAL Balance Sheet Data for Apple")
print("=" * 60)

# Get Apple ID
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Load quarterly balance sheets from FMP
url = f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/AAPL?period=quarter&limit=12&apikey={FMP_API_KEY}"
response = requests.get(url, timeout=30)

if response.ok:
    data = response.json()
    print(f"Fetched {len(data)} quarters from FMP")
    
    for i, item in enumerate(data):
        date = item.get('date')
        debt = item.get('totalDebt', 0)
        cash = item.get('cashAndCashEquivalents', 0)
        
        print(f"  {date}: Debt=${debt/1e9:.1f}B, Cash=${cash/1e9:.1f}B")
        
        try:
            # Insert directly without upsert to avoid constraint issues
            result = supabase.table('financial_statements').insert({
                'company_id': aapl_id,
                'period_end': date,
                'period_type': 'quarterly',
                'statement_type': 'balance',
                'data': item,
                'reported_currency': item.get('reportedCurrency', 'USD'),
            }).execute()
            print(f"    ✅ Inserted {date}")
            
        except Exception as e:
            # Try to update if it already exists
            try:
                result = supabase.table('financial_statements') \
                    .update({'data': item}) \
                    .eq('company_id', aapl_id) \
                    .eq('period_end', date) \
                    .eq('statement_type', 'balance') \
                    .execute()
                print(f"    ✅ Updated {date}")
            except Exception as e2:
                print(f"    ❌ Error: {e2}")

print("\n✅ Balance sheet loading complete!")

# Verify what we have
result = supabase.table('financial_statements') \
    .select('period_end, statement_type') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'balance') \
    .order('period_end', desc=True) \
    .execute()

print(f"\n📊 Verification: {len(result.data)} balance sheet records loaded")
for record in result.data[:5]:
    print(f"   {record['period_end']}")
