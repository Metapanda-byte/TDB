from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔍 CHECKING VIEW STRUCTURES")
print("=" * 40)

# Check LTM view columns
try:
    result = supabase.table('v_ltm_metrics_simple').select('*').limit(1).execute()
    if result.data:
        print("v_ltm_metrics_simple columns:")
        for col in result.data[0].keys():
            print(f"   ✓ {col}")
    else:
        print("❌ v_ltm_metrics_simple has no data")
except Exception as e:
    print(f"❌ Error checking v_ltm_metrics_simple: {e}")

print()

# Check mv_financials_simple structure
try:
    result = supabase.table('mv_financials_simple').select('*').limit(1).execute()
    if result.data:
        print("mv_financials_simple columns:")
        for col in result.data[0].keys():
            print(f"   ✓ {col}")
    else:
        print("❌ mv_financials_simple has no data")
except Exception as e:
    print(f"❌ Error checking mv_financials_simple: {e}")
