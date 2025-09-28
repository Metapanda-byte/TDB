#!/usr/bin/env python3
"""
Explain Materialized Views: Concepts, Design Patterns, and Examples
Help understand the flexibility and design choices for MVs
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase

def explain_mv_concepts():
    print("📚 MATERIALIZED VIEWS: CONCEPTS AND FLEXIBILITY")
    print("="*70)
    
    print("🎯 WHAT IS A MATERIALIZED VIEW?")
    print("-" * 35)
    print("A materialized view is a PRE-CALCULATED query result stored as a table.")
    print("Instead of running complex calculations every time, you:")
    print("1. Define the calculation once (CREATE MATERIALIZED VIEW)")
    print("2. PostgreSQL stores the results as if it were a table")
    print("3. Query the results instantly (no recalculation needed)")
    print("4. Refresh periodically to update the stored results")
    
    print(f"\n🔧 FLEXIBILITY: You Have Many Options!")
    print("-" * 40)
    
    print("❓ CHOICE 1: Specific Metrics vs All Metrics")
    print("   Option A: Store SPECIFIC metrics")
    print("   ✅ mv_pe_ratios - Just P/E ratios")
    print("   ✅ mv_volatility_metrics - Just volatility calculations")
    print("   ")
    print("   Option B: Store COMPREHENSIVE metrics")
    print("   ✅ mv_daily_all_ratios - P/E, EV/EBITDA, P/B, P/S, etc.")
    print("   ✅ mv_complete_analytics - All financial + market metrics")
    
    print(f"\n❓ CHOICE 2: Time Granularity")
    print("   Option A: DAILY granularity")
    print("   ✅ Every trading day for every company")
    print("   ✅ Most flexible, largest storage")
    print("   ")
    print("   Option B: WEEKLY/MONTHLY granularity")  
    print("   ✅ End-of-week or end-of-month snapshots")
    print("   ✅ Smaller storage, less flexibility")
    print("   ")
    print("   Option C: MIXED granularity")
    print("   ✅ Daily for recent data, weekly for historical")
    
    print(f"\n❓ CHOICE 3: Time Range Scope")
    print("   Option A: COMPLETE history (2000-2025)")
    print("   ✅ All 25+ years of data")
    print("   ✅ Maximum utility, maximum storage")
    print("   ")
    print("   Option B: ROLLING window (last 5 years)")
    print("   ✅ Only recent data, auto-purge old data")
    print("   ✅ Smaller, but limited analysis capability")
    print("   ")
    print("   Option C: TIERED approach")
    print("   ✅ Daily for last 2 years, weekly for 2-10 years, monthly for 10+ years")

def show_mv_design_examples():
    print(f"\n💡 MATERIALIZED VIEW DESIGN EXAMPLES")
    print("="*50)
    
    examples = [
        {
            'name': 'mv_daily_pe_ratios',
            'approach': 'Specific Metric + Daily Granularity',
            'description': 'ONLY P/E ratios, calculated daily',
            'sql_preview': '''
CREATE MATERIALIZED VIEW mv_daily_pe_ratios AS
SELECT 
  m.ticker,
  m.date,
  m.close_usd,
  f.net_income,
  f.shares_outstanding,
  (m.close_usd * f.shares_outstanding) / f.net_income as pe_ratio,
  f.period_end as financial_data_as_of
FROM market_data_daily m
CROSS JOIN LATERAL (
  SELECT net_income, shares_outstanding, period_end
  FROM mv_financials_simple f2 
  WHERE f2.ticker = m.ticker 
    AND f2.period_end <= m.date
    AND f2.statement_type = 'income'
  ORDER BY f2.period_end DESC 
  LIMIT 1
) f;''',
            'pros': ['Fast P/E queries', 'Small storage footprint', 'Simple to understand'],
            'cons': ['Only covers P/E ratios', 'Need separate MVs for other ratios'],
            'records': '~180,000 (27 companies × ~25 years × ~250 trading days/year)'
        },
        
        {
            'name': 'mv_comprehensive_daily_ratios',
            'approach': 'All Metrics + Daily Granularity',
            'description': 'ALL valuation ratios, calculated daily',
            'sql_preview': '''
CREATE MATERIALIZED VIEW mv_comprehensive_daily_ratios AS
SELECT 
  m.ticker,
  m.date,
  m.close_usd,
  m.volume,
  -- Market metrics
  (m.close_usd * f.shares_outstanding) as market_cap,
  
  -- Valuation ratios
  (m.close_usd * f.shares_outstanding) / f.net_income as pe_ratio,
  (m.close_usd * f.shares_outstanding) / f.revenue as ps_ratio,
  (m.close_usd * f.shares_outstanding) / f.book_value as pb_ratio,
  ((m.close_usd * f.shares_outstanding) + f.total_debt) / f.ebitda as ev_ebitda,
  
  -- Growth metrics  
  f.revenue_growth_yoy,
  f.net_income_growth_yoy,
  
  -- Financial health
  f.debt_to_equity,
  f.current_ratio,
  
  -- Metadata
  f.period_end as financial_data_as_of
FROM market_data_daily m
CROSS JOIN LATERAL (...) f;''',
            'pros': ['One-stop shop for all ratios', 'Consistent calculations', 'Maximum query flexibility'],
            'cons': ['Large storage footprint', 'Complex refresh logic', 'Harder to debug issues'],
            'records': '~180,000 rows × ~15 columns = substantial storage'
        },
        
        {
            'name': 'mv_monthly_sector_performance',
            'approach': 'Aggregated + Monthly Granularity',
            'description': 'Sector-level aggregates, calculated monthly',
            'sql_preview': '''
CREATE MATERIALIZED VIEW mv_monthly_sector_performance AS
SELECT 
  c.sector,
  DATE_TRUNC('month', m.date) as month,
  COUNT(DISTINCT m.ticker) as companies_count,
  
  -- Aggregate metrics
  AVG(pe_ratios.pe_ratio) as avg_pe,
  PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY pe_ratios.pe_ratio) as median_pe,
  SUM(market_caps.market_cap) as total_sector_market_cap,
  AVG(volatility.volatility_30d) as avg_volatility,
  
  -- Performance
  (MAX(m.close_usd) / MIN(m.close_usd) - 1) as monthly_return
FROM market_data_daily m
JOIN companies c ON c.ticker = m.ticker
JOIN (...) pe_ratios ON ...
GROUP BY c.sector, DATE_TRUNC('month', m.date);''',
            'pros': ['Fast sector comparisons', 'Manageable size', 'Good for dashboards'],
            'cons': ['No individual company detail', 'Limited time granularity'],
            'records': '~2,400 (8 sectors × 25 years × 12 months/year)'
        },
        
        {
            'name': 'mv_tiered_analytics',
            'approach': 'Tiered Time Granularity',
            'description': 'Daily recent + Weekly historical + Monthly ancient',
            'sql_preview': '''
CREATE MATERIALIZED VIEW mv_tiered_analytics AS
-- Recent data: Daily granularity (last 2 years)
SELECT *, 'daily' as granularity
FROM daily_calculations 
WHERE date >= CURRENT_DATE - INTERVAL '2 years'

UNION ALL

-- Medium-term: Weekly granularity (2-10 years ago)
SELECT *, 'weekly' as granularity  
FROM weekly_calculations
WHERE date >= CURRENT_DATE - INTERVAL '10 years'
  AND date < CURRENT_DATE - INTERVAL '2 years'

UNION ALL

-- Long-term: Monthly granularity (10+ years ago)
SELECT *, 'monthly' as granularity
FROM monthly_calculations  
WHERE date < CURRENT_DATE - INTERVAL '10 years';''',
            'pros': ['Optimal storage/performance balance', 'High detail where needed', 'Manageable refresh times'],
            'cons': ['Complex logic', 'Mixed granularity requires careful querying'],
            'records': '~50,000 (optimized across time periods)'
        }
    ]
    
    for i, example in enumerate(examples, 1):
        print(f"\n{i}. {example['name']}")
        print(f"   Approach: {example['approach']}")
        print(f"   Description: {example['description']}")
        print(f"   Estimated records: {example['records']}")
        print(f"   ")
        print(f"   ✅ PROS: {', '.join(example['pros'])}")
        print(f"   ⚠️  CONS: {', '.join(example['cons'])}")
        print(f"   ")
        print("   SQL Preview:")
        # Show first few lines of SQL
        sql_lines = example['sql_preview'].strip().split('\n')
        for line in sql_lines[:8]:
            print(f"   {line}")
        if len(sql_lines) > 8:
            print("   ...")

def explain_mv_refresh_strategies():
    print(f"\n🔄 MATERIALIZED VIEW REFRESH STRATEGIES")
    print("="*50)
    
    print("❓ WHEN do you refresh materialized views?")
    print("   Option A: MANUAL refresh")
    print("   ✅ REFRESH MATERIALIZED VIEW mv_name;")
    print("   ✅ You control exactly when")
    print("   ⚠️  Easy to forget, data gets stale")
    print("   ")
    print("   Option B: SCHEDULED refresh (recommended)")
    print("   ✅ Daily: 2:00 AM - REFRESH MATERIALIZED VIEW mv_daily_ratios;")
    print("   ✅ Weekly: Sunday - REFRESH MATERIALIZED VIEW mv_sector_performance;")
    print("   ✅ After data loads - Triggered by ETL pipeline")
    print("   ")
    print("   Option C: INCREMENTAL refresh")
    print("   ✅ Only refresh new/changed data")
    print("   ⚠️  More complex to implement")
    
    print(f"\n⏱️  HOW LONG do refreshes take?")
    print("   • Simple aggregates (sector): ~10-30 seconds")
    print("   • Complex ratios (daily): ~2-5 minutes") 
    print("   • Full historical (25 years): ~10-20 minutes")
    print("   • Depends on: data volume, calculation complexity, server power")

def provide_recommendations():
    print(f"\n🎯 RECOMMENDATIONS FOR YOUR TDB SYSTEM")
    print("="*50)
    
    supabase = get_supabase()
    
    # Check current data volume
    try:
        market_count = supabase.table('market_data_daily').select('*', count='exact').execute()
        financial_count = supabase.table('mv_financials_simple').select('*', count='exact').execute()
        
        print(f"📊 Your Current Data Scale:")
        print(f"   Market data: {market_count.count:,} records")
        print(f"   Financial data: {financial_count.count:,} records") 
        print(f"   Time span: 25+ years")
        print(f"   Companies: 27")
        
    except Exception as e:
        print(f"Error checking data: {e}")
    
    print(f"\n💡 RECOMMENDED APPROACH FOR TDB:")
    
    print(f"\n1️⃣  START SIMPLE (Phase 1):")
    print(f"   CREATE: mv_daily_pe_ratios")
    print(f"   • Just P/E ratios, daily granularity")
    print(f"   • ~180K records, fast refresh")
    print(f"   • Test the concept, measure performance improvement")
    
    print(f"\n2️⃣  EXPAND GRADUALLY (Phase 2):")
    print(f"   CREATE: mv_comprehensive_daily_ratios") 
    print(f"   • All major ratios (P/E, P/B, EV/EBITDA, P/S)")
    print(f"   • Daily granularity for maximum flexibility")
    print(f"   • One query handles most valuation needs")
    
    print(f"\n3️⃣  ADD AGGREGATES (Phase 3):")
    print(f"   CREATE: mv_monthly_sector_performance")
    print(f"   • Sector-level benchmarking")
    print(f"   • Monthly granularity (sufficient for sector trends)")
    print(f"   • Enable fast 'how does AAPL compare to tech sector' queries")
    
    print(f"\n🔧 IMPLEMENTATION DETAILS:")
    print(f"   • Refresh schedule: Daily at 3 AM (after market data loads)")
    print(f"   • Start with 1 MV, measure performance, then expand")
    print(f"   • Use CONCURRENTLY option to avoid locking during refresh")
    print(f"   • Monitor storage usage and query performance")
    
    print(f"\n⚡ WHY THIS APPROACH WORKS:")
    print(f"   ✅ Specific metrics: Easier to debug and optimize")
    print(f"   ✅ Daily granularity: Maximum query flexibility") 
    print(f"   ✅ Phased rollout: Learn and iterate")
    print(f"   ✅ 25+ years of data: MVs become essential for performance")

def main():
    """Comprehensive explanation of materialized view concepts and options"""
    
    print("🎓 MATERIALIZED VIEWS: COMPLETE GUIDE")
    print("="*70)
    print("Understanding concepts, design choices, and implementation strategies")
    
    explain_mv_concepts()
    show_mv_design_examples()
    explain_mv_refresh_strategies()
    provide_recommendations()
    
    print(f"\n🎯 KEY TAKEAWAYS:")
    print(f"1. MVs are FLEXIBLE - you choose metrics, granularity, time scope")
    print(f"2. Start SIMPLE - one specific metric, then expand")
    print(f"3. Consider your QUERY PATTERNS - optimize for most common uses")
    print(f"4. Plan REFRESH strategy - automated scheduling is essential")
    print(f"5. With 25+ years data, MVs become CRITICAL for performance")
    
    print(f"\n✨ BOTTOM LINE:")
    print(f"You have complete control over what goes in a materialized view!")
    print(f"Start with the most painful query (daily P/E ratios) and expand from there.")

if __name__ == "__main__":
    main()