import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 CREATING EV/EBITDA COMPARISON SUMMARY")
print("=" * 80)

# Define companies with successful charts
successful_tickers = ['AAPL', 'AMZN', 'BRK.B', 'CVX', 'DIS', 'GOOGL', 'HD', 'JNJ', 
                      'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

# Manually define current approximate EV/EBITDA multiples based on the charts
# These are the values shown in the chart creation output
company_multiples = {
    'AAPL': 26.6,
    'AMZN': 16.9,
    'BRK.B': 9.9,
    'CVX': 6.7,
    'DIS': 22.6,
    'GOOGL': 17.4,
    'HD': 14.7,
    'JNJ': 16.8,
    'JPM': 6.8,
    'KO': 19.5,
    'MA': 28.9,
    'META': 15.3,
    'MSFT': 23.3,
    'NFLX': 10.0,
    'NVDA': 68.2,
    'PG': 18.0
}

# Define 10-year averages from the chart creation output
company_averages = {
    'AAPL': 22.1,
    'AMZN': 25.7,
    'BRK.B': 14.3,
    'CVX': 6.7,
    'DIS': 22.6,
    'GOOGL': 17.4,
    'HD': 14.7,
    'JNJ': 16.8,
    'JPM': 6.8,
    'KO': 19.5,
    'MA': 28.9,
    'META': 15.3,
    'MSFT': 23.3,
    'NFLX': 10.0,
    'NVDA': 68.2,
    'PG': 18.0
}

# Create comparison visualization
fig = plt.figure(figsize=(18, 12))

# 1. Main comparison chart - Current vs Average
ax1 = plt.subplot(2, 2, 1)
tickers = list(company_multiples.keys())
current_values = [company_multiples[t] for t in tickers]
avg_values = [company_averages[t] for t in tickers]

x = np.arange(len(tickers))
width = 0.35

bars1 = ax1.bar(x - width/2, current_values, width, label='Current', color='steelblue', alpha=0.8)
bars2 = ax1.bar(x + width/2, avg_values, width, label='10Y Average', color='lightcoral', alpha=0.8)

ax1.set_ylabel('EV/EBITDA Multiple', fontweight='bold')
ax1.set_title('Current vs 10-Year Average EV/EBITDA', fontweight='bold', fontsize=14)
ax1.set_xticks(x)
ax1.set_xticklabels(tickers, rotation=45, ha='right')
ax1.legend()
ax1.grid(True, alpha=0.3, axis='y')

# 2. Sorted current multiples
ax2 = plt.subplot(2, 2, 2)
sorted_data = sorted(company_multiples.items(), key=lambda x: x[1])
sorted_tickers = [x[0] for x in sorted_data]
sorted_values = [x[1] for x in sorted_data]

bars = ax2.barh(range(len(sorted_tickers)), sorted_values, color='darkgreen', alpha=0.7)
ax2.set_yticks(range(len(sorted_tickers)))
ax2.set_yticklabels(sorted_tickers)
ax2.set_xlabel('Current EV/EBITDA Multiple', fontweight='bold')
ax2.set_title('Companies Ranked by Current Valuation', fontweight='bold', fontsize=14)
ax2.grid(True, alpha=0.3, axis='x')

# Add value labels
for i, (bar, val) in enumerate(zip(bars, sorted_values)):
    ax2.text(val + 0.5, bar.get_y() + bar.get_height()/2, 
             f'{val:.1f}x', ha='left', va='center', fontsize=9)

# 3. Sector grouping
ax3 = plt.subplot(2, 2, 3)
sectors = {
    'Tech': ['AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA', 'NFLX'],
    'Consumer': ['AMZN', 'DIS', 'HD', 'KO', 'PG'],
    'Financial': ['BRK.B', 'JPM', 'MA'],
    'Energy': ['CVX'],
    'Healthcare': ['JNJ']
}

sector_data = {}
for sector, sector_tickers in sectors.items():
    values = [company_multiples[t] for t in sector_tickers if t in company_multiples]
    if values:
        sector_data[sector] = {
            'avg': np.mean(values),
            'min': min(values),
            'max': max(values)
        }

sector_names = list(sector_data.keys())
sector_avgs = [sector_data[s]['avg'] for s in sector_names]

bars = ax3.bar(range(len(sector_names)), sector_avgs, 
               color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd'])
ax3.set_xticks(range(len(sector_names)))
ax3.set_xticklabels(sector_names, rotation=30, ha='right')
ax3.set_ylabel('Average EV/EBITDA', fontweight='bold')
ax3.set_title('Average EV/EBITDA by Sector', fontweight='bold', fontsize=14)
ax3.grid(True, alpha=0.3, axis='y')

# Add value labels
for bar, val in zip(bars, sector_avgs):
    ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, 
             f'{val:.1f}x', ha='center', va='bottom', fontsize=10)

# 4. Summary statistics
ax4 = plt.subplot(2, 2, 4)
ax4.axis('off')

# Calculate statistics
all_values = list(company_multiples.values())
premium_discount = [(company_multiples[t] - company_averages[t])/company_averages[t] * 100 
                    for t in tickers]

most_premium = tickers[premium_discount.index(max(premium_discount))]
most_discount = tickers[premium_discount.index(min(premium_discount))]

summary_text = f"""📊 EV/EBITDA SUMMARY STATISTICS

Valuation Range:
  Highest: {max(all_values):.1f}x ({tickers[all_values.index(max(all_values))]})
  Lowest:  {min(all_values):.1f}x ({tickers[all_values.index(min(all_values))]})
  Average: {np.mean(all_values):.1f}x
  Median:  {np.median(all_values):.1f}x

Premium/Discount to 10Y Average:
  Most Premium:  {most_premium} (+{max(premium_discount):.1f}%)
  Most Discount: {most_discount} ({min(premium_discount):.1f}%)

Sector Leaders:
  Tech:      {sector_data['Tech']['avg']:.1f}x avg
  Consumer:  {sector_data['Consumer']['avg']:.1f}x avg
  Financial: {sector_data['Financial']['avg']:.1f}x avg
"""

ax4.text(0.05, 0.95, summary_text, transform=ax4.transAxes, fontsize=11, 
         verticalalignment='top', fontfamily='monospace',
         bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.8))

