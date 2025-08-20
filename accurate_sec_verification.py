from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔍 ACCURATE SEC FILING VERIFICATION")
print("=" * 80)
print("Comparing ANNUAL SEC data vs SUMMED QUARTERLY data from our database")

# Get Apple company ID
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# SEC Filing data (ANNUAL totals)
sec_annual_data = {
    'FY2019': {
        'total_revenue': 260.2,
        'segments': {'iPhone': 142.4, 'Services': 46.3, 'Mac': 25.7, 'iPad': 21.3, 'Wearables': 24.5}
    },
    'FY2021': {
        'total_revenue': 365.8,
        'segments': {'iPhone': 191.9, 'Services': 68.4, 'Mac': 35.2, 'iPad': 31.9, 'Wearables': 38.4}
    },
    'FY2023': {
        'total_revenue': 383.3,
        'segments': {'iPhone': 200.6, 'Services': 85.2, 'Mac': 29.4, 'iPad': 28.3, 'Wearables': 39.8}
    }
}

# Fiscal year to quarter mapping (Apple's fiscal year ends in September)
fiscal_quarters = {
    'FY2019': ['2018-12-29', '2019-03-30', '2019-06-29', '2019-09-28'],
    'FY2021': ['2020-12-26', '2021-03-27', '2021-06-26', '2021-09-25'],
    'FY2023': ['2022-12-31', '2023-04-01', '2023-07-01', '2023-09-30']
}

print("📊 QUARTERLY TO ANNUAL VERIFICATION:")
print("=" * 80)

for fiscal_year, sec_info in sec_annual_data.items():
    quarters = fiscal_quarters[fiscal_year]
    
    print(f"\n{fiscal_year}:")
    print(f"SEC Annual Revenue: ${sec_info['total_revenue']:.1f}B")
    print("Our Quarterly Data:")
    
    quarterly_total = 0
    quarterly_ebitda = 0
    quarterly_net_income = 0
    quarters_found = 0
    
    for quarter in quarters:
        # Get our data for this quarter
        quarter_data = supabase.table('financial_statements') \
            .select('data') \
            .eq('company_id', aapl_id) \
            .eq('statement_type', 'income') \
            .eq('period_end', quarter) \
            .execute()
        
        if quarter_data.data:
            data = quarter_data.data[0]['data']
            q_revenue = data.get('revenue', 0) / 1e9
            q_ebitda = data.get('ebitda', 0) / 1e9
            q_net = data.get('netIncome', 0) / 1e9
            
            quarterly_total += q_revenue
            quarterly_ebitda += q_ebitda
            quarterly_net_income += q_net
            quarters_found += 1
            
            print(f"  {quarter}: ${q_revenue:.1f}B")
        else:
            print(f"  {quarter}: NOT FOUND ❌")
    
    if quarters_found == 4:
        # Compare our summed quarterly vs SEC annual
        diff = abs(quarterly_total - sec_info['total_revenue'])
        pct_diff = (diff / sec_info['total_revenue']) * 100
        
        print(f"\nCOMPARISON:")
        print(f"  Our 4Q Sum:    ${quarterly_total:.1f}B")
        print(f"  SEC Annual:    ${sec_info['total_revenue']:.1f}B")
        print(f"  Difference:    ${diff:.1f}B ({pct_diff:.1f}%)")
        print(f"  Our EBITDA:    ${quarterly_ebitda:.1f}B")
        print(f"  Our Net Inc:   ${quarterly_net_income:.1f}B")
        
        if pct_diff < 1:
            print(f"  ✅ EXCELLENT MATCH (<1% difference)")
        elif pct_diff < 3:
            print(f"  ✅ GOOD MATCH (<3% difference)")
        elif pct_diff < 5:
            print(f"  ⚠️ ACCEPTABLE (3-5% difference)")
        else:
            print(f"  ❌ POOR MATCH (>5% difference)")
    else:
        print(f"  ❌ Incomplete data: only {quarters_found}/4 quarters found")

print(f"\n" + "=" * 80)
print("🎯 ACCURACY ASSESSMENT:")

# Additional check: Verify our most recent LTM calculation
print(f"\nMOST RECENT LTM VERIFICATION:")
recent_4q = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .order('period_end', desc=True) \
    .limit(4) \
    .execute()

if len(recent_4q.data) == 4:
    ltm_revenue = sum(q['data'].get('revenue', 0) for q in recent_4q.data) / 1e9
    ltm_ebitda = sum(q['data'].get('ebitda', 0) for q in recent_4q.data) / 1e9
    
    print(f"Our LTM (Last 4 Quarters):")
    for q in recent_4q.data:
        period = q['period_end']
        revenue = q['data'].get('revenue', 0) / 1e9
        print(f"  {period}: ${revenue:.1f}B")
    
    print(f"\nLTM Total: ${ltm_revenue:.1f}B")
    print(f"LTM EBITDA: ${ltm_ebitda:.1f}B")
    
    # Known Apple FY2024 was ~$391B
    known_fy2024 = 391.0
    ltm_diff = abs(ltm_revenue - known_fy2024)
    ltm_pct_diff = (ltm_diff / known_fy2024) * 100
    
    print(f"\nVs Known FY2024 (~$391B):")
    print(f"  Difference: ${ltm_diff:.1f}B ({ltm_pct_diff:.1f}%)")
    
    if ltm_pct_diff < 5:
        print(f"  ✅ ACCURATE within 5%")
    else:
        print(f"  ❌ NEEDS INVESTIGATION")

print(f"\n✅ VERIFICATION COMPLETE")
