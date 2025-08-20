from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔍 CROSS-CHECKING OUR DATA VS SEC FILINGS (CORRECTED)")
print("=" * 80)

# Get Apple company ID
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# SEC Filing data for verification (from web search) - corrected dates
sec_data = {
    'FY2019': {
        'period_end': '2019-09-30',
        'total_revenue': 260.2,
        'segments': {
            'iPhone': 142.4,
            'Services': 46.3,
            'Mac': 25.7,
            'iPad': 21.3,
            'Wearables': 24.5
        }
    },
    'FY2021': {
        'period_end': '2021-09-30',
        'total_revenue': 365.8,
        'segments': {
            'iPhone': 191.9,
            'Services': 68.4,
            'Mac': 35.2,
            'iPad': 31.9,
            'Wearables': 38.4
        }
    },
    'FY2023': {
        'period_end': '2023-09-30',
        'total_revenue': 383.3,
        'segments': {
            'iPhone': 200.6,
            'Services': 85.2,
            'Mac': 29.4,
            'iPad': 28.3,
            'Wearables': 39.8
        }
    }
}

print("📊 VERIFICATION RESULTS:")
print("=" * 80)

# Check what financial data we actually have
print("First, let's see what data we have in our database:")
all_income = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .order('period_end', desc=True) \
    .execute()

print(f"\nOur income statement periods:")
for stmt in all_income.data:
    revenue = stmt['data'].get('revenue', 0) / 1e9
    period = stmt['period_end']
    print(f"  {period}: ${revenue:.1f}B")

print(f"\n" + "=" * 60)

for fiscal_year, sec_info in sec_data.items():
    period_end = sec_info['period_end']
    
    print(f"\n{fiscal_year} (Period End: {period_end})")
    print("-" * 50)
    
    # Get our financial statement data for this year
    our_income = supabase.table('financial_statements') \
        .select('data') \
        .eq('company_id', aapl_id) \
        .eq('statement_type', 'income') \
        .eq('period_end', period_end) \
        .execute()
    
    if our_income.data:
        our_data = our_income.data[0]['data']
        our_revenue = our_data.get('revenue', 0) / 1e9
        our_ebitda = our_data.get('ebitda', 0) / 1e9
        our_net_income = our_data.get('netIncome', 0) / 1e9
        
        # Compare total revenue
        sec_revenue = sec_info['total_revenue']
        revenue_diff = abs(our_revenue - sec_revenue)
        revenue_pct_diff = (revenue_diff / sec_revenue) * 100
        
        print(f"TOTAL REVENUE COMPARISON:")
        print(f"  SEC Filing: ${sec_revenue:.1f}B")
        print(f"  Our Data:   ${our_revenue:.1f}B")
        print(f"  Difference: ${revenue_diff:.1f}B ({revenue_pct_diff:.1f}%)")
        
        if revenue_pct_diff < 2:
            print(f"  Status: ✅ ACCURATE (within 2%)")
        elif revenue_pct_diff < 5:
            print(f"  Status: ⚠️ MINOR DISCREPANCY (2-5%)")
        else:
            print(f"  Status: ❌ MAJOR DISCREPANCY (>5%)")
        
        print(f"\nOTHER METRICS (Our Data):")
        print(f"  EBITDA: ${our_ebitda:.1f}B")
        print(f"  Net Income: ${our_net_income:.1f}B")
        
        # Show all available fields in our data
        print(f"\nAvailable fields in our data:")
        key_fields = ['revenue', 'ebitda', 'operatingIncome', 'netIncome', 'grossProfit', 'eps']
        for field in key_fields:
            if field in our_data:
                value = our_data[field]
                if isinstance(value, (int, float)) and value > 1000:
                    print(f"  {field}: ${value/1e9:.1f}B")
                else:
                    print(f"  {field}: {value}")
    
    else:
        print(f"❌ No financial statement data found in our database for {period_end}")
        
        # Check nearby dates
        print(f"Checking for nearby dates...")
        nearby = supabase.table('financial_statements') \
            .select('period_end, data') \
            .eq('company_id', aapl_id) \
            .eq('statement_type', 'income') \
            .gte('period_end', f'{period_end[:4]}-01-01') \
            .lte('period_end', f'{period_end[:4]}-12-31') \
            .execute()
        
        if nearby.data:
            print(f"Found data for {period_end[:4]}:")
            for stmt in nearby.data:
                revenue = stmt['data'].get('revenue', 0) / 1e9
                print(f"  {stmt['period_end']}: ${revenue:.1f}B")
        else:
            print(f"No data found for {period_end[:4]}")

print(f"\n" + "=" * 80)
print("🎯 SUMMARY OF FINDINGS:")

# Check our most recent data against known Apple numbers
recent_data = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .order('period_end', desc=True) \
    .limit(1) \
    .execute()

if recent_data.data:
    latest = recent_data.data[0]
    latest_revenue = latest['data'].get('revenue', 0) / 1e9
    latest_period = latest['period_end']
    
    print(f"\nMost Recent Data:")
    print(f"  Period: {latest_period}")
    print(f"  Revenue: ${latest_revenue:.1f}B")
    
    # The issue might be that we're getting quarterly data instead of annual
    print(f"\n💡 POTENTIAL ISSUE IDENTIFIED:")
    print("   Our data appears to be QUARTERLY, not ANNUAL")
    print("   SEC filings show ANNUAL totals")
    print("   Need to sum 4 quarters to match annual SEC numbers")

print(f"\n📋 NEXT STEPS:")
print("1. ✅ Verify we're comparing quarterly vs annual correctly")
print("2. ✅ Sum quarterly data to match annual SEC filings")
print("3. ✅ Check period end date mapping (fiscal year alignment)")
print("4. ✅ Validate segment data loading process")
