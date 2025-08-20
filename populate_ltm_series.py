from supabase import create_client
from datetime import datetime, timedelta

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 Populating LTM Time Series with Real EBITDA Data")
print("=" * 60)

# Get Apple
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Get all quarter end dates where we have financial data
quarters = supabase.table('financial_statements') \
    .select('period_end') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

print(f"Found {len(quarters.data)} quarters with income data")

# Also get all unique dates from market data to calculate LTM for each trading day
market_dates = supabase.table('market_data') \
    .select('date') \
    .eq('company_id', aapl_id) \
    .gte('date', '2023-01-01') \
    .order('date', desc=False) \
    .execute()

print(f"Found {len(market_dates.data)} trading days")

# Calculate LTM for each quarter end date first
print("\n📈 Calculating LTM for quarter end dates...")
for i, quarter in enumerate(quarters.data):
    date = quarter['period_end']
    
    try:
        # Call our function to calculate LTM as of this date
        supabase.rpc('calculate_ltm_as_of_date', {
            'p_company_id': aapl_id,
            'p_as_of_date': date
        }).execute()
        
        if i % 2 == 0:
            print(f"  ✅ Calculated LTM for {date}")
            
    except Exception as e:
        print(f"  ❌ Error for {date}: {e}")

# Now calculate LTM for a sample of trading days (every 10th day for performance)
print("\n📈 Calculating LTM for sample trading days...")
sample_dates = market_dates.data[::10]  # Every 10th day

for i, market_date in enumerate(sample_dates):
    date = market_date['date']
    
    try:
        supabase.rpc('calculate_ltm_as_of_date', {
            'p_company_id': aapl_id,
            'p_as_of_date': date
        }).execute()
        
        if i % 10 == 0:
            print(f"  ✅ Calculated LTM for {date}")
            
    except Exception as e:
        print(f"  ❌ Error for {date}: {e}")

# Verify what we have
result = supabase.table('ltm_time_series') \
    .select('as_of_date, ltm_ebitda, ltm_revenue') \
    .eq('company_id', aapl_id) \
    .order('as_of_date', desc=True) \
    .limit(10) \
    .execute()

print(f"\n✅ LTM Time Series populated: {len(result.data)} records")
print("\nSample LTM data:")
for record in result.data[:5]:
    ebitda = record['ltm_ebitda'] / 1e9 if record['ltm_ebitda'] else 0
    revenue = record['ltm_revenue'] / 1e9 if record['ltm_revenue'] else 0
    print(f"  {record['as_of_date']}: LTM EBITDA ${ebitda:.1f}B, Revenue ${revenue:.1f}B")
