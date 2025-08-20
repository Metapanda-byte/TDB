import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client
import numpy as np

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 CREATING PROPER ROLLING EV/EBITDA CHART")
print("=" * 80)

# Get Apple data
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Get all income statements for shares outstanding
income_data = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=False) \
    .execute()

# Create lookup for shares outstanding by quarter
shares_by_quarter = {}
for stmt in income_data.data:
    date = stmt['period_end']
    shares = stmt['data'].get('weightedAverageShsOut', 0)
    shares_by_quarter[date] = shares

# Get all balance sheet data
balance_data = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'balance') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=False) \
    .execute()

# Create lookup for debt and cash by quarter
balance_by_quarter = {}
for stmt in balance_data.data:
    date = stmt['period_end']
    balance_by_quarter[date] = {
        'debt': stmt['data'].get('totalDebt', 0),
        'cash': stmt['data'].get('cashAndCashEquivalents', 0)
    }

# Get all LTM data
ltm_data = supabase.table('ltm_time_series') \
    .select('as_of_date, ltm_ebitda') \
    .eq('company_id', aapl_id) \
    .order('as_of_date', desc=False) \
    .execute()

# Create lookup for LTM EBITDA
ltm_by_date = {}
for record in ltm_data.data:
    ltm_by_date[record['as_of_date']] = record['ltm_ebitda']

# Get daily stock prices for last 2 years
market_data = supabase.table('market_data') \
    .select('date, close') \
    .eq('company_id', aapl_id) \
    .gte('date', '2023-01-01') \
    .order('date', desc=False) \
    .execute()

print(f"📊 Data loaded:")
print(f"  Daily prices: {len(market_data.data)}")
print(f"  LTM records: {len(ltm_data.data)}")
print(f"  Balance sheets: {len(balance_data.data)}")

# Calculate daily EV/EBITDA
dates = []
stock_prices = []
ev_ebitda_values = []
ltm_ebitda_values = []
debt_values = []
cash_values = []
shares_values = []

# Sort quarter dates
quarter_dates = sorted(set(shares_by_quarter.keys()) & set(balance_by_quarter.keys()) & set(ltm_by_date.keys()))

for price_data in market_data.data:
    date_str = price_data['date']
    stock_price = price_data['close']
    
    # Find the most recent quarter data before or on this date
    relevant_quarter = None
    for q_date in reversed(quarter_dates):
        if q_date <= date_str:
            relevant_quarter = q_date
            break
    
    if not relevant_quarter:
        continue
    
    # Get data for this date
    shares = shares_by_quarter.get(relevant_quarter, 0)
    debt = balance_by_quarter[relevant_quarter]['debt']
    cash = balance_by_quarter[relevant_quarter]['cash']
    ltm_ebitda = ltm_by_date.get(relevant_quarter, 0)
    
    if shares <= 0 or ltm_ebitda <= 0:
        continue
    
    # Calculate EV/EBITDA
    market_cap = stock_price * shares
    enterprise_value = market_cap + debt - cash
    ev_ebitda = enterprise_value / ltm_ebitda
    
    dates.append(datetime.strptime(date_str, '%Y-%m-%d'))
    stock_prices.append(stock_price)
    ev_ebitda_values.append(ev_ebitda)
    ltm_ebitda_values.append(ltm_ebitda / 1e9)
    debt_values.append(debt / 1e9)
    cash_values.append(cash / 1e9)
    shares_values.append(shares / 1e9)

print(f"\n📈 Calculated {len(dates)} daily EV/EBITDA points")

# Create comprehensive chart
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))

# 1. EV/EBITDA Multiple (with quarterly steps visible)
ax1.plot(dates, ev_ebitda_values, color='#1f77b4', linewidth=1.5, alpha=0.9)
ax1.set_ylabel('EV/EBITDA Multiple', fontweight='bold', fontsize=12)
ax1.set_title('Apple - Daily EV/EBITDA Multiple (Real Data)', fontweight='bold', fontsize=14)
ax1.grid(True, alpha=0.3)

