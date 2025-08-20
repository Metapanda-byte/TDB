from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔍 CROSS-CHECKING OUR DATA VS SEC FILINGS")
print("=" * 80)

# Get Apple company ID
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# SEC Filing data for verification (from web search)
sec_data = {
    'FY2019': {
        'total_revenue': 260.2,  # Calculated from segments
        'segments': {
            'iPhone': 142.4,
            'Services': 46.3,
            'Mac': 25.7,
            'iPad': 21.3,
            'Wearables': 24.5
        }
    },
    'FY2021': {
        'total_revenue': 365.8,
        'segments': {
            'iPhone': 191.9,
            'Services': 68.4,
            'Mac': 35.2,
            'iPad': 31.9,  # Note: SEC shows 31.9, our data shows 31.6
            'Wearables': 38.4
        }
    },
    'FY2023': {
        'total_revenue': 383.3,  # From Apple's 2023 10-K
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

for fiscal_year, sec_info in sec_data.items():
    year_end = f"{int(fiscal_year[2:]) + 2000}-09-30"  # Convert FY19 to 2019-09-30
    
    print(f"\n{fiscal_year} (Period End: {year_end})")
    print("-" * 50)
    
    # Get our financial statement data for this year
    our_income = supabase.table('financial_statements') \
        .select('data') \
        .eq('company_id', aapl_id) \
        .eq('statement_type', 'income') \
        .eq('period_end', year_end) \
        .execute()
    
    if our_income.data:
        our_data = our_income.data[0]['data']
        our_revenue = our_data.get('revenue', 0) / 1e9
        our_ebitda = our_data.get('ebitda', 0) / 1e9
        
        # Compare total revenue
        sec_revenue = sec_info['total_revenue']
        revenue_diff = abs(our_revenue - sec_revenue)
        revenue_pct_diff = (revenue_diff / sec_revenue) * 100
        
        print(f"TOTAL REVENUE:")
        print(f"  SEC Filing: ${sec_revenue:.1f}B")
        print(f"  Our Data:   ${our_revenue:.1f}B")
        print(f"  Difference: ${revenue_diff:.1f}B ({revenue_pct_diff:.1f}%)")
        
        if revenue_pct_diff < 2:
            print(f"  Status: ✅ ACCURATE (within 2%)")
        else:
            print(f"  Status: ❌ DISCREPANCY (>2% difference)")
        
        print(f"\nEBITDA (Our Data): ${our_ebitda:.1f}B")
        
        # Check if we have segment data
        our_segments = supabase.table('segment_data') \
            .select('segment_name, metrics') \
            .eq('company_id', aapl_id) \
            .eq('period_end', year_end) \
            .eq('segment_type', 'product') \
            .execute()
        
        if our_segments.data:
            print(f"\nSEGMENT COMPARISON:")
            segment_total = 0
            
            for segment_name, sec_value in sec_info['segments'].items():
                # Find matching segment in our data
                our_segment = None
                for seg in our_segments.data:
                    if seg['segment_name'] == segment_name or segment_name in seg['segment_name']:
                        our_segment = seg
                        break
                
                if our_segment and 'revenue_billions' in our_segment['metrics']:
                    our_value = our_segment['metrics']['revenue_billions']
                    diff = abs(our_value - sec_value)
                    pct_diff = (diff / sec_value) * 100
                    
                    print(f"  {segment_name}:")
                    print(f"    SEC: ${sec_value:.1f}B, Our Data: ${our_value:.1f}B")
                    print(f"    Diff: ${diff:.1f}B ({pct_diff:.1f}%)")
                    
                    segment_total += our_value
                else:
                    print(f"  {segment_name}: SEC ${sec_value:.1f}B, Our Data: NOT FOUND ❌")
            
            print(f"\n  Segment Total: ${segment_total:.1f}B")
        else:
            print(f"\n  SEGMENTS: No segment data found for {year_end} ❌")
    
    else:
        print(f"❌ No financial statement data found for {year_end}")

print(f"\n" + "=" * 80)
print("🎯 ACCURACY ASSESSMENT:")

# Also check our quarterly data for recent periods
print(f"\n📊 QUARTERLY DATA CHECK (Recent Quarters):")
recent_quarters = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .limit(4) \
    .execute()

quarterly_total = 0
for quarter in recent_quarters.data:
    period = quarter['period_end']
    revenue = quarter['data'].get('revenue', 0) / 1e9
    ebitda = quarter['data'].get('ebitda', 0) / 1e9
    quarterly_total += revenue
    print(f"  {period}: Revenue ${revenue:.1f}B, EBITDA ${ebitda:.1f}B")

print(f"\nLTM Revenue (sum of 4 quarters): ${quarterly_total:.1f}B")

# Cross-check with known Apple FY2024 revenue (~$391B)
print(f"\n�� CROSS-CHECK WITH KNOWN FY2024:")
print(f"  Expected FY2024 Revenue: ~$391B")
print(f"  Our LTM Revenue: ${quarterly_total:.1f}B")
diff = abs(quarterly_total - 391)
pct_diff = (diff / 391) * 100
print(f"  Difference: ${diff:.1f}B ({pct_diff:.1f}%)")

if pct_diff < 3:
    print(f"  Status: ✅ ACCURATE (within 3%)")
else:
    print(f"  Status: ❌ NEEDS INVESTIGATION")

print(f"\n📋 RECOMMENDATIONS:")
if pct_diff > 3:
    print("❌ Significant discrepancy found - investigate data sources")
    print("   • Check FMP API data quality")
    print("   • Verify period mapping (fiscal vs calendar year)")
    print("   • Consider using official SEC EDGAR API")
else:
    print("✅ Data accuracy verified within acceptable range")
    print("   • FMP API data quality is good")
    print("   • Can proceed with confidence")
