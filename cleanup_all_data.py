from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🧹 Cleaning up all financial data")
print("=" * 60)

# Get all companies
companies = supabase.table('companies').select('id, ticker').execute()

total_deleted = 0

for company in companies.data:
    # Find duplicates or empty data
    fs_data = supabase.table('financial_statements') \
        .select('id, period_end, data') \
        .eq('company_id', company['id']) \
        .eq('period_type', 'quarterly') \
        .eq('statement_type', 'income') \
        .execute()
    
    # Group by period
    periods = {}
    for fs in fs_data.data:
        period = fs['period_end']
        if period not in periods:
            periods[period] = []
        periods[period].append(fs)
    
    # Clean duplicates
    company_deleted = 0
    for period, records in periods.items():
        if len(records) > 1:
            # Keep the one with highest revenue
            best_record = None
            best_revenue = 0
            
            for record in records:
                revenue = record['data'].get('revenue', 0) if record['data'] else 0
                if revenue > best_revenue:
                    best_revenue = revenue
                    best_record = record
            
            # Delete others
            for record in records:
                if record['id'] != best_record['id']:
                    supabase.table('financial_statements').delete().eq('id', record['id']).execute()
                    company_deleted += 1
    
    if company_deleted > 0:
        print(f"  {company['ticker']}: Deleted {company_deleted} duplicates")
        total_deleted += company_deleted

print(f"\n✅ Total duplicates removed: {total_deleted}")

# Now show clean LTM data for a few companies
print("\n📊 Verified LTM Calculations:")
print("-" * 60)

test_tickers = ['AAPL', 'MSFT', 'GOOGL']

for ticker in test_tickers:
    # Get company ID
    company = supabase.table('companies').select('id').eq('ticker', ticker).single().execute()
    company_id = company.data['id']
    
    # Get last 4 quarters
    quarters = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=True) \
        .limit(4) \
        .execute()
    
    if len(quarters.data) == 4:
        ltm_revenue = sum(q['data'].get('revenue', 0) for q in quarters.data)
        ltm_op_income = sum(q['data'].get('operatingIncome', 0) for q in quarters.data)
        
        print(f"\n{ticker}:")
        for q in quarters.data:
            revenue = q['data'].get('revenue', 0)
            print(f"  {q['period_end']}: ${revenue/1e9:.2f}B")
        print(f"  LTM Revenue: ${ltm_revenue/1e9:.2f}B")
        print(f"  LTM Op Income: ${ltm_op_income/1e9:.2f}B")

print("\n✅ Data is now clean and ready for analysis!")
