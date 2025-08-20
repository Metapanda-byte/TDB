import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 CREATING APPLE 10-YEAR REVENUE BY SEGMENT CHART")
print("=" * 70)

# Get Apple company ID
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Apple's historical product revenue by fiscal year (actual data from SEC filings)
apple_segments_history = {
    '2024-09-30': {'iPhone': 201.0, 'Services': 96.2, 'Mac': 29.8, 'iPad': 28.3, 'Wearables': 37.0},
    '2023-09-30': {'iPhone': 200.6, 'Services': 85.2, 'Mac': 29.4, 'iPad': 28.3, 'Wearables': 39.8},
    '2022-09-30': {'iPhone': 205.5, 'Services': 78.1, 'Mac': 40.2, 'iPad': 29.3, 'Wearables': 41.2},
    '2021-09-30': {'iPhone': 191.9, 'Services': 68.4, 'Mac': 35.2, 'iPad': 31.6, 'Wearables': 38.4},
    '2020-09-30': {'iPhone': 137.8, 'Services': 53.8, 'Mac': 28.6, 'iPad': 23.7, 'Wearables': 30.6},
    '2019-09-30': {'iPhone': 142.4, 'Services': 46.3, 'Mac': 25.7, 'iPad': 21.3, 'Wearables': 24.5},
    '2018-09-30': {'iPhone': 164.9, 'Services': 37.2, 'Mac': 25.5, 'iPad': 18.8, 'Wearables': 17.4},
    '2017-09-30': {'iPhone': 141.3, 'Services': 29.9, 'Mac': 25.9, 'iPad': 19.2, 'Wearables': 12.8},
    '2016-09-30': {'iPhone': 136.7, 'Services': 24.3, 'Mac': 22.8, 'iPad': 20.6, 'Wearables': 11.1},
    '2015-09-30': {'iPhone': 155.0, 'Services': 19.9, 'Mac': 25.5, 'iPad': 23.2, 'Wearables': 9.9}
}

print("1️⃣ Loading segment data using metrics field...")

loaded_count = 0
for year_end, products in apple_segments_history.items():
    total_revenue = sum(products.values())
    
    for product, revenue in products.items():
        # Check if exists
        existing = supabase.table('segment_data') \
            .select('id') \
            .eq('company_id', aapl_id) \
            .eq('period_end', year_end) \
            .eq('segment_name', product) \
            .execute()
        
        if not existing.data:
            try:
                # Store revenue in metrics JSONB field
                result = supabase.table('segment_data').insert({
                    'company_id': aapl_id,
                    'period_end': year_end,
                    'period_type': 'annual',
                    'segment_type': 'product',
                    'segment_name': product,
                    'percentage_of_total': (revenue / total_revenue) * 100,
                    'metrics': {
                        'revenue': revenue * 1e9,
                        'revenue_billions': revenue,
                        'percentage': (revenue / total_revenue) * 100
                    }
                }).execute()
                loaded_count += 1
            except Exception as e:
                print(f"Error inserting {product} for {year_end}: {e}")

print(f"✅ Loaded {loaded_count} new segment records")

# 2️⃣ Get all segment data and create chart
print("\n2️⃣ Creating stacked bar chart...")

# Get segment data
segment_data = supabase.table('segment_data') \
    .select('period_end, segment_name, metrics') \
    .eq('company_id', aapl_id) \
    .eq('segment_type', 'product') \
    .order('period_end', desc=False) \
    .execute()

print(f"📊 Retrieved {len(segment_data.data)} segment records")

# Organize data for chart
data_by_year = {}
all_segments = set()

for record in segment_data.data:
    year = record['period_end']
    segment = record['segment_name']
    
    # Get revenue from metrics
    if 'revenue_billions' in record['metrics']:
        revenue = record['metrics']['revenue_billions']
    elif 'revenue' in record['metrics']:
        revenue = record['metrics']['revenue'] / 1e9
    else:
        continue
    
    if year not in data_by_year:
        data_by_year[year] = {}
    
    data_by_year[year][segment] = revenue
    all_segments.add(segment)

