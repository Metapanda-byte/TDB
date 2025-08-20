from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Define comprehensive peer groups
peer_groups = {
    # Technology/Software
    'tech_giants': {
        'members': ['AAPL', 'MSFT', 'GOOGL', 'META', 'AMZN'],
        'relationship_type': 'industry',
        'base_score': 0.7
    },
    
    # Semiconductors
    'semiconductors': {
        'members': ['NVDA', 'AAPL'],  # NVDA peer with AAPL due to chip design
        'relationship_type': 'industry_segment',
        'base_score': 0.6
    },
    
    # Enterprise Software
    'enterprise_software': {
        'members': ['CRM', 'MSFT'],
        'relationship_type': 'industry_segment',
        'base_score': 0.7
    },
    
    # Streaming/Entertainment
    'streaming': {
        'members': ['NFLX', 'DIS', 'AMZN'],  # Amazon Prime Video
        'relationship_type': 'business_line',
        'base_score': 0.6
    },
    
    # Financial Services - Banks
    'banks': {
        'members': ['JPM', 'GS'],
        'relationship_type': 'industry',
        'base_score': 0.8
    },
    
    # Financial Services - Payments
    'payments': {
        'members': ['MA', 'AAPL'],  # Apple Pay
        'relationship_type': 'business_line',
        'base_score': 0.5
    },
    
    # Diversified Financials
    'diversified_financials': {
        'members': ['BRK.B', 'JPM', 'GS'],
        'relationship_type': 'sector',
        'base_score': 0.6
    },
    
    # Consumer Staples
    'consumer_staples': {
        'members': ['KO', 'PG'],
        'relationship_type': 'sector',
        'base_score': 0.7
    },
    
    # Retail
    'retail': {
        'members': ['HD', 'AMZN'],
        'relationship_type': 'business_line',
        'base_score': 0.5
    },
    
    # Industrials
    'industrials': {
        'members': ['BA', 'CAT'],
        'relationship_type': 'sector',
        'base_score': 0.6
    },
    
    # Energy
    'energy': {
        'members': ['CVX'],  # Single company, could add XOM if in database
        'relationship_type': 'sector',
        'base_score': 0.8
    },
    
    # Healthcare
    'healthcare': {
        'members': ['JNJ'],  # Single company, could add PFE, UNH if in database
        'relationship_type': 'sector',
        'base_score': 0.8
    },
    
    # Market Cap Peers (Mega-cap cross-sector)
    'mega_cap': {
        'members': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA', 'META', 'BRK.B'],
        'relationship_type': 'market_cap',
        'base_score': 0.5
    }
}

# Get company IDs
companies_result = supabase.table('companies').select('ticker,id').execute()
company_ids = {c['ticker']: c['id'] for c in companies_result.data}

# Function to add peer relationship
def add_peer_relationship(company1, company2, relationship_type, score):
    if company1 in company_ids and company2 in company_ids:
        # Check if relationship already exists
        existing = supabase.table('peer_relationships') \
            .select('*') \
            .eq('company_id', company_ids[company1]) \
            .eq('peer_company_id', company_ids[company2]) \
            .execute()
        
        if not existing.data:
            try:
                result = supabase.table('peer_relationships').insert({
                    'company_id': company_ids[company1],
                    'peer_company_id': company_ids[company2],
                    'relationship_type': relationship_type,
                    'score': score,
                    'metadata': {'group': relationship_type}
                }).execute()
                return True
            except:
                return False
    return False

# Process peer groups
print("📊 DEFINING COMPREHENSIVE PEER GROUPS")
print("=" * 60)

added_count = 0
for group_name, group_data in peer_groups.items():
    members = group_data['members']
    relationship_type = group_data['relationship_type']
    base_score = group_data['base_score']
    
    print(f"\n{group_name.upper()} ({relationship_type}):")
    print(f"  Members: {', '.join(members)}")
    
    # Create bidirectional relationships between all members
    for i, company1 in enumerate(members):
        for j, company2 in enumerate(members):
            if i != j:
                # Adjust score based on specific pairs
                score = base_score
                
                # Special adjustments
                if (company1, company2) in [('GOOGL', 'META'), ('META', 'GOOGL')]:
                    score = 0.9  # Very similar advertising businesses
                elif (company1, company2) in [('AAPL', 'MSFT'), ('MSFT', 'AAPL')]:
                    score = 0.85  # Direct OS competitors
                elif (company1, company2) in [('JPM', 'GS'), ('GS', 'JPM')]:
                    score = 0.85  # Investment banking competitors
                
                if add_peer_relationship(company1, company2, relationship_type, score):
                    added_count += 1

print(f"\n✅ Added {added_count} new peer relationships")

# Show summary
print("\n📊 PEER GROUP SUMMARY:")
for ticker in sorted(company_ids.keys()):
    if ticker in ['AAPL', 'MSFT', 'GOOGL', 'META', 'AMZN', 'JPM', 'DIS', 'NVDA']:
        peers = supabase.table('peer_relationships') \
            .select('peer_company_id, relationship_type, score') \
            .eq('company_id', company_ids[ticker]) \
            .execute()
        
        if peers.data:
            print(f"\n{ticker}:")
            peer_types = {}
            for peer in peers.data:
                peer_ticker = [t for t, id in company_ids.items() if id == peer['peer_company_id']][0]
                rel_type = peer['relationship_type']
                if rel_type not in peer_types:
                    peer_types[rel_type] = []
                peer_types[rel_type].append(f"{peer_ticker}({peer['score']})")
            
            for rel_type, peer_list in peer_types.items():
                print(f"  {rel_type}: {', '.join(peer_list)}")
