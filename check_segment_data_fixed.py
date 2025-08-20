from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# First get GOOGL company ID
googl = supabase.table('companies').select('id').eq('ticker', 'GOOGL').single().execute()
googl_id = googl.data['id']

print(f"🔍 Checking segment data for GOOGL (ID: {googl_id})")

# Check segment_data table
try:
    result = supabase.table('segment_data').select('*').eq('company_id', googl_id).limit(10).execute()
    print(f"\n✅ Segment data found: {len(result.data)} records")
    
    if result.data:
        # Group by segment
        segments = {}
        for seg in result.data:
            segment_name = seg.get('segment_name', 'Unknown')
            if segment_name not in segments:
                segments[segment_name] = []
            segments[segment_name].append({
                'period': seg.get('period_end'),
                'revenue': seg.get('revenue', 0),
                'type': seg.get('segment_type')
            })
        
        print(f"\nSegments found: {list(segments.keys())}")
        
        # Show sample data
        for segment, data in list(segments.items())[:3]:
            print(f"\n{segment}:")
            for d in data[:2]:
                print(f"  {d['period']}: ${d['revenue']/1e9:.1f}B")
                
except Exception as e:
    print(f"Error: {e}")

# Check available years
try:
    years_result = supabase.table('segment_data') \
        .select('period_end') \
        .eq('company_id', googl_id) \
        .execute()
    
    if years_result.data:
        years = sorted(list(set([d['period_end'][:4] for d in years_result.data])))
        print(f"\nAvailable years: {years}")
except Exception as e:
    print(f"Error checking years: {e}")
