import requests
import time
from datetime import datetime, timedelta
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("💱 LOADING FX RATES AND TSM DATA")
print("=" * 60)

# Step 1: Load historical FX rates for major currencies
def load_fx_rates():
    """Load historical FX rates from FMP API"""
    print("\n📊 LOADING FX RATES")
    print("-" * 40)
    
    # Major currency pairs to load (all vs USD as base)
    currency_pairs = [
        ('USD', 'EUR'), ('USD', 'GBP'), ('USD', 'JPY'), ('USD', 'CHF'),
        ('USD', 'CAD'), ('USD', 'AUD'), ('USD', 'CNY'), ('USD', 'HKD'),
        ('USD', 'SGD'), ('USD', 'KRW'), ('USD', 'INR'), ('USD', 'TWD'),
        ('USD', 'BRL'), ('USD', 'MXN'), ('USD', 'SEK'), ('USD', 'NOK'),
        ('USD', 'DKK')
    ]
    
    total_loaded = 0
    
    for base, quote in currency_pairs:
        print(f"\n  Loading {base}/{quote}...")
        
        # FMP uses format like USDEUR
        pair = f"{base}{quote}"
        url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{pair}?from=2020-01-01&apikey={FMP_API_KEY}"
        
        try:
            response = requests.get(url, timeout=30)
            if response.ok:
                data = response.json()
                
                if 'historical' in data and data['historical']:
                    historical = data['historical']
                    print(f"    Fetched {len(historical)} days")
                    
                    # Batch insert for efficiency
                    fx_records = []
                    for day in historical:
                        fx_records.append({
                            'base_currency': base,
                            'quote_currency': quote,
                            'date': day['date'],
                            'rate': day['close'],  # Using close price as FX rate
                            'source': 'FMP'
                        })
                    
                    # Insert in batches of 100
                    for i in range(0, len(fx_records), 100):
                        batch = fx_records[i:i+100]
                        try:
                            result = supabase.table('fx_rates').insert(batch).execute()
                            total_loaded += len(batch)
                        except Exception as e:
                            print(f"    Error inserting batch: {e}")
                    
                    print(f"    ✅ Loaded {len(fx_records)} rates")
                else:
                    print(f"    ❌ No data available")
            else:
                print(f"    ❌ API Error: {response.status_code}")
        except Exception as e:
            print(f"    ❌ Request error: {e}")
        
        time.sleep(0.5)  # Rate limiting
    
    print(f"\n✅ Total FX rates loaded: {total_loaded}")
    return total_loaded

# Step 2: Add TSM (Taiwan Semiconductor) 
def add_tsm_company():
    """Add TSM to companies table with proper currency info"""
    print("\n🏢 ADDING TSM TO COMPANIES")
    print("-" * 40)
    
    # Get company info from FMP
    url = f"https://financialmodelingprep.com/api/v3/profile/TSM?apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url)
        if response.ok:
            data = response.json()
            if data:
                company_info = data[0]
                
                # TSM trades in USD on NYSE but reports in TWD
                result = supabase.table('companies').insert({
                    'ticker': 'TSM',
                    'name': 'Taiwan Semiconductor Manufacturing Company Limited',
                    'sector': company_info.get('sector', 'Technology'),
                    'industry': company_info.get('industry', 'Semiconductors'),
                    'exchange': company_info.get('exchangeShortName', 'NYSE'),
                    'currency': 'USD',  # Legacy field
                    'market_currency': 'USD',  # Trades in USD on NYSE
                    'reporting_currency': 'TWD',  # Reports in Taiwan Dollar
                    'country': company_info.get('country', 'Taiwan'),
                    'website': company_info.get('website'),
                    'description': company_info.get('description'),
                    'employees': company_info.get('fullTimeEmployees'),
                    'market_cap': company_info.get('mktCap'),
                    'price': company_info.get('price')
                }).execute()
                
                print(f"✅ Added TSM - Market: USD, Reporting: TWD")
                return result.data[0]['id']
            else:
                print("❌ No company data found")
                return None
        else:
            print(f"❌ API Error: {response.status_code}")
            return None
    except Exception as e:
        print(f"❌ Error: {e}")
        return None

