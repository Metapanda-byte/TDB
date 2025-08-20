from supabase import create_client
import pandas as pd
from datetime import datetime, timedelta

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 ROLLING EV/EBITDA DEMONSTRATION")
print("=" * 80)
print("Enterprise Value = Market Cap + Total Debt - Cash")
print("EV/EBITDA = Enterprise Value / LTM Operating Income")
print("=" * 80)

# Focus on Apple for clear demonstration
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl = company.data
aapl_id = aapl['id']

print(f"\n🍎 APPLE (AAPL)")
print(f"Current Stock Price: ${aapl['price']}")
print(f"Market Cap: ${aapl['mkt_cap']/1e9:.1f}B")

# Get income statements for LTM calculations
income_statements = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

# Get balance sheets for debt and cash
balance_sheets = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'balance') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

# Get historical stock prices
market_data = supabase.table('market_data') \
    .select('date, close, volume') \
    .eq('company_id', aapl_id) \
    .order('date', desc=True) \
    .limit(750) \
    .execute()  # ~3 years of trading days

print(f"\n📅 Data Available:")
print(f"  Income Statements: {len(income_statements.data)} quarters")
print(f"  Balance Sheets: {len(balance_sheets.data)} quarters")
print(f"  Stock Prices: {len(market_data.data)} days")

# Create balance sheet lookup
balance_by_date = {}
for bs in balance_sheets.data:
    date = bs['period_end']
    balance_by_date[date] = bs['data']

# Function to get LTM operating income at a specific date
def get_ltm_operating_income(as_of_date):
    # Find the 4 most recent quarters before or on this date
    relevant_quarters = []
    for stmt in income_statements.data:
        if stmt['period_end'] <= as_of_date:
            relevant_quarters.append(stmt)
            if len(relevant_quarters) == 4:
                break
    
    if len(relevant_quarters) < 4:
        return None
    
    ltm_op_income = sum(q['data'].get('operatingIncome', 0) for q in relevant_quarters)
    return ltm_op_income

# Function to get debt and cash at a specific date
def get_balance_sheet_items(as_of_date):
    # Find the most recent balance sheet before or on this date
    for bs_date, bs_data in sorted(balance_by_date.items(), reverse=True):
        if bs_date <= as_of_date:
            total_debt = bs_data.get('totalDebt', 0)
            cash = bs_data.get('cashAndCashEquivalents', 0)
            return total_debt, cash
    return None, None

# Calculate rolling EV/EBITDA
print("\n📈 ROLLING EV/EBITDA (Monthly Snapshots)")
print("-" * 80)
print("Date       | Stock Price | Market Cap | Total Debt | Cash     | EV       | LTM EBITDA | EV/EBITDA")
print("-" * 80)

# Apple's approximate shares outstanding (in millions)
shares_outstanding = 15500  # ~15.5 billion shares

# Process monthly snapshots
results = []
for i in range(0, len(market_data.data), 20):  # Every ~20 trading days = 1 month
    price_data = market_data.data[i]
    date = price_data['date']
    stock_price = price_data['close']
    
    # Calculate market cap
    market_cap = stock_price * shares_outstanding * 1e6  # Convert to actual value
    
    # Get debt and cash
    total_debt, cash = get_balance_sheet_items(date)
    if total_debt is None:
        continue
    
    # Calculate Enterprise Value
    enterprise_value = market_cap + total_debt - cash
    
    # Get LTM Operating Income (EBITDA proxy)
    ltm_ebitda = get_ltm_operating_income(date)
    if ltm_ebitda is None or ltm_ebitda <= 0:
        continue
    
    # Calculate EV/EBITDA
    ev_ebitda_ratio = enterprise_value / ltm_ebitda
    
    results.append({
        'date': date,
        'price': stock_price,
        'market_cap': market_cap / 1e9,
        'debt': total_debt / 1e9,
        'cash': cash / 1e9,
        'ev': enterprise_value / 1e9,
        'ltm_ebitda': ltm_ebitda / 1e9,
        'ev_ebitda': ev_ebitda_ratio
    })
    
    print(f"{date} | ${stock_price:>10.2f} | ${market_cap/1e9:>9.1f}B | ${total_debt/1e9:>9.1f}B | ${cash/1e9:>7.1f}B | ${enterprise_value/1e9:>7.1f}B | ${ltm_ebitda/1e9:>9.1f}B | {ev_ebitda_ratio:>9.1f}x")

# Show summary statistics
if results:
    ev_ebitda_values = [r['ev_ebitda'] for r in results]
    print("\n📊 EV/EBITDA Statistics:")
    print(f"  Average: {sum(ev_ebitda_values)/len(ev_ebitda_values):.1f}x")
    print(f"  Min: {min(ev_ebitda_values):.1f}x")
    print(f"  Max: {max(ev_ebitda_values):.1f}x")
    print(f"  Current: {results[0]['ev_ebitda']:.1f}x")

print("\n✅ This shows how EV/EBITDA changes over time as:")
print("   - Stock price fluctuates (affecting market cap)")
print("   - Company takes on/pays down debt")
print("   - Cash position changes")
print("   - Operating income (EBITDA) grows or shrinks")

# SQL query example
print("\n📋 SQL Query for Current EV/EBITDA:")
print("-" * 80)
print("""
-- Calculate current EV/EBITDA for Apple
WITH latest_financials AS (
    -- Get latest balance sheet data
    SELECT 
        (data->>'totalDebt')::numeric as total_debt,
        (data->>'cashAndCashEquivalents')::numeric as cash
    FROM financial_statements fs
    JOIN companies c ON fs.company_id = c.id
    WHERE c.ticker = 'AAPL'
    AND fs.statement_type = 'balance'
    AND fs.period_type = 'quarterly'
    ORDER BY fs.period_end DESC
    LIMIT 1
),
ltm_ebitda AS (
    -- Calculate LTM Operating Income
    SELECT SUM((data->>'operatingIncome')::numeric) as ltm_operating_income
    FROM (
        SELECT data
        FROM financial_statements fs
        JOIN companies c ON fs.company_id = c.id
        WHERE c.ticker = 'AAPL'
        AND fs.statement_type = 'income'
        AND fs.period_type = 'quarterly'
        ORDER BY fs.period_end DESC
        LIMIT 4
    ) recent_quarters
),
current_market AS (
    SELECT 
        ticker,
        price,
        mkt_cap
    FROM companies
    WHERE ticker = 'AAPL'
)
SELECT 
    m.ticker,
    m.price as current_price,
    ROUND(m.mkt_cap / 1e9, 1) as market_cap_billions,
    ROUND(f.total_debt / 1e9, 1) as total_debt_billions,
    ROUND(f.cash / 1e9, 1) as cash_billions,
    ROUND((m.mkt_cap + f.total_debt - f.cash) / 1e9, 1) as enterprise_value_billions,
    ROUND(e.ltm_operating_income / 1e9, 1) as ltm_ebitda_billions,
    ROUND((m.mkt_cap + f.total_debt - f.cash) / e.ltm_operating_income, 1) as ev_ebitda_ratio
FROM current_market m
CROSS JOIN latest_financials f
CROSS JOIN ltm_ebitda e;
""")