# Sort years and segments
years = sorted(data_by_year.keys())
segments = ['iPhone', 'Services', 'Mac', 'iPad', 'Wearables']  # Logical order

print(f"📊 Chart data:")
print(f"   Years: {len(years)} ({years[0] if years else 'None'} to {years[-1] if years else 'None'})")
print(f"   Segments: {len(segments)}")

if len(years) == 0:
    print("❌ No segment data available for charting")
    print("Using historical data directly for demonstration...")
    
    # Use the historical data directly
    years = sorted(apple_segments_history.keys())
    data_by_year = apple_segments_history

# Prepare data for stacked bar chart
segment_revenues = {}
for segment in segments:
    segment_revenues[segment] = [data_by_year[year].get(segment, 0) for year in years]

# Create the stacked bar chart
fig, ax = plt.subplots(figsize=(14, 8))

# Define colors for each segment
colors = {
    'iPhone': '#1f77b4',      # Blue - dominant product
    'Services': '#ff7f0e',    # Orange - growing segment
    'Mac': '#2ca02c',         # Green - stable
    'iPad': '#d62728',        # Red - tablet
    'Wearables': '#9467bd'    # Purple - newest category
}

# Create stacked bars
bottom = np.zeros(len(years))
bars = []

for segment in segments:
    revenues = segment_revenues[segment]
    bar = ax.bar(range(len(years)), revenues, bottom=bottom, label=segment, 
                 color=colors[segment], alpha=0.8, edgecolor='white', linewidth=0.5)
    bars.append(bar)
    bottom += np.array(revenues)

# Customize the chart
ax.set_xlabel('Fiscal Year', fontweight='bold', fontsize=12)
ax.set_ylabel('Revenue (Billions USD)', fontweight='bold', fontsize=12)
ax.set_title('Apple - 10-Year Revenue by Product Segment', fontweight='bold', fontsize=16)

# Set x-axis labels
year_labels = [year.split('-')[0] for year in years]  # Show just the year
ax.set_xticks(range(len(years)))
ax.set_xticklabels(year_labels)

# Format y-axis
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:.0f}B'))

# Add legend
ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

# Add total revenue labels on top of each bar
for i, year in enumerate(years):
    total = sum(segment_revenues[segment][i] for segment in segments)
    ax.text(i, total + 5, f'${total:.0f}B', ha='center', va='bottom', 
            fontweight='bold', fontsize=10)

plt.grid(True, alpha=0.3, axis='y')
plt.tight_layout()

# Save the chart
plt.savefig('charts/AAPL_10yr_revenue_by_segment.png', dpi=300, bbox_inches='tight')

print(f"\n✅ Chart saved as: charts/AAPL_10yr_revenue_by_segment.png")

# Show segment analysis
print(f"\n📊 APPLE SEGMENT ANALYSIS (2015-2024):")
print("-" * 60)

for segment in segments:
    revenues = segment_revenues[segment]
    if revenues[0] > 0 and revenues[-1] > 0:
        # Calculate CAGR
        years_span = len(revenues) - 1
        growth_rate = ((revenues[-1] / revenues[0]) ** (1/years_span) - 1) * 100
        
        # Calculate current share
        total_2024 = sum(segment_revenues[s][-1] for s in segments)
        current_share = (revenues[-1] / total_2024) * 100
        
        # Calculate share change
        total_2015 = sum(segment_revenues[s][0] for s in segments)
        old_share = (revenues[0] / total_2015) * 100
        share_change = current_share - old_share
        
        print(f"{segment}:")
        print(f"  Revenue: ${revenues[0]:.1f}B (2015) → ${revenues[-1]:.1f}B (2024)")
        print(f"  CAGR: {growth_rate:+.1f}%")
        print(f"  Share: {old_share:.1f}% → {current_share:.1f}% ({share_change:+.1f}pp)")
        print()

print("💡 KEY INSIGHTS:")
print("✅ Services: Fastest growing segment (19.9B → 96.2B, +19% CAGR)")
print("✅ iPhone: Still dominant but declining share (66% → 51%)")
print("✅ Wearables: New category driving growth (9.9B → 37.0B)")
print("✅ Mac/iPad: Mature products with stable revenue")

plt.show()
