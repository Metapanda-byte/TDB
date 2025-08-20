import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 CREATING EV/EBITDA COMPARISON VIEW")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Define companies with successful charts
successful_tickers = ['AAPL', 'AMZN', 'BRK.B', 'CVX', 'DIS', 'GOOGL', 'HD', 'JNJ', 
                      'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

# Collect current metrics for each company
company_metrics = []

for ticker in successful_tickers:
    if ticker in companies:
        company_id = companies[ticker]
        
        # Get latest LTM EBITDA
        ltm_data = supabase.table('ltm_time_series') \
            .select('as_of_date, ltm_ebitda') \
            .eq('company_id', company_id) \
            .order('as_of_date', desc=True) \
            .limit(1) \
            .execute()
        
        # Get latest financial data
        income_data = supabase.table('financial_statements') \
            .select('period_end, data') \
            .eq('company_id', company_id) \
            .eq('statement_type', 'income') \
            .eq('period_type', 'quarterly') \
            .order('period_end', desc=True) \
            .limit(1) \
            .execute()
        
        balance_data = supabase.table('financial_statements') \
            .select('period_end, data') \
            .eq('company_id', company_id) \
            .eq('statement_type', 'balance') \
            .eq('period_type', 'quarterly') \
            .order('period_end', desc=True) \
            .limit(1) \
            .execute()
        
        # Get current stock price
        company_info = supabase.table('companies') \
            .select('price, mkt_cap') \
            .eq('ticker', ticker) \
            .single() \
            .execute()
        
        if ltm_data.data and income_data.data and balance_data.data:
            ltm_ebitda = ltm_data.data[0]['ltm_ebitda']
            shares = income_data.data[0]['data'].get('weightedAverageShsOut', 0)
            debt = balance_data.data[0]['data'].get('totalDebt', 0)
            cash = balance_data.data[0]['data'].get('cashAndCashEquivalents', 0)
            
            if shares > 0 and ltm_ebitda > 0:
                current_price = company_info.data['price']
                market_cap = current_price * shares
                enterprise_value = market_cap + debt - cash
                ev_ebitda = enterprise_value / ltm_ebitda
                
                company_metrics.append({
                    'ticker': ticker,
                    'ev_ebitda': ev_ebitda,
                    'market_cap': market_cap / 1e9,
                    'ltm_ebitda': ltm_ebitda / 1e9
                })

# Sort by EV/EBITDA
company_metrics.sort(key=lambda x: x['ev_ebitda'])

# Create comparison chart
fig = plt.figure(figsize=(16, 10))
gs = gridspec.GridSpec(2, 2, height_ratios=[2, 1], width_ratios=[2, 1])

# Main bar chart - Current EV/EBITDA by company
ax1 = plt.subplot(gs[0, :])
tickers = [m['ticker'] for m in company_metrics]
ev_ebitda_values = [m['ev_ebitda'] for m in company_metrics]

bars = ax1.bar(range(len(tickers)), ev_ebitda_values, color='steelblue', alpha=0.8)
ax1.set_xticks(range(len(tickers)))
ax1.set_xticklabels(tickers, rotation=45, ha='right')
ax1.set_ylabel('EV/EBITDA Multiple', fontweight='bold', fontsize=12)
ax1.set_title('Current EV/EBITDA Multiples Across Companies', fontweight='bold', fontsize=14)
ax1.grid(True, alpha=0.3, axis='y')

# Add value labels on bars
for i, (bar, val) in enumerate(zip(bars, ev_ebitda_values)):
    ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, 
             f'{val:.1f}x', ha='center', va='bottom', fontsize=9)

# Add average line
avg_multiple = np.mean(ev_ebitda_values)
ax1.axhline(y=avg_multiple, color='red', linestyle='--', alpha=0.7, linewidth=2)
ax1.text(len(tickers) - 1, avg_multiple + 1, f'Avg: {avg_multiple:.1f}x', 
         color='red', fontweight='bold', fontsize=10)

