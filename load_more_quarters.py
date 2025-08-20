import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 Loading more historical quarters for better LTM demonstration")
print("=" * 60)

# Get company IDs
companies = supabase.table('companies').select('ticker,id').in_('ticker', ['AAPL', 'MSFT', 'GOOGL']).execute()
company_map = {c['ticker']: c['id'] for c in companies.data}

for ticker in ['AAPL', 'MSFT', 'GOOGL']:
    company_id = company_map.get(ticker)
    if not company_id:
        continue
    
    print(f"\n📈 Loading 20 quarters for {ticker}...")
    
    try:
        # Load 20 quarters (5 years)
        url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?period=quarter&limit=20&apikey={FMP_API_KEY}"
        response = requests.get(url, timeout=30)
        
        if response.ok:
            data = response.json()
            loaded = 0
            
            for item in data:
                try:
                    # Upsert to avoid duplicates
                    result = supabase.table('financial_statements').upsert({
                        'company_id': company_id,
                        'period_end': item.get('date'),
                        'period_type': 'quarterly',
                        'statement_type': 'income',
                        'data': item,
                        'reported_currency': item.get('reportedCurrency', 'USD'),
                        'calendar_year': item.get('calendarYear'),
                        'accepted_date': item.get('acceptedDate'),
                        'filing_date': item.get('fillingDate'),
                    }, on_conflict='company_id,period_end,statement_type').execute()
                    loaded += 1
                except Exception as e:
                    pass
            
            print(f"  ✅ Loaded {loaded} quarters")
            
            # Show date range
            if data:
                newest = data[0].get('date')
                oldest = data[-1].get('date')
                print(f"  📅 Date range: {oldest} to {newest}")
        
        time.sleep(0.5)
        
    except Exception as e:
        print(f"  ❌ Error: {e}")

print("\n✅ Historical data loading complete!")
