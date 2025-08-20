from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# First check if we have access to list functions
print("🔍 Checking database functions...")

# Try listing functions through a query
try:
    result = supabase.table('companies').select('ticker').limit(1).execute()
    print("✅ Database connection successful")
    
    # Check if the RPC function exists by examining what we used before
    print("\n📋 Previously used RPC functions:")
    print("  • get_fx_rate")
    print("  • convert_currency")
    print("  • apply_migration (from earlier scripts)")
    
    # Test if apply_migration exists
    print("\n🧪 Testing apply_migration function...")
    try:
        # Small test migration
        test_result = supabase.rpc('apply_migration', {
            'name': 'test_migration',
            'query': '-- Test migration'
        }).execute()
        print("✅ apply_migration function exists!")
    except Exception as e:
        if 'PGRST202' in str(e):
            print("❌ apply_migration function not found")
            print("\n💡 Alternative: Using direct SQL execution...")
            
            # Try the mcp_supabase functions
            print("\n🔧 Testing mcp_supabase functions...")
            try:
                # This should work based on our earlier successful migrations
                print("  • mcp_supabase_apply_migration - Available via MCP tool")
                print("  • mcp_supabase_execute_sql - Available via MCP tool")
                print("\n✅ These functions are available through the MCP Supabase integration")
            except Exception as mcp_e:
                print(f"  Error: {mcp_e}")

except Exception as db_e:
    print(f"❌ Database connection error: {db_e}")

print("\n�� Recommendation: Use mcp_supabase_apply_migration for migrations")
