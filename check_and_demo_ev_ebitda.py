from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 ROLLING EV/EBITDA DEMONSTRATION FOR APPLE")
print("=" * 90)

# Get Apple data
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl = company.data
aapl_id = aapl['id']

# Check what balance sheet data we have
balance_sheets = supabase.table('financial_statements') \
    .select('period_end, statement_type, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'balance') \
    .order('period_end', desc=True) \
    .limit(4) \
    .execute()

print(f"Balance sheets available: {len(balance_sheets.data)}")

if balance_sheets.data:
    # Get the latest balance sheet
    latest_bs = balance_sheets.data[0]
    total_debt = latest_bs['data'].get('totalDebt', 0)
    cash = latest_bs['data'].get('cashAndCashEquivalents', 0)
    
    print(f"\n💰 Latest Balance Sheet ({latest_bs['period_end']}):")
    print(f"   Total Debt: ${total_debt/1e9:.1f}B")
    print(f"   Cash & Equivalents: ${cash/1e9:.1f}B")
    
    # Calculate current EV
    market_cap = aapl['mkt_cap']
    enterprise_value = market_cap + total_debt - cash
    
    print(f"\n📈 Current Valuation:")
    print(f"   Stock Price: ${aapl['price']}")
    print(f"   Market Cap: ${market_cap/1e9:.1f}B")
    print(f"   + Total Debt: ${total_debt/1e9:.1f}B")
    print(f"   - Cash: ${cash/1e9:.1f}B")
    print(f"   = Enterprise Value: ${enterprise_value/1e9:.1f}B")
    
    # Get LTM Operating Income
    income_stmts = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', aapl_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=True) \
        .limit(4) \
        .execute()
    
    ltm_op_income = sum(stmt['data'].get('operatingIncome', 0) for stmt in income_stmts.data)
    
    print(f"\n📊 LTM Operating Income (EBITDA proxy):")
    for stmt in income_stmts.data:
        op_inc = stmt['data'].get('operatingIncome', 0)
        print(f"   {stmt['period_end']}: ${op_inc/1e9:.1f}B")
    print(f"   LTM Total: ${ltm_op_income/1e9:.1f}B")
    
    # Calculate EV/EBITDA
    ev_ebitda = enterprise_value / ltm_op_income
    
    print(f"\n🎯 EV/EBITDA Calculation:")
    print(f"   Enterprise Value: ${enterprise_value/1e9:.1f}B")
    print(f"   ÷ LTM EBITDA: ${ltm_op_income/1e9:.1f}B")
    print(f"   = EV/EBITDA: {ev_ebitda:.1f}x")
    
    # Show historical stock prices to demonstrate rolling calculation
    print(f"\n📈 ROLLING EV/EBITDA OVER TIME (Using current debt/cash levels)")
    print("-" * 90)
    print("Date       | Stock Price | Market Cap | Enterprise Value | LTM EBITDA | EV/EBITDA")
    print("-" * 90)
    
    # Get historical prices
    prices = supabase.table('market_data') \
        .select('date, close') \
        .eq('company_id', aapl_id) \
        .order('date', desc=True) \
        .limit(252) \
        .execute()  # ~1 year of trading days
    
    # Apple's shares outstanding (approximate)
    shares = 15.5e9
    
    # Show monthly snapshots
    for i in range(0, min(len(prices.data), 252), 21):  # Every ~21 trading days = 1 month
        price_data = prices.data[i]
        stock_price = price_data['close']
        date = price_data['date']
        
        # Calculate metrics
        market_cap = stock_price * shares
        enterprise_value = market_cap + total_debt - cash  # Using current debt/cash for simplicity
        ev_ebitda = enterprise_value / ltm_op_income
        
        print(f"{date} | ${stock_price:>10.2f} | ${market_cap/1e9:>9.1f}B | ${enterprise_value/1e9:>15.1f}B | ${ltm_op_income/1e9:>9.1f}B | {ev_ebitda:>9.1f}x")
    
    print("\n💡 Key Insights:")
    print("   - EV/EBITDA shows how many years of EBITDA it takes to buy the entire company")
    print("   - Apple's current EV/EBITDA of ~{:.1f}x is {} compared to historical tech averages".format(
        ev_ebitda, 
        "low" if ev_ebitda < 15 else "moderate" if ev_ebitda < 25 else "high"
    ))
    print("   - The ratio changes as stock price moves, even with constant EBITDA")
    
else:
    print("\n⚠️ No balance sheet data found. Here's a simplified calculation:")
    
    # Use typical values for demonstration
    print("\n📊 SIMPLIFIED EV/EBITDA CALCULATION (Using estimates)")
    print("-" * 60)
    
    # Typical Apple values
    typical_debt = 120e9  # ~$120B debt
    typical_cash = 60e9   # ~$60B cash
    
    market_cap = aapl['mkt_cap']
    enterprise_value = market_cap + typical_debt - typical_cash
    
    # Get LTM Operating Income
    income_stmts = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', aapl_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=True) \
        .limit(4) \
        .execute()
    
    ltm_op_income = sum(stmt['data'].get('operatingIncome', 0) for stmt in income_stmts.data)
    
    print(f"Market Cap: ${market_cap/1e9:.1f}B")
    print(f"+ Est. Debt: ${typical_debt/1e9:.1f}B")
    print(f"- Est. Cash: ${typical_cash/1e9:.1f}B")
    print(f"= Enterprise Value: ${enterprise_value/1e9:.1f}B")
    print(f"\nLTM Operating Income: ${ltm_op_income/1e9:.1f}B")
    print(f"\nEV/EBITDA = {enterprise_value/ltm_op_income:.1f}x")

print("\n✅ This demonstrates how to calculate and track EV/EBITDA over time!")
