import requests
import time
from supabase import create_client
from datetime import datetime, timedelta

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 COMPLETE EV/EBITDA DEMONSTRATION")
print("=" * 80)

# Step 1: Load balance sheet data for AAPL
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

print("1️⃣ Loading balance sheet data...")
url = f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/AAPL?period=quarter&limit=12&apikey={FMP_API_KEY}"
response = requests.get(url, timeout=30)

if response.ok:
    data = response.json()
    for item in data:
        try:
            supabase.table('financial_statements').upsert({
                'company_id': aapl_id,
                'period_end': item.get('date'),
                'period_type': 'quarterly',
                'statement_type': 'balance',
                'data': item,
                'reported_currency': item.get('reportedCurrency', 'USD'),
            }, on_conflict='company_id,period_end,statement_type').execute()
        except:
            pass
    print(f"   ✅ Loaded {len(data)} quarters of balance sheet data")

time.sleep(1)

# Step 2: Now calculate rolling EV/EBITDA
print("\n2️⃣ Calculating Rolling EV/EBITDA for AAPL")
print("-" * 80)

# Get all data we need
income_statements = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .limit(12) \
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
    .order('date', desc=True) \
    .execute()

print(f"\n📊 Data loaded:")
print(f"   Income Statements: {len(income_statements.data)} quarters")
print(f"   Balance Sheets: {len(balance_sheets.data)} quarters")  
print(f"   Stock Prices: {len(market_data.data)} days")

# Create lookup dictionaries
income_by_date = {stmt['period_end']: stmt['data'] for stmt in income_statements.data}
balance_by_date = {bs['period_end']: bs['data'] for bs in balance_sheets.data}

# Apple's shares outstanding (approximate - in reality would get from filings)
shares_outstanding = 15.5e9  # 15.5 billion shares

# Calculate for each quarter end date
print("\n📈 QUARTERLY EV/EBITDA VALUES")
print("-" * 100)
print("Quarter End | Stock Price | Market Cap | Total Debt |    Cash    | Enterprise Value | LTM EBITDA | EV/EBITDA")
print("-" * 100)

results = []
quarters = sorted(set(income_by_date.keys()) & set(balance_by_date.keys()), reverse=True)

for quarter_date in quarters[:8]:  # Last 8 quarters where we have both
    # Get balance sheet data
    bs_data = balance_by_date[quarter_date]
    total_debt = bs_data.get('totalDebt', 0)
    cash = bs_data.get('cashAndCashEquivalents', 0)
    
    # Calculate LTM operating income
    ltm_op_income = 0
    quarters_used = 0
    for date, inc_data in sorted(income_by_date.items(), reverse=True):
        if date <= quarter_date:
            ltm_op_income += inc_data.get('operatingIncome', 0)
            quarters_used += 1
            if quarters_used == 4:
                break
    
    if quarters_used < 4 or ltm_op_income <= 0:
        continue
    
    # Get stock price near quarter end
    quarter_prices = [p for p in market_data.data if p['date'] <= quarter_date and p['date'] >= (datetime.strptime(quarter_date, '%Y-%m-%d') - timedelta(days=5)).strftime('%Y-%m-%d')]
    if not quarter_prices:
        continue
    
    stock_price = quarter_prices[0]['close']
    market_cap = stock_price * shares_outstanding
    
    # Calculate Enterprise Value
    enterprise_value = market_cap + total_debt - cash
    
    # Calculate EV/EBITDA
    ev_ebitda = enterprise_value / ltm_op_income
    
    results.append({
        'date': quarter_date,
        'price': stock_price,
        'market_cap': market_cap,
        'debt': total_debt,
        'cash': cash,
        'ev': enterprise_value,
        'ltm_ebitda': ltm_op_income,
        'ev_ebitda': ev_ebitda
    })
    
    print(f"{quarter_date} | ${stock_price:>10.2f} | ${market_cap/1e9:>9.1f}B | ${total_debt/1e9:>9.1f}B | ${cash/1e9:>9.1f}B | ${enterprise_value/1e9:>15.1f}B | ${ltm_op_income/1e9:>9.1f}B | {ev_ebitda:>9.1f}x")

