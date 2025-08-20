import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 Creating Daily EV/EBITDA Chart for Apple...")

# Get Apple data
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl = company.data
aapl_id = aapl['id']

# Get LTM Operating Income (EBITDA proxy)
income_statements = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .limit(4) \
    .execute()

ltm_op_income = sum(stmt['data'].get('operatingIncome', 0) for stmt in income_statements.data)

# Get ALL daily stock prices for the last year
market_data = supabase.table('market_data') \
    .select('date, close') \
    .eq('company_id', aapl_id) \
    .gte('date', '2024-01-01') \
    .order('date', desc=False) \
    .execute()

print(f"📈 Data Points: {len(market_data.data)} daily prices")
print(f"💰 LTM Operating Income: ${ltm_op_income/1e9:.1f}B")

# Constants for calculation
SHARES_OUTSTANDING = 15.5e9  # 15.5B shares
TYPICAL_DEBT = 110e9  # $110B debt
TYPICAL_CASH = 60e9   # $60B cash

# Calculate daily EV/EBITDA
dates = []
ev_ebitda_values = []
stock_prices = []

for price_data in market_data.data:
    date = datetime.strptime(price_data['date'], '%Y-%m-%d')
    stock_price = price_data['close']
    
    # Calculate EV/EBITDA
    market_cap = stock_price * SHARES_OUTSTANDING
    enterprise_value = market_cap + TYPICAL_DEBT - TYPICAL_CASH
    ev_ebitda = enterprise_value / ltm_op_income
    
    dates.append(date)
    ev_ebitda_values.append(ev_ebitda)
    stock_prices.append(stock_price)

# Create the chart
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), sharex=True)

# Top chart: EV/EBITDA
ax1.plot(dates, ev_ebitda_values, color='#1f77b4', linewidth=1.5, alpha=0.8)
ax1.set_ylabel('EV/EBITDA Multiple', fontsize=12, fontweight='bold')
ax1.set_title('Apple (AAPL) - Daily Rolling EV/EBITDA Multiple', fontsize=14, fontweight='bold', pad=20)
ax1.grid(True, alpha=0.3)
ax1.set_ylim(min(ev_ebitda_values) * 0.95, max(ev_ebitda_values) * 1.05)

# Add horizontal reference lines
avg_ev_ebitda = sum(ev_ebitda_values) / len(ev_ebitda_values)
ax1.axhline(y=avg_ev_ebitda, color='red', linestyle='--', alpha=0.7, linewidth=1)
ax1.text(dates[len(dates)//4], avg_ev_ebitda + 0.5, f'Average: {avg_ev_ebitda:.1f}x', 
         color='red', fontweight='bold')

# Bottom chart: Stock Price
ax2.plot(dates, stock_prices, color='#2ca02c', linewidth=1.5, alpha=0.8)
ax2.set_ylabel('Stock Price ($)', fontsize=12, fontweight='bold')
ax2.set_xlabel('Date', fontsize=12, fontweight='bold')
ax2.grid(True, alpha=0.3)

# Format x-axis
plt.xticks(rotation=45)
plt.tight_layout()

# Add statistics text box
stats_text = f"""
Key Statistics (2024):
• EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x
• Average: {avg_ev_ebitda:.1f}x
• Current: {ev_ebitda_values[-1]:.1f}x
• Stock Range: ${min(stock_prices):.2f} - ${max(stock_prices):.2f}
• LTM EBITDA: ${ltm_op_income/1e9:.1f}B
"""

ax1.text(0.02, 0.98, stats_text, transform=ax1.transAxes, fontsize=10,
         verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))

# Save the chart
plt.savefig('apple_daily_ev_ebitda.png', dpi=300, bbox_inches='tight')
print("\n✅ Chart saved as 'apple_daily_ev_ebitda.png'")

# Show key insights
print(f"\n📊 DAILY EV/EBITDA ANALYSIS:")
print(f"   Data Points: {len(ev_ebitda_values)} trading days")
print(f"   EV/EBITDA Range: {min(ev_ebitda_values):.1f}x to {max(ev_ebitda_values):.1f}x")
print(f"   Average Multiple: {avg_ev_ebitda:.1f}x")
print(f"   Current Multiple: {ev_ebitda_values[-1]:.1f}x")
print(f"   Volatility: {(max(ev_ebitda_values) - min(ev_ebitda_values)):.1f}x spread")

# Find extreme dates
min_idx = ev_ebitda_values.index(min(ev_ebitda_values))
max_idx = ev_ebitda_values.index(max(ev_ebitda_values))

print(f"\n🔍 EXTREME VALUES:")
print(f"   Lowest EV/EBITDA: {min(ev_ebitda_values):.1f}x on {dates[min_idx].strftime('%Y-%m-%d')} (${stock_prices[min_idx]:.2f})")
print(f"   Highest EV/EBITDA: {max(ev_ebitda_values):.1f}x on {dates[max_idx].strftime('%Y-%m-%d')} (${stock_prices[max_idx]:.2f})")

plt.show()
