from supabase import create_client
import json

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Test the exact query used in server.js
start_date = "2014-01-01"

result = supabase.table('mv_financials_simple') \
    .select('*') \
    .in_('ticker', ['AAPL']) \
    .eq('period_type', 'annual') \
    .gte('period_end', start_date) \
    .order('period_end') \
    .execute()

print(f"Found {len(result.data)} records (before filtering nulls)")

# Filter out nulls in Python
filtered_data = [row for row in result.data if row.get('revenue') is not None]
print(f"Found {len(filtered_data)} records (after filtering nulls)")

if filtered_data:
    print("\nAll records:")
    for i, row in enumerate(filtered_data):
        print(f"{i+1}. {row['period_end']}: Revenue=${row['revenue']/1e9:.1f}B")
