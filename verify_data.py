from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Check financial statements
fs_count = supabase.table('financial_statements').select('id', count='exact').execute()
print(f"Financial statements in database: {fs_count.count}")

# Check market data
md_count = supabase.table('market_data').select('company_id,date', count='exact').limit(1).execute()
print(f"Market data records in database: {md_count.count}")

# Sample data by company
print("\nData by company:")
companies = supabase.table('companies').select('ticker,id').execute()
for company in companies.data[:5]:  # First 5 companies
    fs = supabase.table('financial_statements').select('period_end').eq('company_id', company['id']).limit(1, count='exact').execute()
    md = supabase.table('market_data').select('date').eq('company_id', company['id']).limit(1, count='exact').execute()
    print(f"{company['ticker']}: {fs.count} financial statements, {md.count} price records")
