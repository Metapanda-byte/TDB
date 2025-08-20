from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Check if we have segment data
print("🔍 Checking for segment data...")

# Check segment_data table
try:
    result = supabase.table('segment_data').select('*').eq('company_id', '(SELECT id FROM companies WHERE ticker = \'GOOGL\')').limit(5).execute()
    print(f"\nSegment data table: Found {len(result.data)} records")
    if result.data:
        print("Sample segment data:")
        for seg in result.data[:2]:
            print(f"  Period: {seg.get('period_end')}, Segment: {seg.get('segment_name')}, Revenue: {seg.get('revenue')}")
except Exception as e:
    print(f"Error checking segment_data: {e}")

# Check if segment data is in financial_statements JSONB
try:
    result = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', '(SELECT id FROM companies WHERE ticker = \'GOOGL\')') \
        .eq('statement_type', 'income') \
        .eq('period_type', 'annual') \
        .order('period_end', desc=True) \
        .limit(1) \
        .execute()
    
    if result.data and result.data[0]['data']:
        data = result.data[0]['data']
        print(f"\nChecking JSONB data for segments in {result.data[0]['period_end']}:")
        # Look for segment-related fields
        for key in data.keys():
            if 'segment' in key.lower() or 'revenue' in key.lower():
                print(f"  {key}: {data[key]}")
except Exception as e:
    print(f"Error checking financial_statements: {e}")

# List all tables to see what's available
print("\n📊 Available tables:")
try:
    # This is a basic check - in production you'd query information_schema
    tables = ['companies', 'financial_statements', 'market_data', 'analyst_estimates', 
              'segment_data', 'peer_relationships', 'fx_rates', 'mv_financials_simple']
    for table in tables:
        try:
            count = supabase.table(table).select('*', count='exact').limit(0).execute()
            print(f"  ✓ {table}")
        except:
            print(f"  ✗ {table} (not accessible)")
except Exception as e:
    print(f"Error listing tables: {e}")
