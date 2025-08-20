import requests
import time
from supabase import create_client
from datetime import datetime

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 LOADING 10 YEARS OF APPLE SEGMENT DATA")
print("=" * 60)

# Get Apple company ID
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Load historical revenue segments from FMP
print("Loading Apple revenue segments from FMP API...")

# Try the revenue segments endpoint
url = f"https://financialmodelingprep.com/api/v4/revenue-product-segmentation?symbol=AAPL&period=quarter&structure=flat&apikey={FMP_API_KEY}"

try:
    response = requests.get(url, timeout=30)
    if response.ok:
        data = response.json()
        print(f"✅ Fetched {len(data)} quarters of segment data")
        
        # Show sample data structure
        if data:
            print(f"\nSample data structure:")
            sample = data[0]
            print(f"Date: {sample.get('date')}")
            print(f"Available fields: {list(sample.keys())}")
            
            # Load segment data
            loaded_count = 0
            for item in data:
                date = item.get('date')
                
                # Process each segment in the data
                for key, value in item.items():
                    if key not in ['date', 'symbol', 'cik', 'period'] and value is not None:
                        # Determine segment type and clean name
                        segment_name = key.replace('Segment', '').replace('Revenue', '').strip()
                        
                        # Skip if not a revenue segment
                        if not isinstance(value, (int, float)) or value <= 0:
                            continue
                        
                        # Determine segment type
                        if any(geo in segment_name.lower() for geo in ['americas', 'europe', 'china', 'japan', 'asia']):
                            segment_type = 'geographic'
                        else:
                            segment_type = 'product'
                        
                        # Check if segment already exists
                        existing = supabase.table('segment_data') \
                            .select('id') \
                            .eq('company_id', aapl_id) \
                            .eq('period_end', date) \
                            .eq('segment_name', segment_name) \
                            .execute()
                        
                        if not existing.data:
                            try:
                                result = supabase.table('segment_data').insert({
                                    'company_id': aapl_id,
                                    'period_end': date,
                                    'segment_type': segment_type,
                                    'segment_name': segment_name,
                                    'revenue': value * 1000000,  # Convert to actual dollars
                                    'currency': 'USD'
                                }).execute()
                                loaded_count += 1
                            except Exception as e:
                                print(f"Error inserting {segment_name}: {e}")
            
            print(f"✅ Loaded {loaded_count} segment records")
    else:
        print(f"❌ API Error: {response.status_code}")
        print("Trying alternative endpoint...")
        
        # Try the income statement with segments
        url = f"https://financialmodelingprep.com/api/v3/income-statement/AAPL?period=quarter&limit=40&apikey={FMP_API_KEY}"
        response = requests.get(url, timeout=30)
        
        if response.ok:
            data = response.json()
            print(f"✅ Fetched {len(data)} quarters from income statement")
            
            # Extract segment data from income statements if available
            segment_fields = ['iPhoneRevenue', 'MacRevenue', 'iPadRevenue', 'ServicesRevenue', 
                            'WearablesHomeAccessoriesRevenue', 'AmericasRevenue', 'EuropeRevenue', 
                            'GreaterChinaRevenue', 'JapanRevenue', 'RestOfAsiaPacificRevenue']
            
            loaded_count = 0
            for item in data:
                date = item.get('date')
                
                for field in segment_fields:
                    if field in item and item[field] is not None and item[field] > 0:
                        # Clean segment name
                        segment_name = field.replace('Revenue', '').replace('Wearables', 'Wearables, ')
                        
                        # Determine segment type
                        if any(geo in field for geo in ['Americas', 'Europe', 'China', 'Japan', 'Asia']):
                            segment_type = 'geographic'
                        else:
                            segment_type = 'product'
                        
                        # Check if exists
                        existing = supabase.table('segment_data') \
                            .select('id') \
                            .eq('company_id', aapl_id) \
                            .eq('period_end', date) \
                            .eq('segment_name', segment_name) \
                            .execute()
                        
                        if not existing.data:
                            try:
                                result = supabase.table('segment_data').insert({
                                    'company_id': aapl_id,
                                    'period_end': date,
                                    'segment_type': segment_type,
                                    'segment_name': segment_name,
                                    'revenue': item[field],
                                    'currency': 'USD'
                                }).execute()
                                loaded_count += 1
                            except Exception as e:
                                print(f"Error inserting {segment_name}: {e}")
            
            print(f"✅ Loaded {loaded_count} segment records from income statements")

except Exception as e:
    print(f"❌ Error: {e}")

# Verify what we have now
print("\n📊 Verifying loaded segment data:")
verification = supabase.table('segment_data') \
    .select('period_end, segment_type, segment_name, revenue') \
    .eq('company_id', aapl_id) \
    .order('period_end', desc=True) \
    .execute()

if verification.data:
    print(f"✅ Total segment records: {len(verification.data)}")
    
    # Group by period to show coverage
    periods = {}
    for record in verification.data:
        period = record['period_end']
        if period not in periods:
            periods[period] = {'product': 0, 'geographic': 0}
        periods[period][record['segment_type']] += 1
    
    print(f"\nSegment coverage by quarter (last 10):")
    for period in sorted(periods.keys(), reverse=True)[:10]:
        print(f"  {period}: {periods[period]['product']} product, {periods[period]['geographic']} geographic")
else:
    print("❌ No segment data found")

print("\n✅ Segment data loading complete!")
