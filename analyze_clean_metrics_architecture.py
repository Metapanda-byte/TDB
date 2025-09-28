#!/usr/bin/env python3
"""
Analyze Clean Computed Metrics Architecture
Understand existing computed metrics and MV integration opportunities
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime

def identify_clean_computed_tables():
    print("🔍 IDENTIFYING CLEAN COMPUTED METRICS TABLES")
    print("="*60)
    
    supabase = get_supabase()
    
    # Based on CLAUDE.md, these are the analytics tables
    computed_tables = [
        'company_financials_analytics_daily',
        'company_financials_analytics_weekly', 
        'company_financials_analytics_monthly'
    ]
    
    print("📊 Current Analytics/Computed Tables:")
    
    for table_name in computed_tables:
        try:
            count_result = supabase.table(table_name).select('*', count='exact').execute()
            sample = supabase.table(table_name).select('*').limit(1).execute()
            
            print(f"\n✅ {table_name}:")
            print(f"   Records: {count_result.count:,}")
            
            if sample.data:
                columns = list(sample.data[0].keys())
                print(f"   Columns: {len(columns)} total")
                
                # Identify computed metrics
                computed_metrics = [col for col in columns if any(keyword in col.lower() 
                    for keyword in ['ratio', 'pe_', 'pb_', 'ps_', 'ev_', 'ltm_', 'yoy_', 'margin', 'roe', 'roa'])]
                
                market_metrics = [col for col in columns if any(keyword in col.lower()
                    for keyword in ['price', 'market_cap', 'volume', 'close'])]
                    
                financial_metrics = [col for col in columns if any(keyword in col.lower()
                    for keyword in ['revenue', 'income', 'ebitda', 'assets', 'debt', 'cash'])]
                
                print(f"   Computed ratios: {len(computed_metrics)} ({computed_metrics[:3]}...)")
                print(f"   Market metrics: {len(market_metrics)} ({market_metrics[:3]}...)")
                print(f"   Financial metrics: {len(financial_metrics)} ({financial_metrics[:3]}...)")
                
                # Get date range
                try:
                    earliest = supabase.table(table_name).select('date').order('date').limit(1).execute()
                    latest = supabase.table(table_name).select('date').order('date', desc=True).limit(1).execute()
                    if earliest.data and latest.data:
                        print(f"   Date range: {earliest.data[0]['date']} to {latest.data[0]['date']}")
                except:
                    pass
                    
        except Exception as e:
            if 'does not exist' in str(e):
                print(f"❌ {table_name}: Does not exist")
            else:
                print(f"⚠️  {table_name}: Error - {e}")
    
    return computed_tables

def analyze_current_architecture():
    print(f"\n🏗️  CURRENT DATA ARCHITECTURE ANALYSIS")
    print("="*50)
    
    supabase = get_supabase()
    
    print("📋 Based on CLAUDE.md documentation:")
    print("Raw Data → ETL Processing → Analytics Tables → Aggregation Tables")
    print("    ↓           ↓                ↓                  ↓")
    print("mv_financials   Point-in-Time   Daily/Quarter    Weekly/Monthly")
    print("market_data     Calculations     /Annual          Aggregates")
    print("segment_data    FX Conversion    No JOINs         Fast Queries")
    
    print(f"\n🎯 Key Insight from Documentation:")
    print("• Analytics Layer: 'Pre-calculated ratios (EV/EBITDA, P/E)'")
    print("• 'Point-in-time accuracy enforced'")
    print("• 'No JOINs required for queries'")
    print("• 'Auto-selected by smart router'")
    
    # Check if these analytics tables actually exist and have data
    analytics_status = {}
    
    for table in ['company_financials_analytics_daily', 'company_financials_analytics_weekly', 'company_financials_analytics_monthly']:
        try:
            count = supabase.table(table).select('*', count='exact').execute()
            sample = supabase.table(table).select('*').limit(1).execute()
            
            analytics_status[table] = {
                'exists': True,
                'records': count.count,
                'sample_available': bool(sample.data)
            }
            
            if sample.data:
                columns = sample.data[0].keys()
                key_ratios = [col for col in columns if any(ratio in col.lower() for ratio in ['pe_', 'pb_', 'ev_ebitda', 'roe'])]
                analytics_status[table]['key_ratios'] = key_ratios[:5]
                
        except Exception as e:
            analytics_status[table] = {
                'exists': False,
                'error': str(e)
            }
    
    print(f"\n📊 Analytics Tables Status:")
    for table, status in analytics_status.items():
        if status['exists']:
            print(f"   ✅ {table}: {status['records']:,} records")
            if 'key_ratios' in status:
                print(f"      Ratios available: {status['key_ratios']}")
        else:
            print(f"   ❌ {table}: {status['error']}")
    
    return analytics_status

def assess_mv_integration_opportunity():
    print(f"\n💡 MATERIALIZED VIEW INTEGRATION ANALYSIS")
    print("="*50)
    
    print("🎯 THE QUESTION: Should computed metrics feed into MVs?")
    print("")
    
    print("✅ REASONS WHY YES (Recommended):")
    print("1. 📊 PERFORMANCE: Even computed tables can benefit from MV optimization")
    print("   • Complex aggregations (monthly averages, sector comparisons)")
    print("   • Cross-table JOINs (companies + analytics for sector analysis)")
    print("   • Historical trend calculations (5-year CAGR, volatility)")
    print("")
    
    print("2. 🔄 QUERY PATTERNS: Common queries still require processing")
    print("   • 'Show me tech sector average P/E over 10 years'")
    print("   • 'Compare AAPL vs sector median across all ratios'") 
    print("   • 'Calculate rolling 252-day volatility for risk metrics'")
    print("")
    
    print("3. 🎯 ARCHITECTURAL CONSISTENCY: Complete the pipeline")
    print("   Raw Data → Clean Metrics → Materialized Views → Instant Queries")
    print("   ✅         ✅              ❓                   🚀")
    print("")
    
    print("⚠️  POTENTIAL CONCERNS (Why you might hesitate):")
    print("1. 📦 STORAGE: More storage required (but storage is cheap)")
    print("2. 🔄 COMPLEXITY: More refresh schedules to manage")
    print("3. 🤔 REDUNDANCY: 'Aren't computed tables already fast enough?'")
    print("")
    
    print("💭 THE REALITY CHECK:")
    print("Even 'clean computed metrics' tables can have performance issues for:")
    print("• Sector aggregations across companies")
    print("• Long timeframe queries (10+ years)")
    print("• Complex filtering + sorting")
    print("• Dashboard queries hitting multiple companies simultaneously")

def recommend_mv_strategy():
    print(f"\n🚀 RECOMMENDED MV STRATEGY FOR COMPUTED METRICS")
    print("="*55)
    
    supabase = get_supabase()
    
    # Check what computed data we actually have
    try:
        daily_sample = supabase.table('company_financials_analytics_daily').select('*').limit(1).execute()
        daily_exists = bool(daily_sample.data)
        if daily_exists:
            daily_columns = list(daily_sample.data[0].keys())
    except:
        daily_exists = False
        daily_columns = []
    
    print("🎯 TIER 1: Essential MVs (Implement First)")
    
    if daily_exists:
        print("✅ mv_sector_benchmarks")
        print("   Source: company_financials_analytics_daily + companies")
        print("   Purpose: Pre-aggregate sector averages, medians, percentiles")
        print("   Benefit: Instant sector comparison queries")
        print("   Example: 'AAPL P/E vs Technology sector average'")
        print("")
        
        print("✅ mv_historical_trends")
        print("   Source: company_financials_analytics_daily")
        print("   Purpose: Pre-calculate trend metrics (5Y CAGR, volatility)")
        print("   Benefit: Avoid expensive rolling calculations")
        print("   Example: '10-year revenue growth trend analysis'")
        
    else:
        print("⚠️  First Priority: Create the computed analytics tables!")
        print("   The analytics tables (daily/weekly/monthly) don't exist yet")
        print("   Need to run ETL pipeline to generate computed metrics")
        print("   THEN create MVs on top of those computed metrics")
    
    print(f"\n🎯 TIER 2: Performance MVs (Next Phase)")
    print("✅ mv_risk_analytics")
    print("   Source: company_financials_analytics_daily + market_data_daily")
    print("   Purpose: Pre-calculate volatility, beta, Sharpe ratios")
    print("   Benefit: Risk dashboards without expensive calculations")
    print("")
    
    print("✅ mv_peer_rankings")
    print("   Source: company_financials_analytics_daily + companies")
    print("   Purpose: Pre-calculate percentile rankings by sector")
    print("   Benefit: 'Where does AAPL rank in tech sector' queries")
    
    print(f"\n🎯 TIER 3: Advanced Analytics (Future)")
    print("✅ mv_correlation_matrix")
    print("   Source: Multiple analytics tables")
    print("   Purpose: Pre-calculate cross-company correlations")
    print("   Benefit: Portfolio optimization queries")

def provide_implementation_roadmap():
    print(f"\n🗺️  IMPLEMENTATION ROADMAP")
    print("="*35)
    
    print("📅 PHASE 1: Assess Current State")
    print("1. ✅ Verify computed analytics tables exist and are populated")
    print("2. ✅ Measure current query performance on computed tables") 
    print("3. ✅ Identify most common/expensive query patterns")
    print("")
    
    print("📅 PHASE 2: Create Foundation MVs")
    print("1. 🚀 mv_sector_benchmarks (most impactful)")
    print("2. 🚀 mv_historical_trends (second most impactful)")
    print("3. 📊 Measure performance improvements")
    print("")
    
    print("📅 PHASE 3: Expand Based on Usage")
    print("1. ⚡ Add more MVs based on actual query patterns")
    print("2. 🔄 Optimize refresh schedules")
    print("3. 📈 Monitor storage vs performance tradeoffs")
    print("")
    
    print("🔧 IMPLEMENTATION DETAILS:")
    print("• Build MVs on TOP of computed tables (not replacing them)")
    print("• Use computed tables as the 'clean source' for MVs")
    print("• Schedule MV refreshes AFTER computed table updates")
    print("• Start with monthly/weekly MVs (smaller, easier to test)")

def main():
    """Analyze clean computed metrics and MV integration strategy"""
    
    print("🏗️  CLEAN COMPUTED METRICS → MATERIALIZED VIEWS ANALYSIS")
    print("="*70)
    print("Understanding the integration opportunity for your architecture")
    
    computed_tables = identify_clean_computed_tables()
    analytics_status = analyze_current_architecture()
    assess_mv_integration_opportunity()
    recommend_mv_strategy()
    provide_implementation_roadmap()
    
    print(f"\n✨ KEY ARCHITECTURAL INSIGHT:")
    print("Raw Data → Clean Computed Metrics → Materialized Views")
    print("✅         ✅                     🎯 ← You are here")
    print("")
    print("Clean computed metrics are PERFECT sources for materialized views!")
    print("They provide the 'clean foundation' that MVs can aggregate/optimize further.")
    
    print(f"\n🎯 RECOMMENDATION:")
    print("YES - Feed computed metrics into materialized views!")
    print("This completes your performance optimization architecture.")

if __name__ == "__main__":
    main()