from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Test what's in the LTM view
result = supabase.table('v_ltm_metrics_simple').select('ticker, ltm_revenue, pe_ratio_ltm').execute()

print(f"Found {len(result.data)} companies in LTM view:")
for company in result.data:
    revenue_b = company['ltm_revenue'] / 1e9 if company['ltm_revenue'] else 0
    pe = company['pe_ratio_ltm'] if company['pe_ratio_ltm'] else 0
    print(f"  {company['ticker']}: Revenue=${revenue_b:.1f}B, P/E={pe:.1f}")

# Also check what companies exist
companies = supabase.table('companies').select('ticker').order('ticker').execute()
print(f"\nTotal companies in database: {len(companies.data)}")
print("Tickers:", [c['ticker'] for c in companies.data])
