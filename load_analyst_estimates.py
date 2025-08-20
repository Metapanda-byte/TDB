import requests
import time
from supabase import create_client
from datetime import datetime

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 LOADING ANALYST ESTIMATES FOR ALL COMPANIES")
print("=" * 80)

# First, let's create a table for analyst estimates if it doesn't exist
print("1️⃣ Setting up analyst estimates table...")

# Check if table exists and create if needed
try:
    # Test if table exists
    test = supabase.table('analyst_estimates').select('*').limit(1).execute()
    print("   ✅ analyst_estimates table already exists")
except:
    print("   Creating analyst_estimates table...")
    # We'll need to create this table via migration

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Target companies
target_companies = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                   'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

print(f"\n2️⃣ Testing FMP analyst estimate endpoints...")

# Test different FMP analyst estimate endpoints
test_ticker = 'AAPL'
endpoints_to_test = [
    'analyst-estimates',
    'earnings-call-transcript',
    'earnings-surprises',
    'analyst-stock-recommendations',
    'earnings-calendar',
    'financial-growth'
]

working_endpoints = []

for endpoint in endpoints_to_test:
    url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{test_ticker}?apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=15)
        if response.ok:
            data = response.json()
            if data and len(data) > 0:
                print(f"   ✅ {endpoint}: {len(data)} records")
                working_endpoints.append(endpoint)
                
                # Show sample data structure
                if endpoint == 'analyst-estimates':
                    sample = data[0] if isinstance(data, list) else data
                    print(f"      Sample fields: {list(sample.keys())[:8]}")
                    if 'estimatedEpsAvg' in sample:
                        print(f"      Estimated EPS: {sample.get('estimatedEpsAvg')}")
                    if 'estimatedRevenueAvg' in sample:
                        print(f"      Estimated Revenue: ${sample.get('estimatedRevenueAvg', 0)/1e9:.1f}B")
            else:
                print(f"   ⚠️ {endpoint}: Empty response")
        else:
            print(f"   ❌ {endpoint}: HTTP {response.status_code}")
    except Exception as e:
        print(f"   ❌ {endpoint}: Error - {e}")
    
    time.sleep(0.3)

print(f"\n📊 Working endpoints: {', '.join(working_endpoints)}")

# Load analyst estimates for all companies using the working endpoints
if 'analyst-estimates' in working_endpoints:
    print(f"\n3️⃣ Loading analyst estimates for all companies...")
    
    total_loaded = 0
    
    for i, ticker in enumerate(target_companies):
        if ticker in companies:
            print(f"[{i+1}/20] {ticker}...", end='')
            
            url = f"https://financialmodelingprep.com/api/v3/analyst-estimates/{ticker}?apikey={FMP_API_KEY}"
            
            try:
                response = requests.get(url, timeout=30)
                if response.ok:
                    data = response.json()
                    
                    if data:
                        # For now, store in a simple format - we'll create proper table later
                        print(f" ✅ {len(data)} estimates")
                        
                        # Show sample for first few companies
                        if i < 3:
                            for estimate in data[:2]:  # Show first 2 estimates
                                date = estimate.get('date', 'Unknown')
                                eps_est = estimate.get('estimatedEpsAvg', 0)
                                rev_est = estimate.get('estimatedRevenueAvg', 0) / 1e9 if estimate.get('estimatedRevenueAvg') else 0
                                print(f"      {date}: EPS ${eps_est:.2f}, Revenue ${rev_est:.1f}B")
                        
                        total_loaded += len(data)
                    else:
                        print(f" ⚠️ No estimates")
                else:
                    print(f" ❌ HTTP {response.status_code}")
            except Exception as e:
                print(f" ❌ Error: {e}")
            
            time.sleep(0.5)  # Rate limiting
    
    print(f"\n✅ Found {total_loaded} analyst estimate records across all companies")

# Calculate current forward P/E for companies with estimates
print(f"\n4️⃣ Calculating Forward P/E ratios...")

forward_pe_data = {}

for ticker in ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA'][:3]:  # Test first 3
    if ticker in companies:
        # Get current stock price
        company_info = supabase.table('companies') \
            .select('price') \
            .eq('ticker', ticker) \
            .single() \
            .execute()
        
        if company_info.data and company_info.data['price']:
            current_price = company_info.data['price']
            
            # Get analyst estimates
            url = f"https://financialmodelingprep.com/api/v3/analyst-estimates/{ticker}?apikey={FMP_API_KEY}"
            
            try:
                response = requests.get(url, timeout=30)
                if response.ok:
                    data = response.json()
                    
                    if data:
                        # Get the most recent forward estimate
                        latest_estimate = data[0]
                        estimated_eps = latest_estimate.get('estimatedEpsAvg', 0)
                        
                        if estimated_eps > 0:
                            forward_pe = current_price / estimated_eps
                            forward_pe_data[ticker] = {
                                'current_price': current_price,
                                'estimated_eps': estimated_eps,
                                'forward_pe': forward_pe,
                                'estimate_date': latest_estimate.get('date')
                            }
                            
                            print(f"{ticker}: Price ${current_price:.2f} / Est EPS ${estimated_eps:.2f} = {forward_pe:.1f}x Forward P/E")
            except Exception as e:
                print(f"{ticker}: Error getting estimates - {e}")

print(f"\n📊 FORWARD P/E SUMMARY:")
for ticker, data in forward_pe_data.items():
    print(f"   {ticker}: {data['forward_pe']:.1f}x (Est Date: {data['estimate_date']})")

print(f"\n✅ ANALYST ESTIMATES TESTING COMPLETE")
print("Next: Create proper analyst_estimates table and load historical data")
