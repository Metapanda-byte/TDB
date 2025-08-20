import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

# Sample data from the SQL query (first 100 points for visualization)
data = [
    {"date": "2024-09-30", "stock_price": 233.00, "ltm_ebitda_b": 127.0, "debt_b": 119.059, "cash_b": 29.943, "ev_ebitda_multiple": 29.14},
    {"date": "2024-10-01", "stock_price": 226.21, "ltm_ebitda_b": 127.0, "debt_b": 119.059, "cash_b": 29.943, "ev_ebitda_multiple": 28.31},
    {"date": "2024-10-02", "stock_price": 226.78, "ltm_ebitda_b": 127.0, "debt_b": 119.059, "cash_b": 29.943, "ev_ebitda_multiple": 28.38},
    {"date": "2024-10-03", "stock_price": 225.67, "ltm_ebitda_b": 127.0, "debt_b": 119.059, "cash_b": 29.943, "ev_ebitda_multiple": 28.24},
    {"date": "2024-10-04", "stock_price": 226.80, "ltm_ebitda_b": 127.0, "debt_b": 119.059, "cash_b": 29.943, "ev_ebitda_multiple": 28.38},
    {"date": "2024-12-30", "stock_price": 252.20, "ltm_ebitda_b": 127.0, "debt_b": 96.799, "cash_b": 30.299, "ev_ebitda_multiple": 31.30},
    {"date": "2024-12-31", "stock_price": 250.42, "ltm_ebitda_b": 127.0, "debt_b": 96.799, "cash_b": 30.299, "ev_ebitda_multiple": 31.09},
    {"date": "2025-01-02", "stock_price": 243.85, "ltm_ebitda_b": 127.0, "debt_b": 96.799, "cash_b": 30.299, "ev_ebitda_multiple": 30.28},
    {"date": "2025-03-31", "stock_price": 222.13, "ltm_ebitda_b": 127.0, "debt_b": 98.186, "cash_b": 28.162, "ev_ebitda_multiple": 27.66},
    {"date": "2025-04-01", "stock_price": 223.19, "ltm_ebitda_b": 127.0, "debt_b": 98.186, "cash_b": 28.162, "ev_ebitda_multiple": 27.79},
    {"date": "2025-06-30", "stock_price": 205.17, "ltm_ebitda_b": 127.0, "debt_b": 101.698, "cash_b": 30.465, "ev_ebitda_multiple": 25.60},
    {"date": "2025-07-01", "stock_price": 207.82, "ltm_ebitda_b": 127.0, "debt_b": 101.698, "cash_b": 30.465, "ev_ebitda_multiple": 25.92},
    {"date": "2025-08-19", "stock_price": 231.95, "ltm_ebitda_b": 127.0, "debt_b": 101.698, "cash_b": 30.465, "ev_ebitda_multiple": 28.87}
]

print("📊 Creating Real Daily EV/EBITDA Chart")
print("=" * 60)

# Convert to lists for plotting
dates = [datetime.strptime(row['date'], '%Y-%m-%d') for row in data]
stock_prices = [row['stock_price'] for row in data]
ltm_ebitda_values = [row['ltm_ebitda_b'] for row in data]
debt_values = [row['debt_b'] for row in data]
cash_values = [row['cash_b'] for row in data]
ev_ebitda_values = [row['ev_ebitda_multiple'] for row in data]

# Create 4-panel chart
fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))

# 1. EV/EBITDA Multiple
ax1.plot(dates, ev_ebitda_values, color='#1f77b4', linewidth=2, marker='o', markersize=3)
ax1.set_ylabel('EV/EBITDA Multiple', fontweight='bold')
ax1.set_title('Apple EV/EBITDA Multiple (Real Data)', fontweight='bold')
ax1.grid(True, alpha=0.3)

avg_ev_ebitda = sum(ev_ebitda_values) / len(ev_ebitda_values)
ax1.axhline(y=avg_ev_ebitda, color='red', linestyle='--', alpha=0.7)
ax1.text(dates[2], avg_ev_ebitda + 0.3, f'Avg: {avg_ev_ebitda:.1f}x', color='red', fontweight='bold')

# 2. Stock Price
ax2.plot(dates, stock_prices, color='#2ca02c', linewidth=2, marker='o', markersize=3)
ax2.set_ylabel('Stock Price ($)', fontweight='bold')
ax2.set_title('Apple Stock Price', fontweight='bold')
ax2.grid(True, alpha=0.3)

# 3. LTM EBITDA (should be flat but showing the issue)
ax3.plot(dates, ltm_ebitda_values, color='#ff7f0e', linewidth=3, marker='s', markersize=4)
ax3.set_ylabel('LTM EBITDA ($B)', fontweight='bold')
ax3.set_title('Apple LTM EBITDA (ISSUE: Should Change!)', fontweight='bold', color='red')
ax3.grid(True, alpha=0.3)
ax3.text(dates[2], 127.5, '⚠️ FLAT - NEEDS MORE QUARTERS!', color='red', fontweight='bold', fontsize=12)

# 4. Debt vs Cash (these DO change)
ax4.plot(dates, debt_values, color='#d62728', linewidth=2, marker='^', markersize=4, label='Total Debt')
ax4.plot(dates, cash_values, color='#17becf', linewidth=2, marker='v', markersize=4, label='Cash')
ax4.set_ylabel('Amount ($B)', fontweight='bold')
ax4.set_title('Apple Debt vs Cash (Real Changes)', fontweight='bold')
ax4.grid(True, alpha=0.3)
ax4.legend()

# Format all x-axes
for ax in [ax1, ax2, ax3, ax4]:
    ax.tick_params(axis='x', rotation=45)

plt.tight_layout()
plt.savefig('apple_real_ev_ebitda_with_issues.png', dpi=300, bbox_inches='tight')

print(f"\n📊 ANALYSIS OF REAL DATA:")
print(f"   Data Points: {len(dates)}")
print(f"   EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
print(f"   Stock Price Range: ${min(stock_prices):.2f} - ${max(stock_prices):.2f}")
print(f"   LTM EBITDA: ${min(ltm_ebitda_values):.1f}B - ${max(ltm_ebitda_values):.1f}B")

# Check unique values
unique_ebitda = len(set(ltm_ebitda_values))
unique_debt = len(set(debt_values))
unique_cash = len(set(cash_values))

print(f"\n🔍 DATA VERIFICATION:")
print(f"   Unique LTM EBITDA values: {unique_ebitda} (❌ Should be >1)")
print(f"   Unique Debt values: {unique_debt} (✅ Changes quarterly)")
print(f"   Unique Cash values: {unique_cash} (✅ Changes quarterly)")

print(f"\n⚠️  ISSUE IDENTIFIED:")
print("   - LTM EBITDA is flat because we only have 4 quarters of data")
print("   - Need to load more historical quarters to see LTM changes")
print("   - Debt and cash ARE changing quarterly (good!)")

print(f"\n✅ Chart saved as 'apple_real_ev_ebitda_with_issues.png'")
plt.show()
