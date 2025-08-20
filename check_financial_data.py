from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Check data in the materialized view
for ticker in ['AAPL', 'MSFT', 'GOOGL']:
    result = supabase.table('mv_financials_simple') \
        .select('ticker, period_end, revenue, net_income') \
        .eq('ticker', ticker) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarter') \
        .order('period_end', desc=True) \
        .limit(4) \
        .execute()
    
    print(f"\n{ticker} - Found {len(result.data)} quarters:")
    for r in result.data:
        revenue_b = r['revenue'] / 1e9 if r['revenue'] else 0
        print(f"  {r['period_end']}: Revenue=${revenue_b:.1f}B")

# Check raw financial_statements table
print("\n\nChecking raw financial_statements table:")
result = supabase.table('financial_statements') \
    .select('company_id, period_end, statement_type') \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarter') \
    .order('period_end', desc=True) \
    .limit(20) \
    .execute()

print(f"Found {len(result.data)} recent quarterly income statements")

# Group by company
company_counts = {}
for r in result.data:
    company_id = r['company_id']
    if company_id not in company_counts:
        company_counts[company_id] = 0
    company_counts[company_id] += 1

print(f"Unique companies with recent data: {len(company_counts)}")