# Step 3: Load TSM financial data
def load_tsm_financials(company_id):
    """Load TSM financial statements"""
    print("\n📈 LOADING TSM FINANCIAL DATA")
    print("-" * 40)
    
    statements = ['income-statement', 'balance-sheet-statement', 'cash-flow-statement']
    periods = ['quarter', 'annual']
    
    total_loaded = 0
    
    for statement_type in statements:
        for period in periods:
            print(f"\n  Loading {statement_type} ({period})...")
            
            url = f"https://financialmodelingprep.com/api/v3/{statement_type}/TSM?period={period}&limit=40&apikey={FMP_API_KEY}"
            
            try:
                response = requests.get(url, timeout=30)
                if response.ok:
                    data = response.json()
                    
                    if data:
                        print(f"    Fetched {len(data)} periods")
                        
                        for item in data:
                            # Note: FMP data for TSM is already in USD (converted from TWD)
                            # We'll store this info for transparency
                            item['reporting_currency'] = 'TWD'
                            item['converted_to_usd'] = True
                            
                            try:
                                result = supabase.table('financial_statements').insert({
                                    'company_id': company_id,
                                    'period': item.get('period'),
                                    'fiscal_year': item.get('calendarYear'),
                                    'fiscal_quarter': item.get('period', '').replace('Q', '') if 'Q' in item.get('period', '') else None,
                                    'filing_date': item.get('fillingDate'),
                                    'statement_type': statement_type.replace('-statement', ''),
                                    'period_type': period,
                                    'data': item
                                }).execute()
                                total_loaded += 1
                            except Exception as e:
                                if 'duplicate key' not in str(e):
                                    print(f"    Error: {e}")
                    else:
                        print(f"    No data available")
                else:
                    print(f"    API Error: {response.status_code}")
            except Exception as e:
                print(f"    Request error: {e}")
            
            time.sleep(0.5)
    
    print(f"\n✅ Total TSM financial statements loaded: {total_loaded}")
    return total_loaded

# Step 4: Load TSM market data
def load_tsm_market_data(company_id):
    """Load TSM historical prices"""
    print("\n📊 LOADING TSM MARKET DATA")
    print("-" * 40)
    
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/TSM?from=2020-01-01&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            
            if 'historical' in data and data['historical']:
                historical = data['historical']
                print(f"  Fetched {len(historical)} days")
                
                loaded = 0
                for day_data in historical[:500]:  # Load last 500 days for testing
                    try:
                        result = supabase.table('market_data').insert({
                            'company_id': company_id,
                            'date': day_data['date'],
                            'open': day_data.get('open', 0),
                            'high': day_data.get('high', 0),
                            'low': day_data.get('low', 0),
                            'close': day_data.get('close', 0),
                            'adjusted_close': day_data.get('adjClose', day_data.get('close', 0)),
                            'volume': day_data.get('volume', 0),
                            'change': day_data.get('change', 0),
                            'change_percent': day_data.get('changePercent', 0)
                        }).execute()
                        loaded += 1
                    except Exception as e:
                        pass  # Skip duplicates
                
                print(f"  ✅ Loaded {loaded} days of market data")
                return loaded
            else:
                print("  ❌ No historical data available")
                return 0
        else:
            print(f"  ❌ API Error: {response.status_code}")
            return 0
    except Exception as e:
        print(f"  ❌ Request error: {e}")
        return 0

# Execute all steps
print("🚀 Starting FX and TSM data loading process...")

# Load FX rates
fx_count = load_fx_rates()

# Add TSM company
tsm_id = add_tsm_company()

if tsm_id:
    # Load TSM financials
    financials_count = load_tsm_financials(tsm_id)
    
    # Load TSM market data
    market_count = load_tsm_market_data(tsm_id)
    
    print("\n" + "=" * 60)
    print("✅ LOADING COMPLETE")
    print(f"   FX Rates: {fx_count}")
    print(f"   TSM Financials: {financials_count}")
    print(f"   TSM Market Data: {market_count}")
else:
    print("\n❌ Failed to add TSM company")

# Verify FX functionality
print("\n🧪 TESTING FX CONVERSION")
print("-" * 40)

# Test USD to TWD conversion
result = supabase.rpc('get_fx_rate', {
    'p_base_currency': 'USD',
    'p_quote_currency': 'TWD',
    'p_date': '2024-01-01'
}).execute()

if result.data:
    print(f"✅ USD/TWD rate on 2024-01-01: {result.data}")
else:
    print("❌ Could not get FX rate")

# Test currency conversion
result = supabase.rpc('convert_currency', {
    'p_amount': 1000000,
    'p_from_currency': 'TWD',
    'p_to_currency': 'USD',
    'p_date': '2024-01-01'
}).execute()

if result.data:
    print(f"✅ 1,000,000 TWD = ${result.data:,.2f} USD")
else:
    print("❌ Could not convert currency")
