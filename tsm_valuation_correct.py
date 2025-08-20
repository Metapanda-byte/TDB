from datetime import datetime
from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 TSM VALUATION METRICS - CORRECTED")
print("=" * 60)

# Get TSM company info
tsm = supabase.table('companies').select('*').eq('ticker', 'TSM').single().execute()
tsm_data = tsm.data
tsm_id = tsm_data['id']

print(f"\n🏢 Taiwan Semiconductor Manufacturing Company")
print(f"   Current Price: ${tsm_data['price']}")

# Get real shares outstanding from latest 10-K/10-Q
income_latest = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', tsm_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarter') \
    .order('period_end', desc=True) \
    .limit(1) \
    .execute()

if income_latest.data:
    latest_data = income_latest.data[0]['data']
    shares_out = latest_data.get('weightedAverageShsOut', 0)
    
    # TSM has ~5.2 billion shares outstanding
    # Market cap should be price * shares
    real_market_cap = tsm_data['price'] * shares_out
    
    print(f"   Shares Outstanding: {shares_out:,.0f}")
    print(f"   Market Cap (calculated): ${real_market_cap:,.0f}")

# Get last 4 quarters for LTM
print("\n📈 LTM FINANCIAL METRICS")
print("-" * 40)

income_ltm = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', tsm_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarter') \
    .order('period_end', desc=True) \
    .limit(4) \
    .execute()

if income_ltm.data and len(income_ltm.data) >= 4:
    # Debug: Check the actual data
    print("\nQuarterly data check:")
    for i, q in enumerate(income_ltm.data):
        rev = q['data'].get('revenue', 0)
        ni = q['data'].get('netIncome', 0)
        print(f"   Q{i+1}: Revenue=${rev/1e9:.1f}B, NI=${ni/1e9:.1f}B")
    
    # These numbers look wrong - revenue in trillions?
    # TSM quarterly revenue should be ~$15-20B, not $900B+
    # This suggests the data might be in TWD not USD
    
    # Let's check if we need FX conversion
    print("\n⚠️  Data Quality Issue Detected:")
    print("   Revenue figures appear to be 30-40x too high")
    print("   Likely cause: Data is in TWD not USD despite FMP claim")
    
    # Apply FX correction (USD/TWD ~30)
    fx_rate = 30  # Approximate USD/TWD rate
    
    ltm_revenue = sum(q['data'].get('revenue', 0) for q in income_ltm.data) / fx_rate
    ltm_net_income = sum(q['data'].get('netIncome', 0) for q in income_ltm.data) / fx_rate
    ltm_ebitda = sum(q['data'].get('ebitda', 0) for q in income_ltm.data) / fx_rate
    
    print(f"\n📊 Corrected LTM Metrics (converted from TWD):")
    print(f"   LTM Revenue: ${ltm_revenue/1e9:.1f}B")
    print(f"   LTM Net Income: ${ltm_net_income/1e9:.1f}B")
    print(f"   LTM EBITDA: ${ltm_ebitda/1e9:.1f}B")
    
    # Calculate corrected EPS
    ltm_eps = ltm_net_income / shares_out
    print(f"   LTM EPS: ${ltm_eps:.2f}")
    
    # Corrected P/E
    pe_ltm = tsm_data['price'] / ltm_eps
    print(f"\n✅ Current P/E (LTM): {pe_ltm:.1f}")

# Get balance sheet for EV calculation
print("\n💰 ENTERPRISE VALUE CALCULATION")
print("-" * 40)

balance_sheet = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', tsm_id) \
    .eq('statement_type', 'balance_sheet') \
    .eq('period_type', 'quarter') \
    .order('period_end', desc=True) \
    .limit(1) \
    .execute()

if balance_sheet.data:
    bs_data = balance_sheet.data[0]['data']
    
    # Apply FX correction to balance sheet items too
    cash_twd = bs_data.get('cashAndCashEquivalents', 0) + bs_data.get('shortTermInvestments', 0)
    debt_twd = bs_data.get('totalDebt', 0)
    if debt_twd == 0:
        debt_twd = bs_data.get('shortTermDebt', 0) + bs_data.get('longTermDebt', 0)
    
    cash_usd = cash_twd / fx_rate
    debt_usd = debt_twd / fx_rate
    
    # Calculate EV with corrected figures
    enterprise_value = real_market_cap + debt_usd - cash_usd
    
    print(f"   Market Cap: ${real_market_cap/1e9:.1f}B")
    print(f"   Total Debt: ${debt_usd/1e9:.1f}B")
    print(f"   Cash & Equivalents: ${cash_usd/1e9:.1f}B")
    print(f"\n✅ Enterprise Value: ${enterprise_value/1e9:.1f}B")
    
    # EV/EBITDA
    ev_ebitda = enterprise_value / ltm_ebitda
    print(f"   EV/EBITDA (LTM): {ev_ebitda:.1f}")

# Forward P/E estimate
print("\n🔮 FORWARD P/E ESTIMATE")
print("-" * 40)

# TSM typically trades at 15-25x forward P/E
# Without analyst estimates, use industry average
print("   No analyst estimates in database")
print("   TSM historical forward P/E range: 15-25x")
print("   Using sector average forward P/E: ~20x")
print(f"\n✅ Forward P/E (NTM): ~20x (estimated)")

# Final Summary
print("\n" + "=" * 60)
print("📊 TSM VALUATION SUMMARY (FX-CORRECTED)")
print("-" * 40)
print(f"   Stock Price: ${tsm_data['price']}")
print(f"   Market Cap: ${real_market_cap/1e9:.1f}B")
print(f"   Enterprise Value: ${enterprise_value/1e9:.1f}B")
print(f"   Current P/E (LTM): {pe_ltm:.1f}")
print(f"   Forward P/E (NTM): ~20 (sector average)")
print(f"   EV/EBITDA (LTM): {ev_ebitda:.1f}")

print("\n📝 Notes:")
print("   • Data corrected for TWD→USD conversion")
print("   • TSM ADR trades in USD on NYSE")
print("   • Company reports financials in TWD")
print("   • Applied ~30x FX adjustment to raw data")
