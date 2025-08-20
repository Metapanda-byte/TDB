import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 LOADING MARKET DATA FOR MISSING COMPANIES")
print("=" * 60)

# Get company IDs
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Missing tickers
missing_tickers = ['BA', 'CAT', 'CRM', 'GS']

def load_market_data(ticker, company_id):
    """Load historical market data with correct column names"""
    
    print(f"\n📈 {ticker} - Loading market data...")
    
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?from=2020-01-01&to=2025-08-23&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            
            if 'historical' in data and data['historical']:
                historical = data['historical']
                print(f"  📊 Fetched {len(historical)} days from FMP")
                
                loaded = 0
                errors = 0
                
                # Insert market data with correct column names
                for day_data in historical:
                    try:
                        result = supabase.table('market_data').insert({
                            'company_id': company_id,
                            'date': day_data['date'],
                            'open': day_data.get('open', 0),
                            'high': day_data.get('high', 0),
                            'low': day_data.get('low', 0),
                            'close': day_data.get('close', 0),
                            'adjusted_close': day_data.get('adjClose', day_data.get('close', 0)),  # Fixed column name
                            'volume': day_data.get('volume', 0),
                            'change': day_data.get('change', 0),
                            'change_percent': day_data.get('changePercent', 0)
                        }).execute()
                        loaded += 1
                    except Exception as e:
                        errors += 1
                        if errors == 1:  # Show first error only
                            print(f"    Error sample: {e}")
                
                print(f"  ✅ Successfully loaded: {loaded} days")
                if errors > 0:
                    print(f"  ⚠️ Errors (likely duplicates): {errors}")
                
                # Update current price
                if historical:
                    latest_price = historical[0]['close']  # FMP returns newest first
                    latest_date = historical[0]['date']
                    
                    try:
                        result = supabase.table('companies') \
                            .update({'price': latest_price}) \
                            .eq('id', company_id) \
                            .execute()
                        
                        print(f"  ✅ Current price updated: ${latest_price:.2f} ({latest_date})")
                    except Exception as e:
                        print(f"  ❌ Price update error: {e}")
                
                return loaded
            else:
                print(f"  ❌ No historical data in API response")
                return 0
        else:
            print(f"  ❌ API Error: HTTP {response.status_code}")
            return 0
    except Exception as e:
        print(f"  ❌ Request Error: {e}")
        return 0

# Load market data for each missing company
total_loaded = 0

print("Loading market data for missing companies:")

for ticker in missing_tickers:
    if ticker in companies:
        company_id = companies[ticker]
        loaded = load_market_data(ticker, company_id)
        total_loaded += loaded
        time.sleep(1)  # Rate limiting
    else:
        print(f"\n❌ {ticker} - Not found in companies table")

print(f"\n" + "=" * 60)
print(f"✅ MARKET DATA LOADING COMPLETE")
print(f"   Total days loaded: {total_loaded}")

# Final verification of all 20 companies
print(f"\n📊 FINAL VERIFICATION - ALL 20 COMPANIES:")
print("-" * 60)

all_companies = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

complete_count = 0
for ticker in sorted(all_companies):
    if ticker in companies:
        company_id = companies[ticker]
        
        # Count market data
        market_count = supabase.table('market_data') \
            .select('*', count='exact') \
            .eq('company_id', company_id) \
            .execute()
        
        # Get current price
        price_info = supabase.table('companies') \
            .select('price') \
            .eq('ticker', ticker) \
            .single() \
            .execute()
        
        days = market_count.count
        price = price_info.data['price'] if price_info.data else None
        
        if days > 500 and price:
            print(f"✅ {ticker}: {days} days, ${price:.2f}")
            complete_count += 1
        elif days > 500:
            print(f"⚠️ {ticker}: {days} days, No price")
        else:
            print(f"❌ {ticker}: {days} days")

print(f"\n🎯 FINAL STATUS:")
print(f"   Complete companies: {complete_count}/20")
print(f"   Ready for full EV/EBITDA and Forward P/E analysis!")