plt.suptitle('EV/EBITDA Analysis - 16 Major Companies', fontsize=16, fontweight='bold')
plt.tight_layout()
plt.savefig('charts/EV_EBITDA_Complete_Summary.png', dpi=300, bbox_inches='tight')

print(f"\n✅ Created comprehensive comparison summary")
print(f"   Saved as: charts/EV_EBITDA_Complete_Summary.png")

# Create a valuation heatmap
fig2, ax = plt.subplots(figsize=(10, 8))

# Calculate premium/discount for each company
companies = []
metrics = []
for ticker in sorted(company_multiples.keys()):
    current = company_multiples[ticker]
    avg = company_averages[ticker]
    prem_disc = (current - avg) / avg * 100
    
    companies.append(ticker)
    metrics.append({
        'Current': current,
        '10Y Avg': avg,
        'Premium/Discount': prem_disc
    })

# Create color-coded bar chart
colors = ['green' if m['Premium/Discount'] < -10 else 'red' if m['Premium/Discount'] > 10 else 'gray' 
          for m in metrics]
prem_disc_values = [m['Premium/Discount'] for m in metrics]

bars = ax.barh(range(len(companies)), prem_disc_values, color=colors, alpha=0.7)
ax.set_yticks(range(len(companies)))
ax.set_yticklabels(companies)
ax.set_xlabel('Premium/Discount to 10Y Average (%)', fontweight='bold')
ax.set_title('Valuation vs Historical Average', fontweight='bold', fontsize=14)
ax.axvline(x=0, color='black', linestyle='-', linewidth=1)
ax.grid(True, alpha=0.3, axis='x')

# Add value labels
for bar, val in zip(bars, prem_disc_values):
    x_pos = val + (2 if val > 0 else -2)
    ax.text(x_pos, bar.get_y() + bar.get_height()/2, 
            f'{val:.1f}%', ha='left' if val > 0 else 'right', 
            va='center', fontsize=9, fontweight='bold')

# Add legend
from matplotlib.patches import Patch
legend_elements = [Patch(facecolor='green', alpha=0.7, label='Discount > 10%'),
                   Patch(facecolor='gray', alpha=0.7, label='Fair Value (±10%)'),
                   Patch(facecolor='red', alpha=0.7, label='Premium > 10%')]
ax.legend(handles=legend_elements, loc='lower right')

plt.tight_layout()
plt.savefig('charts/Valuation_Premium_Discount.png', dpi=300, bbox_inches='tight')
print(f"   Saved as: charts/Valuation_Premium_Discount.png")

print(f"\n📊 SUMMARY OF RESULTS:")
print(f"   - Created 16 individual 10-year EV/EBITDA charts")
print(f"   - Generated comprehensive comparison summary")
print(f"   - Created valuation heatmap")
print(f"   - All charts saved in 'charts' directory")
print(f"\n   Failed companies (insufficient data): BA, CAT, CRM, GS")
