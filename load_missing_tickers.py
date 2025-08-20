import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 LOADING MARKET DATA FOR MISSING TICKERS")
print("=" * 60)

# Get company IDs
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Missing tickers
missing_tickers = ['BA', 'CAT', 'CRM', 'GS']

def load_market_data(ticker, company_id):
    """Load historical market data for a company"""
    
    print(f"\n📈 [{ticker}] Loading market data...")
    
    # Try the historical price endpoint
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?from=2020-01-01&to=2025-08-23&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            
            if 'historical' in data and data['historical']:
                historical = data['historical']
                print(f"  ✅ Fetched {len(historical)} days from FMP")
                
                loaded = 0
                errors = 0
                
                # Insert each day's data
                for day_data in historical:
                    try:
                        result = supabase.table('market_data').insert({
                            'company_id': company_id,
                            'date': day_data['date'],
                            'open': day_data.get('open', 0),
                            'high': day_data.get('high', 0),
                            'low': day_data.get('low', 0),
                            'close': day_data.get('close', 0),
                            'volume': day_data.get('volume', 0),
                            'adj_close': day_data.get('adjClose', day_data.get('close', 0))
                        }).execute()
                        loaded += 1
                    except Exception as e:
                        errors += 1
                        if errors == 1:  # Show first error
                            print(f"    First error: {e}")
                
                print(f"  ✅ Loaded {loaded} days successfully")
                if errors > 0:
                    print(f"  ⚠️ {errors} errors (likely duplicates)")
                
                # Update current price in companies table
                if historical:
                    latest_price = historical[0]['close']  # FMP returns newest first
                    latest_date = historical[0]['date']
                    
                    try:
                        result = supabase.table('companies') \
                            .update({'price': latest_price}) \
                            .eq('id', company_id) \
                            .execute()
                        
                        print(f"  ✅ Updated current price: ${latest_price:.2f} ({latest_date})")
                    except Exception as e:
                        print(f"  ❌ Error updating price: {e}")
                
                return loaded
            else:
                print(f"  ❌ No historical data in response")
                return 0
        else:
            print(f"  ❌ API Error: {response.status_code}")
            # Try alternative ticker format
            if ticker == 'BRK.B':
                print(f"  Trying BRK-B format...")
                return load_market_data('BRK-B', company_id)
            return 0
    except Exception as e:
        print(f"  ❌ Request Error: {e}")
        return 0

# Load data for each missing ticker
total_loaded = 0

for ticker in missing_tickers:
    if ticker in companies:
        company_id = companies[ticker]
        loaded = load_market_data(ticker, company_id)
        total_loaded += loaded
        time.sleep(1)  # Rate limiting between companies

print(f"\n" + "=" * 60)
print(f"✅ LOADING COMPLETE")
print(f"   Total market data records loaded: {total_loaded}")

# Final verification
print(f"\n📊 FINAL VERIFICATION:")
print("-" * 40)

for ticker in missing_tickers:
    if ticker in companies:
        company_id = companies[ticker]
        
        # Count market data
        count = supabase.table('market_data') \
            .select('*', count='exact') \
            .eq('company_id', company_id) \
            .execute()
        
        # Get current price
        price_info = supabase.table('companies') \
            .select('price') \
            .eq('ticker', ticker) \
            .single() \
            .execute()
        
        market_days = count.count
        current_price = price_info.data['price'] if price_info.data else None
        
        if market_days > 0 and current_price:
            print(f"✅ {ticker}: {market_days} days, Current: ${current_price:.2f}")
        elif market_days > 0:
            print(f"⚠️ {ticker}: {market_days} days, No current price")
        else:
            print(f"❌ {ticker}: Still no market data")

print(f"\n🎯 NEXT STEPS:")
print("   • Verify all 20 companies now have market data")
print("   • Re-run Forward P/E calculations for newly loaded companies")
print("   • Generate complete EV/EBITDA charts for all companies")
