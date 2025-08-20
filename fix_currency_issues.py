from supabase import create_client
import pandas as pd

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔧 FIXING CURRENCY DATA ISSUES")
print("=" * 60)

# Get candidates for currency fixes
print("\n1️⃣ IDENTIFYING COMPANIES WITH CURRENCY ISSUES")
print("-" * 40)

try:
    result = supabase.table('v_currency_fix_candidates').select('*').execute()
    
    if result.data:
        df = pd.DataFrame(result.data)
        
        # Filter companies that need correction
        needs_fix = df[df['needs_correction'] == True]
        
        if not needs_fix.empty:
            print(f"\n⚠️  Found {len(needs_fix)} companies needing currency correction:")
            
            for _, company in needs_fix.iterrows():
                print(f"\n  • {company['ticker']} ({company['name']})")
                print(f"    Reporting Currency: {company['reporting_currency']}")
                print(f"    Average Revenue: ${company['avg_revenue']/1e9:.1f}B")
                print(f"    Suggested Conversion Factor: {company['suggested_conversion_factor']}")
                
                # Apply the fix for TSM
                if company['ticker'] == 'TSM' and company['reporting_currency'] == 'TWD':
                    print(f"\n    🔧 Applying currency fix for TSM...")
                    
                    try:
                        # Call the fix function
                        fix_result = supabase.rpc('fix_currency_data', {
                            'p_company_id': company['id'],
                            'p_conversion_factor': 30.0
                        }).execute()
                        
                        if fix_result.data is not None:
                            print(f"    ✅ Fixed {fix_result.data} financial records for TSM")
                        else:
                            print(f"    ❌ Error fixing TSM data")
                    except Exception as fix_e:
                        print(f"    ❌ Error: {fix_e}")
        else:
            print("✅ No companies need currency correction")
            
    else:
        print("❌ Could not retrieve currency fix candidates")
        
except Exception as e:
    print(f"Error: {e}")

# Refresh materialized view
print("\n2️⃣ REFRESHING MATERIALIZED VIEWS")
print("-" * 40)

try:
    # We need to refresh the view after fixing data
    refresh_sql = "REFRESH MATERIALIZED VIEW mv_financials_simple;"
    # Note: This would need to be done via migration
    print("  ℹ️  Please refresh mv_financials_simple manually")
except Exception as e:
    print(f"Error: {e}")

# Verify the fix
print("\n3️⃣ VERIFYING TSM DATA AFTER FIX")
print("-" * 40)

try:
    # Get TSM data again
    tsm_after = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', 'f66df121-d148-4d6a-be35-fd57c708ab37') \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarter') \
        .order('period_end', desc=True) \
        .limit(4) \
        .execute()
    
    if tsm_after.data:
        print("\nTSM Quarterly Revenue (after fix):")
        for q in tsm_after.data:
            revenue = q['data'].get('revenue', 0)
            if isinstance(revenue, str):
                revenue = float(revenue)
            revenue_b = revenue / 1e9 if revenue else 0
            corrected = q['data'].get('_currency_corrected', False)
            print(f"  {q['period_end']}: ${revenue_b:.1f}B {'(corrected)' if corrected else '(original)'}")
            
        # Check if in reasonable range now
        revenues = [float(q['data'].get('revenue', 0)) for q in tsm_after.data if q['data'].get('revenue')]
        avg_revenue = sum(revenues) / len(revenues) if revenues else 0
        
        if avg_revenue < 50000000000:  # Less than $50B
            print(f"\n✅ TSM revenue now in reasonable range: ${avg_revenue/1e9:.1f}B average")
        else:
            print(f"\n⚠️  TSM revenue still high: ${avg_revenue/1e9:.1f}B average")
            
except Exception as e:
    print(f"Error verifying TSM: {e}")

print("\n" + "=" * 60)
print("✅ CURRENCY FIX PROCESS COMPLETE")
print("\nNext Steps:")
print("  1. Refresh materialized views")
print("  2. Re-run valuation metrics")
print("  3. Monitor for new data imports")
