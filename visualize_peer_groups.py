from supabase import create_client
import matplotlib.pyplot as plt
import matplotlib.patches as patches

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Get current peer relationships
companies_result = supabase.table('companies').select('ticker,id,sector').execute()
company_data = {c['ticker']: {'id': c['id'], 'sector': c['sector']} for c in companies_result.data}

# Get peer counts
peer_counts = {}
for ticker in company_data:
    peers = supabase.table('peer_relationships') \
        .select('*', count='exact') \
        .eq('company_id', company_data[ticker]['id']) \
        .execute()
    peer_counts[ticker] = peers.count

# Create visualization
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 8))

# Chart 1: Peer Count by Company
tickers = sorted(peer_counts.keys())
counts = [peer_counts[t] for t in tickers]
colors = ['green' if c > 0 else 'red' for c in counts]

bars = ax1.bar(range(len(tickers)), counts, color=colors, alpha=0.7)
ax1.set_xticks(range(len(tickers)))
ax1.set_xticklabels(tickers, rotation=45, ha='right')
ax1.set_ylabel('Number of Defined Peers', fontweight='bold')
ax1.set_title('Peer Relationships by Company', fontweight='bold', fontsize=14)
ax1.axhline(y=5, color='blue', linestyle='--', alpha=0.5, label='Recommended minimum')
ax1.grid(True, alpha=0.3, axis='y')
ax1.legend()

# Add value labels
for bar, count in zip(bars, counts):
    if count > 0:
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                 str(count), ha='center', va='bottom', fontsize=9)

# Chart 2: Recommended Peer Group Structure
ax2.axis('off')
ax2.set_title('Recommended Peer Group Framework', fontweight='bold', fontsize=14)

framework_text = """
PEER GROUP DEFINITION FRAMEWORK:

1. INDUSTRY PEERS (Primary)
   • Same sector & industry classification
   • Similar business models
   • Direct competitors
   • Score: 0.7-0.9

2. BUSINESS LINE PEERS (Secondary)
   • Companies with overlapping business segments
   • Cross-sector competition (e.g., AMZN retail vs HD)
   • Score: 0.5-0.7

3. MARKET CAP PEERS (Tertiary)
   • Similar size/scale considerations
   • Mega-cap cross-sector comparisons
   • Score: 0.4-0.6

4. SPECIAL RELATIONSHIPS
   • Technology convergence (AAPL ↔ NVDA chips)
   • Platform competition (GOOGL ↔ META ads)
   • Score: Varies by relationship strength

CURRENT IMPLEMENTATION:
✅ Tech giants well connected (AAPL, MSFT, GOOGL, META, AMZN)
✅ Some cross-sector relationships (e.g., streaming)
❌ Missing: Most financial, consumer, industrial peers
❌ Missing: Healthcare, energy sector connections
❌ Missing: NVDA semiconductor peers
"""

ax2.text(0.05, 0.95, framework_text, transform=ax2.transAxes, fontsize=10, 
         verticalalignment='top', fontfamily='monospace',
         bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.8))

plt.tight_layout()
plt.savefig('charts/Peer_Group_Analysis.png', dpi=300, bbox_inches='tight')

print("\n📊 PEER GROUP ANALYSIS COMPLETE")
print(f"✅ Chart saved as: charts/Peer_Group_Analysis.png")

# Print recommendations
print("\n📋 RECOMMENDATIONS:")
print("1. Add industry peers for financial companies (JPM ↔ GS ↔ BRK.B)")
print("2. Connect consumer staples (KO ↔ PG)")
print("3. Link industrials (BA ↔ CAT)")
print("4. Add NVDA to semiconductor peer group")
print("5. Create entertainment/streaming connections (DIS ↔ NFLX)")
print("6. Consider adding more companies to single-member sectors (CVX, JNJ)")
print("7. Implement scoring based on multiple factors:")
print("   - Business overlap")
print("   - Market cap similarity")
print("   - Geographic presence")
print("   - Customer base overlap")
