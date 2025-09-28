#!/usr/bin/env python3
"""
Check Materialized View Refresh Status After Financial Data Loading
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime

def check_mv_refresh_status():
    print("🔄 MATERIALIZED VIEW REFRESH STATUS CHECK")
    print("="*60)
    
    supabase = get_supabase()
    
    # Check source table vs materialized views sync
    print("1. Source Table vs Materialized Views Sync:")
    
    # Check financial_statements (source)
    try:
        source_count = supabase.table('financial_statements').select('*', count='exact').execute()
        source_earliest = supabase.table('financial_statements').select('period_end').order('period_end').limit(1).execute()
        source_latest = supabase.table('financial_statements').select('period_end').order('period_end', desc=True).limit(1).execute()
        
        print(f"   📋 financial_statements (SOURCE):")
        print(f"      Records: {source_count.count:,}")
        if source_earliest.data and source_latest.data:
            print(f"      Range: {source_earliest.data[0]['period_end']} to {source_latest.data[0]['period_end']}")
        
    except Exception as e:
        print(f"   Error with source table: {e}")
    
    # Check mv_financials_simple
    try:
        mv_count = supabase.table('mv_financials_simple').select('*', count='exact').execute()
        mv_earliest = supabase.table('mv_financials_simple').select('period_end').order('period_end').limit(1).execute()
        mv_latest = supabase.table('mv_financials_simple').select('period_end').order('period_end', desc=True).limit(1).execute()
        
        print(f"\n   🔍 mv_financials_simple (MATERIALIZED VIEW):")
        print(f"      Records: {mv_count.count:,}")
        if mv_earliest.data and mv_latest.data:
            print(f"      Range: {mv_earliest.data[0]['period_end']} to {mv_latest.data[0]['period_end']}")
        
        # Check if they match
        if source_count.count == mv_count.count:
            print(f"      ✅ SYNC STATUS: In sync ({source_count.count:,} records)")
        else:
            print(f"      ⚠️  SYNC STATUS: OUT OF SYNC (source: {source_count.count:,}, MV: {mv_count.count:,})")
            print(f"      🔄 NEEDS REFRESH: REFRESH MATERIALIZED VIEW mv_financials_simple;")
        
    except Exception as e:
        print(f"   Error with mv_financials_simple: {e}")
    
    print(f"\n2. Other Materialized Views Status:")
    
    # Check mv_daily_ltm_summary
    try:
        ltm_count = supabase.table('mv_daily_ltm_summary').select('*', count='exact').execute()
        ltm_earliest = supabase.table('mv_daily_ltm_summary').select('metric_date').order('metric_date').limit(1).execute()
        ltm_latest = supabase.table('mv_daily_ltm_summary').select('metric_date').order('metric_date', desc=True).limit(1).execute()
        
        print(f"   📊 mv_daily_ltm_summary:")
        print(f"      Records: {ltm_count.count:,}")
        if ltm_earliest.data and ltm_latest.data:
            print(f"      Range: {ltm_earliest.data[0]['metric_date']} to {ltm_latest.data[0]['metric_date']}")
            
            # Check if recent (should be current)
            latest_date = ltm_latest.data[0]['metric_date']
            latest_dt = datetime.fromisoformat(latest_date)
            days_old = (datetime.now().date() - latest_dt.date()).days
            
            if days_old <= 7:
                print(f"      ✅ FRESHNESS: Current ({days_old} days old)")
            else:
                print(f"      ⚠️  FRESHNESS: Stale ({days_old} days old)")
        
    except Exception as e:
        print(f"   Error with mv_daily_ltm_summary: {e}")
    
    # Check mv_company_cagr_metrics
    try:
        cagr_count = supabase.table('mv_company_cagr_metrics').select('*', count='exact').execute()
        cagr_sample = supabase.table('mv_company_cagr_metrics').select('ticker, years_of_data, earliest_date, latest_date').limit(3).execute()
        
        print(f"\n   📈 mv_company_cagr_metrics:")
        print(f"      Records: {cagr_count.count:,}")
        if cagr_sample.data:
            print(f"      Sample data:")
            for company in cagr_sample.data:
                print(f"        {company['ticker']}: {company['years_of_data']:.1f} years ({company['earliest_date']} to {company['latest_date']})")
        
    except Exception as e:
        print(f"   Error with mv_company_cagr_metrics: {e}")
    
    print(f"\n3. Historical Data Impact Assessment:")
    
    # Test if historical data (pre-2015) is in financial_statements
    try:
        historical_count = supabase.table('financial_statements').select('*', count='exact').lt('period_end', '2015-01-01').execute()
        recent_count = supabase.table('financial_statements').select('*', count='exact').gte('period_end', '2015-01-01').execute()
        
        print(f"   📅 Financial statements breakdown:")
        print(f"      Pre-2015 (historical): {historical_count.count:,} records")
        print(f"      2015+ (recent): {recent_count.count:,} records")
        print(f"      Total: {historical_count.count + recent_count.count:,} records")
        
        if historical_count.count > 0:
            print(f"      ✅ Historical data is present!")
            print(f"      🔄 Materialized views should be refreshed to include this data")
        else:
            print(f"      ⚠️  No historical data found (all data is 2015+)")
        
    except Exception as e:
        print(f"   Error checking historical data: {e}")
    
    print(f"\n🎯 RECOMMENDATIONS:")
    print(f"1. If historical financial data was recently loaded, refresh materialized views:")
    print(f"   REFRESH MATERIALIZED VIEW mv_financials_simple;")
    print(f"   REFRESH MATERIALIZED VIEW mv_daily_ltm_summary;") 
    print(f"   REFRESH MATERIALIZED VIEW mv_company_cagr_metrics;")
    print(f"")
    print(f"2. Check ETL pipelines may need to run to populate analytics tables")
    print(f"3. Materialized views provide performance benefits but need manual refresh")

if __name__ == "__main__":
    check_mv_refresh_status()