# Show trend analysis
if len(results) >= 2:
    print("\n📊 TREND ANALYSIS")
    print("-" * 60)
    
    latest = results[0]
    oldest = results[-1]
    
    print(f"Latest Quarter ({latest['date']}):")
    print(f"  EV/EBITDA: {latest['ev_ebitda']:.1f}x")
    print(f"  Enterprise Value: ${latest['ev']/1e9:.1f}B")
    print(f"  LTM EBITDA: ${latest['ltm_ebitda']/1e9:.1f}B")
    
    print(f"\nOldest Quarter ({oldest['date']}):")
    print(f"  EV/EBITDA: {oldest['ev_ebitda']:.1f}x")
    print(f"  Enterprise Value: ${oldest['ev']/1e9:.1f}B")
    print(f"  LTM EBITDA: ${oldest['ltm_ebitda']/1e9:.1f}B")
    
    ev_change = ((latest['ev'] / oldest['ev']) - 1) * 100
    ebitda_change = ((latest['ltm_ebitda'] / oldest['ltm_ebitda']) - 1) * 100
    multiple_change = latest['ev_ebitda'] - oldest['ev_ebitda']
    
    print(f"\nChanges over period:")
    print(f"  Enterprise Value: {ev_change:+.1f}%")
    print(f"  LTM EBITDA: {ebitda_change:+.1f}%")
    print(f"  EV/EBITDA Multiple: {multiple_change:+.1f}x")

print("\n✅ This demonstrates how EV/EBITDA valuation changes over time!")
print("   - Higher multiples suggest expensive valuation")
print("   - Lower multiples suggest cheaper valuation")
print("   - Apple's EV/EBITDA shows the market's valuation of its earnings")

# Show how to query this in SQL
print("\n📋 SQL QUERY TO CALCULATE ROLLING EV/EBITDA:")
print("-" * 80)
print("""
WITH quarterly_metrics AS (
    SELECT 
        fs_inc.period_end,
        -- Get LTM Operating Income
        SUM(SUM((fs_inc.data->>'operatingIncome')::numeric)) 
            OVER (ORDER BY fs_inc.period_end DESC ROWS BETWEEN CURRENT ROW AND 3 FOLLOWING) as ltm_operating_income,
        -- Get balance sheet items
        (fs_bal.data->>'totalDebt')::numeric as total_debt,
        (fs_bal.data->>'cashAndCashEquivalents')::numeric as cash,
        -- Get stock price (approximate using most recent)
        (SELECT close FROM market_data md 
         WHERE md.company_id = fs_inc.company_id 
         AND md.date <= fs_inc.period_end 
         ORDER BY md.date DESC LIMIT 1) as stock_price
    FROM financial_statements fs_inc
    JOIN financial_statements fs_bal 
        ON fs_inc.company_id = fs_bal.company_id 
        AND fs_inc.period_end = fs_bal.period_end
        AND fs_bal.statement_type = 'balance'
    JOIN companies c ON fs_inc.company_id = c.id
    WHERE c.ticker = 'AAPL'
    AND fs_inc.statement_type = 'income'
    AND fs_inc.period_type = 'quarterly'
    GROUP BY fs_inc.period_end, fs_bal.data, fs_inc.company_id
)
SELECT 
    period_end,
    ROUND(stock_price, 2) as stock_price,
    ROUND((stock_price * 15.5e9 + total_debt - cash) / 1e9, 1) as enterprise_value_b,
    ROUND(ltm_operating_income / 1e9, 1) as ltm_ebitda_b,
    ROUND((stock_price * 15.5e9 + total_debt - cash) / ltm_operating_income, 1) as ev_ebitda_multiple
FROM quarterly_metrics
WHERE ltm_operating_income > 0
ORDER BY period_end DESC
LIMIT 8;
""")
