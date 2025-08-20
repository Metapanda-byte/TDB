import requests
import time
from supabase import create_client
from datetime import datetime

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 LOADING MISSING MARKET DATA")
print("=" * 60)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Companies missing market data
missing_tickers = ['BA', 'CAT', 'CRM', 'GS']

print(f"Loading market data for: {', '.join(missing_tickers)}")

def load_market_data_for_company(ticker, company_id):
    """Load historical market data for a company"""
    
    print(f"\n[{ticker}] Loading market data...")
    
    # Load historical price data from FMP
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?from=2015-01-01&to=2025-08-23&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            historical = data.get('historical', [])
            
            if not historical:
                print(f"  ❌ No historical data returned")
                return 0
            
            print(f"  Fetched {len(historical)} days of price data")
            
            loaded = 0
            errors = 0
            
            # Insert market data
            for price_data in historical:
                try:
                    result = supabase.table('market_data').insert({
                        'company_id': company_id,
                        'date': price_data['date'],
                        'open': price_data.get('open', 0),
                        'high': price_data.get('high', 0),
                        'low': price_data.get('low', 0),
                        'close': price_data.get('close', 0),
                        'volume': price_data.get('volume', 0),
                        'adj_close': price_data.get('adjClose', price_data.get('close', 0))
                    }).execute()
                    loaded += 1
                except Exception as e:
                    errors += 1
                    if errors < 3:  # Only show first few errors
                        print(f"    Error: {e}")
            
            print(f"  ✅ Loaded {loaded} days, {errors} errors")
            
            # Update current price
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
            print(f"  ❌ API Error: {response.status_code}")
            return 0
    except Exception as e:
        print(f"  ❌ Request Error: {e}")
        return 0

# Load market data for missing companies
total_loaded = 0

for ticker in missing_tickers:
    if ticker in companies:
        company_id = companies[ticker]
        loaded = load_market_data_for_company(ticker, company_id)
        total_loaded += loaded
        time.sleep(1)  # Rate limiting

print(f"\n✅ Market data loading complete!")
print(f"   Total days loaded: {total_loaded}")

# Verify coverage now
print(f"\n📊 UPDATED MARKET DATA COVERAGE:")
print("-" * 60)

all_companies = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

complete_companies = []
incomplete_companies = []

for ticker in sorted(all_companies):
    if ticker in companies:
        company_id = companies[ticker]
        
        # Count market data
        market_count = supabase.table('market_data') \
            .select('*', count='exact') \
            .eq('company_id', company_id) \
            .execute()
        
        count = market_count.count
        
        if count > 500:  # At least ~2 years of data
            print(f"✅ {ticker}: {count} days")
            complete_companies.append(ticker)
        else:
            print(f"❌ {ticker}: {count} days")
            incomplete_companies.append(ticker)

print(f"\n📈 FINAL STATUS:")
print(f"   ✅ Complete market data: {len(complete_companies)}/20")
print(f"   ❌ Incomplete market data: {len(incomplete_companies)}/20")

if incomplete_companies:
    print(f"\n⚠️ Companies still missing market data:")
    print(f"   {', '.join(incomplete_companies)}")
    
    print(f"\n🔍 POSSIBLE REASONS:")
    print("   1. Ticker symbol mismatch (e.g., BRK-B vs BRK.B)")
    print("   2. Delisted or suspended trading")
    print("   3. Different exchange listing")
    print("   4. FMP API limitations for certain tickers")

print(f"\n✅ Market data investigation complete!")
