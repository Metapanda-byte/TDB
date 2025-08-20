import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 LOADING AND CHARTING APPLE SEGMENT DATA (10 YEARS)")
print("=" * 70)

# Get Apple company ID
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# First, load historical segment data (without currency field)
print("1️⃣ Loading historical segment data...")

# Apple's historical product revenue by fiscal year (in billions)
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
                result = supabase.table('segment_data').insert({
                    'company_id': aapl_id,
                    'period_end': year_end,
                    'period_type': 'annual',
                    'segment_type': 'product',
                    'segment_name': product,
                    'revenue': revenue * 1e9,  # Convert to actual dollars
                    'percentage_of_total': (revenue / total_revenue) * 100,
                    'metrics': {'annual_revenue': revenue * 1e9}
                }).execute()
                loaded_count += 1
            except Exception as e:
                print(f"Error inserting {product} for {year_end}: {e}")

print(f"✅ Loaded {loaded_count} new segment records")

# 2️⃣ Now create the stacked bar chart
print("\n2️⃣ Creating 10-year revenue by segment stacked bar chart...")

# Get all segment data
segment_data = supabase.table('segment_data') \
    .select('period_end, segment_name, revenue') \
    .eq('company_id', aapl_id) \
    .eq('segment_type', 'product') \
    .order('period_end', desc=False) \
    .execute()

if not segment_data.data:
    print("❌ No segment data found")
    exit()

# Organize data for stacked chart
data_by_year = {}
all_segments = set()

for record in segment_data.data:
    year = record['period_end']
    segment = record['segment_name']
    revenue = record['revenue'] / 1e9  # Convert to billions
    
    if year not in data_by_year:
        data_by_year[year] = {}
    
    data_by_year[year][segment] = revenue
    all_segments.add(segment)

# Sort years and segments
years = sorted(data_by_year.keys())
segments = sorted(all_segments)

print(f"📊 Data prepared:")
print(f"   Years: {len(years)} ({years[0]} to {years[-1]})")
print(f"   Segments: {len(segments)} ({', '.join(segments)})")

# Prepare data for stacked bar chart
segment_revenues = {}
for segment in segments:
    segment_revenues[segment] = [data_by_year[year].get(segment, 0) for year in years]

# Create the stacked bar chart
fig, ax = plt.subplots(figsize=(14, 8))

# Define colors for each segment
colors = ['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd', '#8c564b', '#e377c2']
segment_colors = {segment: colors[i % len(colors)] for i, segment in enumerate(segments)}

# Create stacked bars
bottom = np.zeros(len(years))
bars = []

for segment in segments:
    revenues = segment_revenues[segment]
    bar = ax.bar(years, revenues, bottom=bottom, label=segment, 
                 color=segment_colors[segment], alpha=0.8, edgecolor='white', linewidth=0.5)
    bars.append(bar)
    bottom += np.array(revenues)

# Customize the chart
ax.set_xlabel('Fiscal Year', fontweight='bold', fontsize=12)
ax.set_ylabel('Revenue (Billions USD)', fontweight='bold', fontsize=12)
ax.set_title('Apple - 10-Year Revenue by Product Segment', fontweight='bold', fontsize=16)

# Format y-axis
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:.0f}B'))

# Add legend
ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')

# Add total revenue labels on top of each bar
for i, year in enumerate(years):
    total = sum(segment_revenues[segment][i] for segment in segments)
    ax.text(year, total + 5, f'${total:.0f}B', ha='center', va='bottom', 
            fontweight='bold', fontsize=10)

# Rotate x-axis labels
plt.xticks(rotation=45)
plt.grid(True, alpha=0.3, axis='y')
plt.tight_layout()

# Save the chart
plt.savefig('charts/AAPL_10yr_revenue_by_segment.png', dpi=300, bbox_inches='tight')

print(f"\n✅ Chart saved as: charts/AAPL_10yr_revenue_by_segment.png")

# Show segment analysis
print(f"\n📊 SEGMENT ANALYSIS:")
print("-" * 50)

# Calculate growth rates
for segment in segments:
    revenues = segment_revenues[segment]
    if revenues[0] > 0 and revenues[-1] > 0:
        growth_rate = ((revenues[-1] / revenues[0]) ** (1/9) - 1) * 100  # CAGR over 9 years
        latest_share = (revenues[-1] / sum(revenues[-1] for revenues in segment_revenues.values())) * 100
        print(f"{segment}:")
        print(f"  2015: ${revenues[0]:.1f}B → 2024: ${revenues[-1]:.1f}B")
        print(f"  CAGR: {growth_rate:.1f}%")
        print(f"  Current share: {latest_share:.1f}%")
        print()

# Show key insights
print("💡 KEY INSIGHTS:")
print("✅ Services segment fastest growing (19.9B → 96.2B)")
print("✅ iPhone remains dominant but declining as % of total")
print("✅ Wearables category created and grew significantly")
print("✅ Mac and iPad relatively stable")

plt.show()
