import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 COMPLETE ROLLING EV/EBITDA DEMONSTRATION")
print("=" * 100)

# Get Apple
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# First, check existing balance sheets
existing = supabase.table('financial_statements') \
    .select('period_end') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'balance') \
    .execute()

print(f"Existing balance sheets: {len(existing.data)}")

# Load fresh balance sheet data
print("\n1️⃣ Loading Apple balance sheet data...")
url = f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/AAPL?period=quarter&limit=8&apikey={FMP_API_KEY}"
response = requests.get(url, timeout=30)

if response.ok:
    data = response.json()
    loaded = 0
    
    for item in data:
        try:
            # Check data structure
            if loaded == 0:
                print(f"   Sample balance sheet fields: {list(item.keys())[:10]}")
                print(f"   Total Debt: ${item.get('totalDebt', 0)/1e9:.1f}B")
                print(f"   Cash: ${item.get('cashAndCashEquivalents', 0)/1e9:.1f}B")
            
            result = supabase.table('financial_statements').upsert({
                'company_id': aapl_id,
                'period_end': item.get('date'),
                'period_type': 'quarterly',
                'statement_type': 'balance',
                'data': item,
                'reported_currency': item.get('reportedCurrency', 'USD'),
            }, on_conflict='company_id,period_end,statement_type').execute()
            loaded += 1
        except Exception as e:
            print(f"   Error: {e}")
    
    print(f"   ✅ Loaded {loaded} quarters")
    
    # Now demonstrate rolling EV/EBITDA
    print("\n2️⃣ ROLLING EV/EBITDA CALCULATION")
    print("-" * 100)
    
    # Get all financial data
    financials = supabase.table('financial_statements') \
        .select('period_end, statement_type, data') \
        .eq('company_id', aapl_id) \
        .in_('statement_type', ['income', 'balance']) \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=True) \
        .execute()
    
    # Organize by date and type
    data_by_date = {}
    for f in financials.data:
        date = f['period_end']
        stmt_type = f['statement_type']
        if date not in data_by_date:
            data_by_date[date] = {}
        data_by_date[date][stmt_type] = f['data']
    
    # Get income statements for LTM calc
    income_dates = sorted([d for d, data in data_by_date.items() if 'income' in data], reverse=True)
    
    # Apple shares outstanding (approximate)
    shares = 15.5e9
    
    print("\nQuarter End  | Debt    | Cash    | Op Income | Stock Price | Market Cap | EV       | LTM EBITDA | EV/EBITDA")
    print("-" * 100)
    
    # Calculate for each quarter where we have complete data
    results = []
    for i, date in enumerate(income_dates[:5]):  # Last 5 quarters
        if 'balance' not in data_by_date[date]:
            continue
            
        # Get balance sheet data
        bs = data_by_date[date]['balance']
        total_debt = bs.get('totalDebt', 0)
        cash = bs.get('cashAndCashEquivalents', 0)
        
        # Get quarterly operating income
        q_op_income = data_by_date[date]['income'].get('operatingIncome', 0)
        
        # Calculate LTM operating income
        ltm_op_income = 0
        quarters_counted = 0
        for j in range(i, min(i+4, len(income_dates))):
            if income_dates[j] in data_by_date and 'income' in data_by_date[income_dates[j]]:
                ltm_op_income += data_by_date[income_dates[j]]['income'].get('operatingIncome', 0)
                quarters_counted += 1
        
        if quarters_counted < 4 or ltm_op_income <= 0:
            continue
        
        # Get stock price around that date
        prices = supabase.table('market_data') \
            .select('close') \
            .eq('company_id', aapl_id) \
            .lte('date', date) \
            .order('date', desc=True) \
            .limit(1) \
            .execute()
        
        if not prices.data:
            continue
            
        stock_price = prices.data[0]['close']
        market_cap = stock_price * shares
        enterprise_value = market_cap + total_debt - cash
        ev_ebitda = enterprise_value / ltm_op_income
        
        results.append({
            'date': date,
            'debt': total_debt,
            'cash': cash,
            'q_op_income': q_op_income,
            'stock_price': stock_price,
            'market_cap': market_cap,
            'ev': enterprise_value,
            'ltm_ebitda': ltm_op_income,
            'ev_ebitda': ev_ebitda
        })
        
        print(f"{date} | ${total_debt/1e9:>6.1f}B | ${cash/1e9:>6.1f}B | ${q_op_income/1e9:>8.1f}B | ${stock_price:>10.2f} | ${market_cap/1e9:>9.1f}B | ${enterprise_value/1e9:>7.1f}B | ${ltm_op_income/1e9:>9.1f}B | {ev_ebitda:>9.1f}x")
    
    if results:
        # Show insights
        print("\n📊 KEY INSIGHTS:")
        print("-" * 60)
        
        ev_ebitda_values = [r['ev_ebitda'] for r in results]
        latest = results[0]
        
        print(f"Latest EV/EBITDA: {latest['ev_ebitda']:.1f}x")
        print(f"Average EV/EBITDA: {sum(ev_ebitda_values)/len(ev_ebitda_values):.1f}x")
        print(f"Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
        
        print(f"\n💡 Valuation Analysis:")
        if latest['ev_ebitda'] < 15:
            print("   - Apple is trading at a LOW valuation multiple")
        elif latest['ev_ebitda'] < 25:
            print("   - Apple is trading at a MODERATE valuation multiple") 
        else:
            print("   - Apple is trading at a HIGH valuation multiple")
            
        print(f"\n📈 Components of Change:")
        if len(results) >= 2:
            old = results[-1]
            stock_change = ((latest['stock_price'] / old['stock_price']) - 1) * 100
            debt_change = latest['debt'] - old['debt']
            cash_change = latest['cash'] - old['cash']
            ebitda_change = ((latest['ltm_ebitda'] / old['ltm_ebitda']) - 1) * 100
            
            print(f"   Stock Price: {stock_change:+.1f}%")
            print(f"   Debt Change: ${debt_change/1e9:+.1f}B")
            print(f"   Cash Change: ${cash_change/1e9:+.1f}B")
            print(f"   LTM EBITDA: {ebitda_change:+.1f}%")

print("\n✅ This shows how EV/EBITDA changes over time based on:")
print("   1. Stock price movements (affects Market Cap)")
print("   2. Changes in debt levels")
print("   3. Changes in cash position")
print("   4. Growth/decline in operating income (EBITDA)")
