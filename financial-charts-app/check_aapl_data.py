from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Check AAPL annual data
result = supabase.table('mv_financials_simple') \
    .select('period_end, revenue, ebitda') \
    .eq('ticker', 'AAPL') \
    .eq('period_type', 'annual') \
    .gte('period_end', '2014-01-01') \
    .order('period_end') \
    .execute()

print("AAPL Annual Revenue Data:")
for row in result.data:
    revenue_b = row['revenue'] / 1e9 if row['revenue'] else 0
    print(f"{row['period_end']}: ${revenue_b:.1f}B (raw: {row['revenue']})")
