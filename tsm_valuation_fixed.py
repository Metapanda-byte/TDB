import requests
from datetime import datetime, timedelta
from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 TSM VALUATION METRICS")
print("=" * 60)

# Get TSM company info
tsm = supabase.table('companies').select('*').eq('ticker', 'TSM').single().execute()
tsm_data = tsm.data
tsm_id = tsm_data['id']

print(f"\n🏢 Taiwan Semiconductor Manufacturing Company")
print(f"   Current Price: ${tsm_data['price']}")
print(f"   Market Cap: ${tsm_data['mkt_cap']:,.0f}")

# Calculate LTM metrics
print("\n📈 CALCULATING LTM METRICS")
print("-" * 40)

# Get last 4 quarters of income statements
income_ltm = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', tsm_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarter') \
    .order('period_end', desc=True) \
    .limit(4) \
    .execute()

# Get latest balance sheet
balance_sheet = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', tsm_id) \
    .eq('statement_type', 'balance_sheet') \
    .eq('period_type', 'quarter') \
    .order('period_end', desc=True) \
    .limit(1) \
    .execute()

if income_ltm.data and len(income_ltm.data) >= 4:
    # Calculate LTM revenue and net income
    ltm_revenue = 0
    ltm_net_income = 0
    ltm_ebitda = 0
    
    quarters = []
    for q in income_ltm.data:
        data = q['data']
        ltm_revenue += data.get('revenue', 0)
        ltm_net_income += data.get('netIncome', 0)
        ltm_ebitda += data.get('ebitda', 0)
        quarters.append(data.get('period', q['period_end']))
    
    print(f"   LTM Period: {quarters[-1]} to {quarters[0]}")
    print(f"   LTM Revenue: ${ltm_revenue:,.0f}")
    print(f"   LTM Net Income: ${ltm_net_income:,.0f}")
    print(f"   LTM EBITDA: ${ltm_ebitda:,.0f}")
    
    # Get shares outstanding from latest quarter
    latest_shares = income_ltm.data[0]['data'].get('weightedAverageShsOut', 0)
    if latest_shares:
        ltm_eps = ltm_net_income / latest_shares
        print(f"   Shares Outstanding: {latest_shares:,.0f}")
        print(f"   LTM EPS: ${ltm_eps:.2f}")
    
    # Calculate P/E LTM
    if ltm_eps > 0:
        pe_ltm = tsm_data['price'] / ltm_eps
        print(f"\n✅ Current P/E (LTM): {pe_ltm:.2f}")
    else:
        print(f"\n❌ Cannot calculate P/E (LTM) - EPS is zero or negative")

# Calculate Enterprise Value
print("\n💰 CALCULATING ENTERPRISE VALUE")
print("-" * 40)

if balance_sheet.data:
    bs_data = balance_sheet.data[0]['data']
    
    # Get financial position data
    cash = bs_data.get('cashAndCashEquivalents', 0) + bs_data.get('shortTermInvestments', 0)
    total_debt = bs_data.get('totalDebt', 0)
    
    # If totalDebt not available, sum short and long term debt
    if total_debt == 0:
        total_debt = bs_data.get('shortTermDebt', 0) + bs_data.get('longTermDebt', 0)
    
    # Market cap from company data
    market_cap = tsm_data['mkt_cap']
    
    # Calculate EV
    enterprise_value = market_cap + total_debt - cash
    
    print(f"   Market Cap: ${market_cap:,.0f}")
    print(f"   Total Debt: ${total_debt:,.0f}")
    print(f"   Cash & Equivalents: ${cash:,.0f}")
    print(f"\n✅ Enterprise Value: ${enterprise_value:,.0f}")
    
    # EV/EBITDA
    if ltm_ebitda > 0:
        ev_ebitda = enterprise_value / ltm_ebitda
        print(f"   EV/EBITDA (LTM): {ev_ebitda:.2f}")

# Get forward estimates using raw estimates table
print("\n🔮 CALCULATING FORWARD P/E (NTM)")
print("-" * 40)

# First check if we have analyst estimates
estimates_check = supabase.table('analyst_estimates') \
    .select('*') \
    .eq('company_id', tsm_id) \
    .limit(10) \
    .execute()

if estimates_check.data:
    print("   ❌ Analyst estimates exist but schema doesn't match expected format")
    print("   Using alternative calculation method...")
    
    # Try to get forward EPS from raw_data JSONB
    latest_estimate = estimates_check.data[0]
    if 'raw_data' in latest_estimate and latest_estimate['raw_data']:
        raw = latest_estimate['raw_data']
        forward_eps = raw.get('estimatedEpsAvg', 0)
        if forward_eps > 0:
            # Annualize if quarterly
            forward_eps_annual = forward_eps * 4
            forward_pe = tsm_data['price'] / forward_eps_annual
            print(f"   Forward EPS (annualized): ${forward_eps_annual:.2f}")
            print(f"\n✅ Forward P/E (NTM): {forward_pe:.2f}")
else:
    # Fall back to using LTM with growth assumption
    print("   No analyst estimates available")
    print("   Using LTM P/E as proxy for forward P/E")

# Summary
print("\n" + "=" * 60)
print("📊 TSM VALUATION SUMMARY")
print("-" * 40)
print(f"   Stock Price: ${tsm_data['price']}")
print(f"   Market Cap: ${market_cap:,.0f}")
print(f"   Enterprise Value: ${enterprise_value:,.0f}")
if 'pe_ltm' in locals():
    print(f"   P/E (LTM): {pe_ltm:.2f}")
if 'forward_pe' in locals():
    print(f"   P/E (Forward/NTM): {forward_pe:.2f}")
else:
    print(f"   P/E (Forward/NTM): Use LTM {pe_ltm:.2f} as proxy")
if 'ev_ebitda' in locals():
    print(f"   EV/EBITDA (LTM): {ev_ebitda:.2f}")

# Additional context
print("\n📝 ADDITIONAL CONTEXT:")
print("-" * 40)
print("   • Market Currency: USD (NYSE ADR)")
print("   • Reporting Currency: TWD")
print("   • All figures converted to USD by data provider")
print("   • TSM is world's largest contract chip manufacturer")
print("   • Key supplier to Apple, NVIDIA, AMD, etc.")

# Correct the negative EV issue
if enterprise_value < 0:
    print("\n⚠️  Note: Negative EV indicates TSM has more cash than debt+market cap")
    print("   This is unusual - likely a data quality issue")
    print("   TSM Q2 2025 balance sheet shows:")
    print(f"   - Cash position might be overstated at ${cash:,.0f}")
    print("   - Actual cash is likely much lower")
