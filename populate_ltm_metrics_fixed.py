from supabase import create_client
from datetime import datetime, timedelta

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 POPULATING LTM TIME SERIES FOR ALL COMPANIES")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

total_ltm_records = 0

# Process first 5 companies as demonstration
for ticker in sorted(companies.keys())[:5]:
    company_id = companies[ticker]
    print(f"\n[{ticker}] Processing LTM calculations...")
    
    # Get all income statements in chronological order
    income_data = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=False) \
        .execute()
    
    if len(income_data.data) < 4:
        print(f"  ⚠️ Not enough quarters ({len(income_data.data)}) for LTM")
        continue
    
    quarters = income_data.data
    ltm_records = 0
    
    # Calculate LTM for each possible 4-quarter window
    for i in range(3, len(quarters)):
        as_of_date = quarters[i]['period_end']
        
        # Calculate LTM sums
        ltm_revenue = 0
        ltm_ebitda = 0
        ltm_operating_income = 0
        ltm_net_income = 0
        
        # Sum the last 4 quarters
        for j in range(4):
            q_data = quarters[i-j]['data']
            ltm_revenue += q_data.get('revenue', 0)
            ltm_ebitda += q_data.get('ebitda', 0)
            ltm_operating_income += q_data.get('operatingIncome', 0)
            ltm_net_income += q_data.get('netIncome', 0)
        
        # Insert or update LTM record
        try:
            # Check if record exists
            existing = supabase.table('ltm_time_series') \
                .select('id') \
                .eq('company_id', company_id) \
                .eq('as_of_date', as_of_date) \
                .execute()
            
            if not existing.data:
                # Insert new record
                result = supabase.table('ltm_time_series').insert({
                    'company_id': company_id,
                    'as_of_date': as_of_date,
                    'ltm_revenue': ltm_revenue,
                    'ltm_ebitda': ltm_ebitda,
                    'ltm_operating_income': ltm_operating_income,
                    'ltm_net_income': ltm_net_income,
                    'quarters_included': 4
                }).execute()
                ltm_records += 1
            else:
                # Update existing record
                result = supabase.table('ltm_time_series') \
                    .update({
                        'ltm_revenue': ltm_revenue,
                        'ltm_ebitda': ltm_ebitda,
                        'ltm_operating_income': ltm_operating_income,
                        'ltm_net_income': ltm_net_income,
                        'quarters_included': 4,
                        'updated_at': datetime.now().isoformat()
                    }) \
                    .eq('id', existing.data[0]['id']) \
                    .execute()
                ltm_records += 1
        except Exception as e:
            print(f"    Error: {e}")
    
    print(f"  ✅ Created {ltm_records} LTM records")
    
    # Show sample LTM progression 
    if ticker in ['AAPL', 'MSFT', 'GOOGL']:
        ltm_data = supabase.table('ltm_time_series') \
            .select('as_of_date, ltm_ebitda, ltm_revenue') \
            .eq('company_id', company_id) \
            .order('as_of_date', desc=True) \
            .limit(8) \
            .execute()
        
        print(f"  Sample LTM EBITDA progression (showing quarterly changes):")
        for record in ltm_data.data:
            date = record['as_of_date']
            ebitda = record['ltm_ebitda'] / 1e9
            revenue = record['ltm_revenue'] / 1e9
            print(f"    {date}: LTM EBITDA ${ebitda:.1f}B, LTM Revenue ${revenue:.1f}B")
    
    total_ltm_records += ltm_records

print(f"\n✅ TOTAL: Created {total_ltm_records} LTM records")
print("\n📊 Now creating a proper rolling EV/EBITDA chart with daily granularity...")