# Sector grouping chart
ax2 = plt.subplot(gs[1, 0])
sectors = {
    'Tech': ['AAPL', 'MSFT', 'GOOGL', 'META', 'NVDA', 'NFLX', 'CRM'],
    'Consumer': ['AMZN', 'DIS', 'HD', 'KO', 'PG'],
    'Financial': ['BRK.B', 'JPM', 'MA', 'GS'],
    'Energy/Industrial': ['CVX', 'CAT', 'BA'],
    'Healthcare': ['JNJ', 'PFE', 'UNH']
}

sector_averages = {}
for sector, sector_tickers in sectors.items():
    sector_values = [m['ev_ebitda'] for m in company_metrics if m['ticker'] in sector_tickers]
    if sector_values:
        sector_averages[sector] = np.mean(sector_values)

sector_names = list(sector_averages.keys())
sector_avgs = list(sector_averages.values())

bars2 = ax2.bar(range(len(sector_names)), sector_avgs, color=['#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd'])
ax2.set_xticks(range(len(sector_names)))
ax2.set_xticklabels(sector_names, rotation=30, ha='right')
ax2.set_ylabel('Average EV/EBITDA', fontweight='bold')
ax2.set_title('Average EV/EBITDA by Sector', fontweight='bold')
ax2.grid(True, alpha=0.3, axis='y')

for bar, val in zip(bars2, sector_avgs):
    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, 
             f'{val:.1f}x', ha='center', va='bottom', fontsize=9)

# Summary statistics
ax3 = plt.subplot(gs[1, 1])
ax3.axis('off')

summary_text = f"""EV/EBITDA Summary Statistics

Highest: {max(ev_ebitda_values):.1f}x ({tickers[ev_ebitda_values.index(max(ev_ebitda_values))]})
Lowest: {min(ev_ebitda_values):.1f}x ({tickers[ev_ebitda_values.index(min(ev_ebitda_values))]})
Average: {avg_multiple:.1f}x
Median: {np.median(ev_ebitda_values):.1f}x

Total Companies: {len(company_metrics)}
Market Cap Range: ${min([m['market_cap'] for m in company_metrics]):.0f}B - ${max([m['market_cap'] for m in company_metrics]):.0f}B
"""

ax3.text(0.1, 0.9, summary_text, transform=ax3.transAxes, fontsize=11, 
         verticalalignment='top', fontfamily='monospace',
         bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

plt.tight_layout()
plt.savefig('charts/EV_EBITDA_Comparison_Summary.png', dpi=300, bbox_inches='tight')

print(f"\n✅ Created comparison summary with {len(company_metrics)} companies")
print(f"   Saved as: charts/EV_EBITDA_Comparison_Summary.png")

# Create a multi-line chart showing trends
fig2, ax = plt.subplots(figsize=(14, 8))

colors = plt.cm.tab20(np.linspace(0, 1, len(successful_tickers)))

print("\n📈 Creating trend comparison chart...")

for i, ticker in enumerate(successful_tickers[:10]):  # Limit to 10 for readability
    if ticker in companies:
        company_id = companies[ticker]
        
        # Get historical EV/EBITDA data
        ltm_data = supabase.table('ltm_time_series') \
            .select('as_of_date, ltm_ebitda') \
            .eq('company_id', company_id) \
            .order('as_of_date', desc=False) \
            .execute()
        
        if ltm_data.data:
            dates = [datetime.strptime(r['as_of_date'], '%Y-%m-%d') for r in ltm_data.data]
            ltm_values = [r['ltm_ebitda'] / 1e9 for r in ltm_data.data]
            
            ax.plot(dates, ltm_values, label=ticker, color=colors[i], linewidth=2, alpha=0.8)

ax.set_xlabel('Date', fontweight='bold', fontsize=12)
ax.set_ylabel('LTM EBITDA ($B)', fontweight='bold', fontsize=12)
ax.set_title('LTM EBITDA Trends - Top 10 Companies', fontweight='bold', fontsize=14)
ax.grid(True, alpha=0.3)
ax.legend(loc='upper left', bbox_to_anchor=(1, 1))

plt.tight_layout()
plt.savefig('charts/LTM_EBITDA_Trends.png', dpi=300, bbox_inches='tight')

print(f"   Saved as: charts/LTM_EBITDA_Trends.png")
print(f"\n✅ All comparison views created successfully!")
