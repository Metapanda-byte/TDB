import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 Loading balance sheet data for EV calculation")
print("=" * 60)

# Focus on a few companies for demonstration
demo_companies = ['AAPL', 'MSFT', 'GOOGL']

companies = supabase.table('companies').select('ticker,id').in_('ticker', demo_companies).execute()
company_map = {c['ticker']: c['id'] for c in companies.data}

for ticker in demo_companies:
    company_id = company_map.get(ticker)
    if not company_id:
        continue
    
    print(f"\n📈 Loading balance sheets for {ticker}...")
    
    try:
        # Load quarterly balance sheets
        url = f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/{ticker}?period=quarter&limit=12&apikey={FMP_API_KEY}"
        response = requests.get(url, timeout=30)
        
        if response.ok:
            data = response.json()
            loaded = 0
            
            for item in data:
                try:
                    result = supabase.table('financial_statements').upsert({
                        'company_id': company_id,
                        'period_end': item.get('date'),
                        'period_type': 'quarterly',
                        'statement_type': 'balance',
                        'data': item,
                        'reported_currency': item.get('reportedCurrency', 'USD'),
                    }, on_conflict='company_id,period_end,statement_type').execute()
                    loaded += 1
                except:
                    pass
            
            print(f"  ✅ Loaded {loaded} quarters of balance sheet data")
        
        time.sleep(0.5)
        
    except Exception as e:
        print(f"  ❌ Error: {e}")

print("\n✅ Balance sheet data loaded!")
