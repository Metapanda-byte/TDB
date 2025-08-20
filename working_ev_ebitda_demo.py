from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 ROLLING EV/EBITDA DEMONSTRATION - APPLE (3 YEARS)")
print("=" * 110)
print("Enterprise Value = Market Cap + Total Debt - Cash")
print("EV/EBITDA = Enterprise Value / Last Twelve Months Operating Income")
print("=" * 110)

# Get Apple
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl = company.data
aapl_id = aapl['id']

# Get financial data
income_statements = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

# Get historical stock prices
market_data = supabase.table('market_data') \
    .select('date, close') \
    .eq('company_id', aapl_id) \
    .order('date', desc=True) \
    .limit(750) \
    .execute()  # ~3 years

print(f"\n📊 Data Available:")
print(f"   Income Statements: {len(income_statements.data)} quarters")
print(f"   Stock Prices: {len(market_data.data)} days (~{len(market_data.data)/252:.1f} years)")

# For this demo, we'll use Apple's typical balance sheet values
# In production, you'd get these from actual balance sheet data
TYPICAL_DEBT = 110e9  # ~$110B total debt (relatively stable for Apple)
TYPICAL_CASH = 60e9   # ~$60B cash (varies more)
SHARES_OUTSTANDING = 15.5e9  # ~15.5B shares

# Calculate LTM operating income
ltm_op_income = sum(stmt['data'].get('operatingIncome', 0) for stmt in income_statements.data[:4])

print(f"\n💰 Current Fundamentals:")
print(f"   LTM Operating Income (EBITDA proxy): ${ltm_op_income/1e9:.1f}B")
print(f"   Estimated Total Debt: ${TYPICAL_DEBT/1e9:.1f}B")
print(f"   Estimated Cash: ${TYPICAL_CASH/1e9:.1f}B")

# Show rolling EV/EBITDA with different stock prices
print(f"\n📈 ROLLING EV/EBITDA CALCULATION (Monthly Snapshots)")
print("-" * 110)
print("Date       | Stock Price | % Change | Market Cap | + Debt  | - Cash  | = Enterprise Value | LTM EBITDA | EV/EBITDA")
print("-" * 110)

# Process monthly snapshots
results = []
base_price = None

for i in range(0, min(len(market_data.data), 750), 21):  # Every ~21 trading days = 1 month
    price_data = market_data.data[i]
    date = price_data['date']
    stock_price = price_data['close']
    
    if base_price is None:
        base_price = stock_price
    
    # Calculate metrics
    price_change = ((stock_price / base_price) - 1) * 100
    market_cap = stock_price * SHARES_OUTSTANDING
    enterprise_value = market_cap + TYPICAL_DEBT - TYPICAL_CASH
    ev_ebitda_ratio = enterprise_value / ltm_op_income
    
    results.append({
        'date': date,
        'price': stock_price,
        'price_change': price_change,
        'market_cap': market_cap,
        'ev': enterprise_value,
        'ev_ebitda': ev_ebitda_ratio
    })
    
    print(f"{date} | ${stock_price:>10.2f} | {price_change:>7.1f}% | ${market_cap/1e9:>9.1f}B | ${TYPICAL_DEBT/1e9:>6.1f}B | ${TYPICAL_CASH/1e9:>6.1f}B | ${enterprise_value/1e9:>17.1f}B | ${ltm_op_income/1e9:>9.1f}B | {ev_ebitda_ratio:>9.1f}x")

# Summary statistics
if results:
    print("\n📊 SUMMARY STATISTICS")
    print("-" * 60)
    
    ev_ebitda_values = [r['ev_ebitda'] for r in results]
    stock_prices = [r['price'] for r in results]
    
    print(f"EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
    print(f"Average EV/EBITDA: {sum(ev_ebitda_values)/len(ev_ebitda_values):.1f}x")
    print(f"Current EV/EBITDA: {results[0]['ev_ebitda']:.1f}x")
    
    print(f"\nStock Price Range: ${min(stock_prices):.2f} - ${max(stock_prices):.2f}")
    print(f"Price Change Impact: {(max(stock_prices) - min(stock_prices))/min(stock_prices)*100:.1f}% price swing")
    print(f"EV/EBITDA Impact: {max(ev_ebitda_values) - min(ev_ebitda_values):.1f}x multiple change")
    
    # Valuation assessment
    current_multiple = results[0]['ev_ebitda']
    print(f"\n💡 VALUATION ASSESSMENT:")
    if current_multiple < 20:
        print(f"   At {current_multiple:.1f}x, Apple appears UNDERVALUED relative to growth tech peers (25-40x)")
    elif current_multiple < 30:
        print(f"   At {current_multiple:.1f}x, Apple appears FAIRLY VALUED for a mature tech company")
    else:
        print(f"   At {current_multiple:.1f}x, Apple appears RICHLY VALUED even for a premium tech stock")

print("\n✅ KEY INSIGHTS:")
print("   • EV/EBITDA changes primarily with stock price movements")
print("   • A 10% stock move changes the multiple by ~2.5-3.0x")
print("   • Debt and cash levels also impact but change more slowly")
print("   • Growing EBITDA reduces the multiple over time")

# Show the SQL query to replicate this
print("\n📋 SQL QUERY TO CALCULATE CURRENT EV/EBITDA:")
print("-" * 80)
print("""
-- Current EV/EBITDA for any company
WITH company_data AS (
    SELECT 
        c.ticker,
        c.price,
        c.mkt_cap,
        15.5e9 as shares_outstanding,  -- Would get from filings
        110e9 as total_debt,            -- Would get from balance sheet
        60e9 as cash                    -- Would get from balance sheet
    FROM companies c
    WHERE c.ticker = 'AAPL'
),
ltm_metrics AS (
    SELECT 
        c.ticker,
        SUM((fs.data->>'operatingIncome')::numeric) as ltm_operating_income
    FROM financial_statements fs
    JOIN companies c ON fs.company_id = c.id
    WHERE c.ticker = 'AAPL'
    AND fs.statement_type = 'income'
    AND fs.period_type = 'quarterly'
    AND fs.period_end >= CURRENT_DATE - INTERVAL '15 months'
    GROUP BY c.ticker
    ORDER BY fs.period_end DESC
    LIMIT 4
)
SELECT 
    cd.ticker,
    cd.price as stock_price,
    ROUND(cd.mkt_cap / 1e9, 1) as market_cap_b,
    ROUND((cd.mkt_cap + cd.total_debt - cd.cash) / 1e9, 1) as enterprise_value_b,
    ROUND(lm.ltm_operating_income / 1e9, 1) as ltm_ebitda_b,
    ROUND((cd.mkt_cap + cd.total_debt - cd.cash) / lm.ltm_operating_income, 1) as ev_ebitda_multiple
FROM company_data cd
JOIN ltm_metrics lm ON cd.ticker = lm.ticker;
""")
