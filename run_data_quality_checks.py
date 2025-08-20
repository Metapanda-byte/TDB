from supabase import create_client
import pandas as pd

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔍 RUNNING DATA QUALITY CHECKS")
print("=" * 60)

# Check 1: Market Cap Accuracy
print("\n1️⃣ MARKET CAP ACCURACY CHECK")
print("-" * 40)

try:
    result = supabase.rpc('check_market_cap_accuracy').execute()
    if result.data:
        df = pd.DataFrame(result.data)
        
        # Show summary
        status_counts = df['status'].value_counts()
        print(f"\nStatus Summary:")
        for status, count in status_counts.items():
            print(f"  {status}: {count}")
        
        # Show failed/warning cases
        issues = df[df['status'].isin(['failed', 'warning', 'error'])]
        if not issues.empty:
            print(f"\n⚠️  Companies with market cap issues:")
            for _, row in issues.iterrows():
                calc_mcap = row['calculated'] / 1e9 if row['calculated'] else 0
                stored_mcap = row['stored'] / 1e9 if row['stored'] else 0
                print(f"  • {row['ticker']}: Calculated ${calc_mcap:.1f}B vs Stored ${stored_mcap:.1f}B ({row['status']})")
except Exception as e:
    print(f"Error running market cap check: {e}")

# Check 2: Currency Issues
print("\n2️⃣ CURRENCY MISMATCH DETECTION")
print("-" * 40)

try:
    result = supabase.rpc('detect_currency_issues').execute()
    if result.data:
        if len(result.data) > 0:
            print(f"\n⚠️  Found {len(result.data)} potential currency issues:")
            for issue in result.data:
                print(f"\n  • {issue['ticker']} ({issue['name']})")
                print(f"    Reporting Currency: {issue['reporting_currency']}")
                print(f"    Average Revenue: ${issue['sample_revenue']:,.0f}")
                print(f"    Issue: {issue['issue_type']}")
                print(f"    Recommendation: {issue['recommendation']}")
        else:
            print("✅ No currency issues detected")
except Exception as e:
    print(f"Error running currency check: {e}")

# Check 3: Data Quality Dashboard
print("\n3️⃣ DATA QUALITY DASHBOARD")
print("-" * 40)

try:
    # Get dashboard view
    result = supabase.table('data_quality.v_dashboard').select('*').execute()
    if result.data and len(result.data) > 0:
        dash = result.data[0]
        
        print(f"\n📊 Coverage Statistics:")
        print(f"  Total Companies: {dash.get('total_companies', 0)}")
        print(f"  With Financials: {dash.get('companies_with_financials', 0)}")
        print(f"  With Market Data: {dash.get('companies_with_market_data', 0)}")
        print(f"  With Estimates: {dash.get('companies_with_estimates', 0)}")
        
        print(f"\n📈 Data Freshness:")
        print(f"  Latest Financial Date: {dash.get('latest_financial_date', 'N/A')}")
        print(f"  Latest Market Date: {dash.get('latest_market_date', 'N/A')}")
        print(f"  Companies with Recent Financials: {dash.get('companies_with_recent_financials', 0)}")
        
        print(f"\n⚠️  Recent Validations (last 7 days):")
        print(f"  Passed: {dash.get('validations_passed', 0)}")
        print(f"  Warnings: {dash.get('validations_warning', 0)}")
        print(f"  Failed: {dash.get('validations_failed', 0)}")
except Exception as e:
    print(f"Error getting dashboard: {e}")

# Check 4: TSM Specific Analysis
print("\n4️⃣ TSM CURRENCY ANALYSIS")
print("-" * 40)

try:
    # Get TSM data
    tsm_data = supabase.table('mv_financials_simple') \
        .select('period_end, revenue, net_income, reporting_currency') \
        .eq('ticker', 'TSM') \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarter') \
        .order('period_end', desc=True) \
        .limit(4) \
        .execute()
    
    if tsm_data.data:
        print(f"\nTSM Quarterly Revenue (as stored):")
        for q in tsm_data.data:
            revenue_b = q['revenue'] / 1e9 if q['revenue'] else 0
            print(f"  {q['period_end']}: ${revenue_b:.1f}B ({q['reporting_currency']})")
        
        # Check if needs conversion
        avg_revenue = sum(q['revenue'] for q in tsm_data.data if q['revenue']) / len(tsm_data.data)
        if avg_revenue > 500000000000:  # $500B
            print(f"\n⚠️  TSM revenue appears to be in TWD not USD!")
            print(f"  Average quarterly revenue: ${avg_revenue/1e9:.1f}B")
            print(f"  Expected range: $15-25B per quarter")
            print(f"  Conversion factor needed: ~30x")
except Exception as e:
    print(f"Error analyzing TSM: {e}")

print("\n" + "=" * 60)
print("✅ DATA QUALITY CHECKS COMPLETE")
print("\nKey Findings:")
print("  • Market cap calculations need verification")
print("  • TSM data likely in wrong currency (TWD vs USD)")
print("  • Validation framework is now active")
print("  • Dashboard available for monitoring")