# Add average line
avg_multiple = np.mean(ev_ebitda_values)
ax1.axhline(y=avg_multiple, color='red', linestyle='--', alpha=0.7, linewidth=2)
ax1.text(dates[len(dates)//4], avg_multiple + 0.5, f'Average: {avg_multiple:.1f}x', 
         color='red', fontweight='bold', fontsize=10)

# 2. LTM EBITDA (showing quarterly changes)
ax2.plot(dates, ltm_ebitda_values, color='#ff7f0e', linewidth=2, alpha=0.9)
ax2.set_ylabel('LTM EBITDA ($B)', fontweight='bold', fontsize=12)
ax2.set_title('Apple - LTM EBITDA (Changes Quarterly)', fontweight='bold', fontsize=14)
ax2.grid(True, alpha=0.3)
ax2.set_ylim(min(ltm_ebitda_values) * 0.95, max(ltm_ebitda_values) * 1.05)

# 3. Stock Price
ax3.plot(dates, stock_prices, color='#2ca02c', linewidth=1.5, alpha=0.9)
ax3.set_ylabel('Stock Price ($)', fontweight='bold', fontsize=12)
ax3.set_title('Apple - Daily Stock Price', fontweight='bold', fontsize=14)
ax3.grid(True, alpha=0.3)

# 4. Components Panel
ax4_twin = ax4.twinx()
ax4.plot(dates, debt_values, color='#d62728', linewidth=2, alpha=0.8, label='Total Debt')
ax4.plot(dates, cash_values, color='#17becf', linewidth=2, alpha=0.8, label='Cash')
ax4_twin.plot(dates, shares_values, color='#9467bd', linewidth=2, alpha=0.8, label='Shares (B)', linestyle='--')

ax4.set_ylabel('Debt/Cash ($B)', fontweight='bold', fontsize=12)
ax4_twin.set_ylabel('Shares Outstanding (B)', fontweight='bold', fontsize=12)
ax4.set_title('Balance Sheet Components', fontweight='bold', fontsize=14)
ax4.grid(True, alpha=0.3)
ax4.legend(loc='upper left')
ax4_twin.legend(loc='upper right')

# Format all x-axes
for ax in [ax1, ax2, ax3, ax4]:
    ax.tick_params(axis='x', rotation=45)
    ax.xaxis.set_major_locator(plt.MaxNLocator(6))

plt.tight_layout()
plt.savefig('apple_proper_rolling_ev_ebitda.png', dpi=300, bbox_inches='tight')

# Print analysis
print(f"\n📊 ANALYSIS SUMMARY:")
print(f"  EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
print(f"  Average Multiple: {avg_multiple:.1f}x")
print(f"  Current Multiple: {ev_ebitda_values[-1]:.1f}x")
print(f"\n  LTM EBITDA Range: ${min(ltm_ebitda_values):.1f}B - ${max(ltm_ebitda_values):.1f}B")
print(f"  Current LTM EBITDA: ${ltm_ebitda_values[-1]:.1f}B")
print(f"\n  Stock Price Range: ${min(stock_prices):.2f} - ${max(stock_prices):.2f}")
print(f"  Current Price: ${stock_prices[-1]:.2f}")

# Check for quarterly changes
unique_ebitda = len(set(ltm_ebitda_values))
print(f"\n✅ VERIFICATION:")
print(f"  Unique LTM EBITDA values: {unique_ebitda} (quarterly changes visible)")
print(f"  Debt changes: {len(set(debt_values))} unique values")
print(f"  Cash changes: {len(set(cash_values))} unique values")
print(f"  Share count changes: {len(set(shares_values))} unique values (buybacks)")

print(f"\n✅ Chart saved as 'apple_proper_rolling_ev_ebitda.png'")
plt.show()
