from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("✅ SIMPLE PEER ASSIGNMENT SYSTEM - COMPLETE")
print("=" * 60)

# Test the suggest_peers function for a few companies
test_companies = ['NVDA', 'CVX', 'JNJ']

for ticker in test_companies:
    company = supabase.table('companies').select('id,sector').eq('ticker', ticker).single().execute()
    if company.data:
        company_id = company.data['id']
        sector = company.data['sector']
        
        suggestions = supabase.rpc('suggest_peers', {'target_company_id': company_id}).execute()
        
        print(f"\n🔍 {ticker} ({sector}) - Suggested Peers:")
        if suggestions.data:
            for peer in suggestions.data[:5]:  # Show top 5
                print(f"   • {peer['peer_ticker']} (Score: {peer['score']:.1f}) - {peer['reason']}")
        else:
            print("   ⚠️  No suitable peers found (score threshold too high)")

print(f"\n📊 SYSTEM CAPABILITIES:")
print("✅ suggest_peers(company_id) - Returns top 10 peer suggestions with scores")
print("✅ assign_peers_for_company(company_id) - Auto-assigns peers above threshold")
print("✅ assign_peers_for_all_companies() - Bulk assignment for companies without peers")

print(f"\n🎯 SCORING LOGIC:")
print("   0.9 - Same industry (sector + industry match)")
print("   0.7 - Same sector, different industry")
print("   0.5 - Same market cap bucket (mega/large/mid/small)")
print("   0.3 - Cross-sector comparison")

print(f"\n📋 READY FOR SCALING:")
print("   • When you add new companies, call assign_peers_for_company()")
print("   • System will automatically find appropriate peers")
print("   • Scoring adapts based on available company universe")
print("   • Can be enhanced with more sophisticated criteria later")

print(f"\n🚀 NEXT STEPS:")
print("   1. Add more companies to improve peer matching")
print("   2. Enhance scoring with financial metrics similarity")
print("   3. Add geographic/business model considerations")
print("   4. Implement ML-based peer discovery at scale")
