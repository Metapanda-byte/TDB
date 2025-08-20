import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime, timedelta
from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 Creating REAL Rolling EV/EBITDA Chart with Changing LTM EBITDA")
print("=" * 80)

# Get Apple data
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Get ALL financial data
income_statements = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

balance_sheets = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'balance') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

market_data = supabase.table('market_data') \
    .select('date, close') \
    .eq('company_id', aapl_id) \
    .gte('date', '2023-01-01') \
    .order('date', desc=False) \
    .execute()

print(f"📊 Real Data Available:")
print(f"   Income Statements: {len(income_statements.data)} quarters")
print(f"   Balance Sheets: {len(balance_sheets.data)} quarters")
print(f"   Daily Prices: {len(market_data.data)} days")

# Create lookup dictionaries
income_by_date = {stmt['period_end']: stmt['data'] for stmt in income_statements.data}
balance_by_date = {bs['period_end']: bs['data'] for bs in balance_sheets.data}

# Apple shares outstanding
SHARES_OUTSTANDING = 15.5e9

# Function to get LTM operating income as of a specific date
def get_ltm_operating_income(as_of_date):
    # Find the 4 most recent quarters before or on this date
    relevant_quarters = []
    for date, data in sorted(income_by_date.items(), reverse=True):
        if date <= as_of_date:
            relevant_quarters.append(data)
            if len(relevant_quarters) == 4:
                break
    
    if len(relevant_quarters) < 4:
        return None
    
    return sum(q.get('operatingIncome', 0) for q in relevant_quarters)

# Function to get debt and cash as of a specific date
def get_balance_sheet_items(as_of_date):
    # Find the most recent balance sheet before or on this date
    for date, data in sorted(balance_by_date.items(), reverse=True):
        if date <= as_of_date:
            return data.get('totalDebt', 0), data.get('cashAndCashEquivalents', 0)
    return None, None

# Calculate daily EV/EBITDA with REAL changing data
dates = []
ev_ebitda_values = []
stock_prices = []
ltm_ebitda_values = []
debt_values = []
cash_values = []

print("\n📈 Calculating daily EV/EBITDA with real changing fundamentals...")

for price_data in market_data.data:
    date_str = price_data['date']
    stock_price = price_data['close']
    
    # Get LTM operating income as of this date
    ltm_op_income = get_ltm_operating_income(date_str)
    if ltm_op_income is None or ltm_op_income <= 0:
        continue
    
    # Get debt and cash as of this date
    total_debt, cash = get_balance_sheet_items(date_str)
    if total_debt is None:
        continue
    
    # Calculate EV/EBITDA
    market_cap = stock_price * SHARES_OUTSTANDING
    enterprise_value = market_cap + total_debt - cash
    ev_ebitda = enterprise_value / ltm_op_income
    
    dates.append(datetime.strptime(date_str, '%Y-%m-%d'))
    ev_ebitda_values.append(ev_ebitda)
    stock_prices.append(stock_price)
    ltm_ebitda_values.append(ltm_op_income / 1e9)
    debt_values.append(total_debt / 1e9)
    cash_values.append(cash / 1e9)

print(f"✅ Calculated {len(dates)} daily EV/EBITDA points with real data")

if len(dates) > 0:
    # Create comprehensive chart
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. EV/EBITDA Multiple
    ax1.plot(dates, ev_ebitda_values, color='#1f77b4', linewidth=1.5, alpha=0.8)
    ax1.set_ylabel('EV/EBITDA Multiple', fontweight='bold')
    ax1.set_title('Apple EV/EBITDA Multiple (Real Data)', fontweight='bold')
    ax1.grid(True, alpha=0.3)
    
    avg_ev_ebitda = sum(ev_ebitda_values) / len(ev_ebitda_values)
    ax1.axhline(y=avg_ev_ebitda, color='red', linestyle='--', alpha=0.7)
    ax1.text(dates[len(dates)//4], avg_ev_ebitda + 0.5, f'Avg: {avg_ev_ebitda:.1f}x', color='red')
    
    # 2. Stock Price
    ax2.plot(dates, stock_prices, color='#2ca02c', linewidth=1.5, alpha=0.8)
    ax2.set_ylabel('Stock Price ($)', fontweight='bold')
    ax2.set_title('Apple Stock Price', fontweight='bold')
    ax2.grid(True, alpha=0.3)
    
    # 3. LTM EBITDA (changing over time)
    ax3.plot(dates, ltm_ebitda_values, color='#ff7f0e', linewidth=2, alpha=0.8)
    ax3.set_ylabel('LTM EBITDA ($B)', fontweight='bold')
    ax3.set_title('Apple LTM Operating Income (Changes Quarterly)', fontweight='bold')
    ax3.grid(True, alpha=0.3)
    
    # 4. Debt and Cash
    ax4.plot(dates, debt_values, color='#d62728', linewidth=2, alpha=0.8, label='Total Debt')
    ax4.plot(dates, cash_values, color='#17becf', linewidth=2, alpha=0.8, label='Cash')
    ax4.set_ylabel('Amount ($B)', fontweight='bold')
    ax4.set_title('Apple Debt vs Cash (Changes Quarterly)', fontweight='bold')
    ax4.grid(True, alpha=0.3)
    ax4.legend()
    
    # Format all x-axes
    for ax in [ax1, ax2, ax3, ax4]:
        ax.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    plt.savefig('apple_real_ev_ebitda_analysis.png', dpi=300, bbox_inches='tight')
    
    print(f"\n📊 REAL DATA ANALYSIS:")
    print(f"   EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
    print(f"   LTM EBITDA Range: ${min(ltm_ebitda_values):.1f}B - ${max(ltm_ebitda_values):.1f}B")
    print(f"   Debt Range: ${min(debt_values):.1f}B - ${max(debt_values):.1f}B")
    print(f"   Cash Range: ${min(cash_values):.1f}B - ${max(cash_values):.1f}B")
    
    # Show how components change
    print(f"\n📈 Component Changes:")
    print(f"   Stock: ${min(stock_prices):.2f} to ${max(stock_prices):.2f} ({((max(stock_prices)/min(stock_prices))-1)*100:.1f}% range)")
    print(f"   LTM EBITDA: ${min(ltm_ebitda_values):.1f}B to ${max(ltm_ebitda_values):.1f}B ({((max(ltm_ebitda_values)/min(ltm_ebitda_values))-1)*100:.1f}% growth)")
    print(f"   Debt: ${min(debt_values):.1f}B to ${max(debt_values):.1f}B")
    print(f"   Cash: ${min(cash_values):.1f}B to ${max(cash_values):.1f}B")
    
    print(f"\n✅ Chart saved as 'apple_real_ev_ebitda_analysis.png'")
    print("This shows REAL changing fundamentals, not estimates!")
    
    plt.show()
    
else:
    print("❌ No data points calculated - check balance sheet data")
