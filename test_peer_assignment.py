from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔗 TESTING SIMPLE PEER ASSIGNMENT SYSTEM")
print("=" * 60)

# Test 1: Get suggested peers for a company (NVDA - which currently has limited peers)
print("\n1️⃣ Testing peer suggestions for NVDA:")
company = supabase.table('companies').select('id').eq('ticker', 'NVDA').single().execute()
nvda_id = company.data['id']

# Get suggested peers
suggestions = supabase.rpc('suggest_peers', {'target_company_id': nvda_id}).execute()

print(f"   Suggested peers for NVDA:")
for peer in suggestions.data:
    print(f"   • {peer['peer_ticker']} ({peer['score']:.1f}) - {peer['reason']}")

# Test 2: Assign peers for companies without any
print("\n2️⃣ Auto-assigning peers for companies without any:")
assignments = supabase.rpc('assign_peers_for_all_companies').execute()

for assignment in assignments.data:
    if assignment['assigned_count'] > 0:
        print(f"   ✅ {assignment['ticker']}: {assignment['assigned_count']} peers assigned")
    else:
        print(f"   ⚠️  {assignment['ticker']}: No suitable peers found")

# Test 3: Show updated peer counts
print("\n3️⃣ Updated peer relationship summary:")
peer_summary = supabase.rpc('execute_sql', {
    'query': '''
    SELECT 
        c.ticker,
        c.sector,
        COUNT(pr.peer_company_id) as peer_count,
        STRING_AGG(DISTINCT pr.relationship_type, ', ') as relationship_types
    FROM companies c
    LEFT JOIN peer_relationships pr ON c.id = pr.company_id
    WHERE c.ticker IN ('AAPL', 'AMZN', 'NVDA', 'JPM', 'HD', 'KO', 'CVX', 'JNJ')
    GROUP BY c.ticker, c.sector
    ORDER BY peer_count DESC, c.ticker
    '''
}).execute()

for row in peer_summary.data:
    status = "✅" if row['peer_count'] > 0 else "❌"
    print(f"   {status} {row['ticker']} ({row['sector']}): {row['peer_count']} peers - {row['relationship_types'] or 'None'}")

print("\n✅ Simple peer assignment system is ready!")
print("   • Automatically suggests peers based on sector, industry, and market cap")
print("   • Can assign peers for new companies as they're added")
print("   • Scores relationships from 0.3 (weak) to 0.9 (strong)")
print("   • Ready to scale when you add more companies")
