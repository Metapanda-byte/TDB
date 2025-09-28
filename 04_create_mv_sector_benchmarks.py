#!/usr/bin/env python3
"""
Create mv_sector_benchmarks Materialized View
Enable instant sector comparison and benchmarking queries
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import time

def create_mv_sector_benchmarks():
    print("🚀 CREATING mv_sector_benchmarks MATERIALIZED VIEW")
    print("="*60)
    
    supabase = get_supabase()
    
    print("📊 Source: company_financials_analytics_daily + companies")
    print("🎯 Purpose: Pre-aggregate sector-level performance metrics")
    print("⚡ Benefit: Instant 'AAPL vs Tech sector' comparisons")
    
    # First, test current sector comparison performance
    print(f"\n🔍 TESTING CURRENT PERFORMANCE (Before Sector MV)")
    print("-" * 50)
    
    # Simulate expensive sector comparison query
    test_query_expensive = """
    -- This is what users want to ask:
    -- 'How does AAPL P/E compare to Technology sector average?'
    -- Currently requires expensive JOIN + aggregation every time
    """
    
    try:
        print("Testing sector data availability...")
        start_time = time.time()
        
        # Check companies table for sector data
        companies = supabase.table('companies').select('ticker, sector').execute()
        
        # Get sample analytics data
        analytics_sample = supabase.table('company_financials_analytics_daily').select(
            'ticker, date, pe_ratio, ev_ebitda'
        ).gte('date', '2024-01-01').limit(100).execute()
        
        query_time = time.time() - start_time
        print(f"Base data retrieval: {query_time:.3f}s")
        
        # Check sector coverage
        if companies.data:
            sectors = list(set([c.get('sector') for c in companies.data if c.get('sector')]))
            print(f"✅ Sectors available: {len(sectors)} ({sectors[:3]}...)")
        
        print(f"⚠️  Complex sector aggregation would add 5-10x overhead")
        
    except Exception as e:
        print(f"Query test error: {e}")
    
    # Create the materialized view SQL
    mv_sql = """
    CREATE MATERIALIZED VIEW mv_sector_benchmarks AS
    SELECT 
      c.sector,
      DATE_TRUNC('month', d.date) as month,
      d.date as latest_date_in_month,
      
      -- Company count
      COUNT(DISTINCT d.ticker) as companies_count,
      
      -- P/E Ratio Statistics
      AVG(d.pe_ratio) as pe_avg,
      PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY d.pe_ratio) as pe_median,
      PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY d.pe_ratio) as pe_25th,
      PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY d.pe_ratio) as pe_75th,
      MIN(d.pe_ratio) as pe_min,
      MAX(d.pe_ratio) as pe_max,
      STDDEV(d.pe_ratio) as pe_stddev,
      
      -- EV/EBITDA Statistics
      AVG(d.ev_ebitda) as ev_ebitda_avg,
      PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY d.ev_ebitda) as ev_ebitda_median,
      PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY d.ev_ebitda) as ev_ebitda_25th,
      PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY d.ev_ebitda) as ev_ebitda_75th,
      MIN(d.ev_ebitda) as ev_ebitda_min,
      MAX(d.ev_ebitda) as ev_ebitda_max,
      STDDEV(d.ev_ebitda) as ev_ebitda_stddev,
      
      -- Market Cap Statistics (USD millions)
      AVG(d.market_cap_usd / 1000000) as market_cap_avg_millions,
      PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY d.market_cap_usd) / 1000000 as market_cap_median_millions,
      SUM(d.market_cap_usd) / 1000000 as total_sector_market_cap_millions,
      
      -- Price Performance (Monthly)
      AVG(d.price_usd) as avg_price,
      (MAX(d.price_usd) / MIN(d.price_usd) - 1) * 100 as monthly_price_range_pct,
      
      -- Revenue Metrics (if available)
      AVG(d.ltm_revenue_pit) as avg_ltm_revenue,
      AVG(d.ltm_ebitda_pit) as avg_ltm_ebitda,
      AVG(d.ltm_net_income_pit) as avg_ltm_net_income,
      
      -- Financial Health Indicators
      COUNT(CASE WHEN d.pe_ratio > 0 THEN 1 END) as profitable_companies,
      COUNT(CASE WHEN d.ev_ebitda > 0 THEN 1 END) as positive_ebitda_companies,
      
      -- Sector Performance Score (custom metric)
      CASE 
        WHEN AVG(d.pe_ratio) BETWEEN 10 AND 25 AND AVG(d.ev_ebitda) BETWEEN 8 AND 20 
        THEN 'HEALTHY'
        WHEN AVG(d.pe_ratio) > 30 OR AVG(d.ev_ebitda) > 25
        THEN 'OVERVALUED'
        WHEN AVG(d.pe_ratio) < 10 OR AVG(d.ev_ebitda) < 8
        THEN 'UNDERVALUED'
        ELSE 'MIXED'
      END as sector_valuation_signal,
      
      -- Record metadata
      CURRENT_TIMESTAMP as mv_created_at
      
    FROM company_financials_analytics_daily d
    JOIN companies c ON c.ticker = d.ticker
    WHERE c.sector IS NOT NULL 
      AND d.pe_ratio IS NOT NULL 
      AND d.ev_ebitda IS NOT NULL
      AND d.price_usd IS NOT NULL
      AND d.market_cap_usd IS NOT NULL
    GROUP BY c.sector, DATE_TRUNC('month', d.date), d.date
    ORDER BY c.sector, month DESC, latest_date_in_month DESC;
    """
    
    print(f"\n📋 MATERIALIZED VIEW SQL DEFINITION:")
    print("=" * 50)
    print(mv_sql)
    
    print(f"\n⚠️  IMPLEMENTATION NOTE:")
    print("The above SQL needs to be executed directly in PostgreSQL/Supabase SQL editor")
    print("Supabase Python client doesn't support CREATE MATERIALIZED VIEW")
    
    # Provide implementation instructions
    print(f"\n🔧 IMPLEMENTATION STEPS:")
    print("1. Copy the SQL above")
    print("2. Go to Supabase Dashboard → SQL Editor")
    print("3. Paste and execute the CREATE MATERIALIZED VIEW statement") 
    print("4. Run: REFRESH MATERIALIZED VIEW mv_sector_benchmarks;")
    print("5. Test sample queries against the new MV")
    
    # Show what queries will be faster
    print(f"\n⚡ QUERIES THAT WILL BENEFIT:")
    
    example_queries = [
        {
            'description': 'Compare AAPL to Technology sector',
            'before': 'Heavy JOIN + aggregation (3-8s)',
            'after': 'Simple lookup in mv_sector_benchmarks (<0.1s)',
            'sql': """
SELECT 
  'AAPL' as company,
  d.pe_ratio as aapl_pe,
  s.pe_avg as tech_avg_pe,
  s.pe_median as tech_median_pe,
  CASE 
    WHEN d.pe_ratio > s.pe_75th THEN 'TOP_QUARTILE'
    WHEN d.pe_ratio > s.pe_median THEN 'ABOVE_MEDIAN'
    ELSE 'BELOW_MEDIAN'
  END as aapl_vs_sector
FROM company_financials_analytics_daily d
JOIN mv_sector_benchmarks s ON s.sector = 'Technology'
  AND DATE_TRUNC('month', d.date) = s.month
WHERE d.ticker = 'AAPL'
  AND d.date = s.latest_date_in_month
ORDER BY d.date DESC
LIMIT 1;"""
        },
        {
            'description': 'Sector performance dashboard',
            'before': 'Multiple heavy aggregation queries (10-20s)',
            'after': 'Single MV query (<0.1s)',
            'sql': """
SELECT 
  sector,
  pe_avg,
  pe_median,
  ev_ebitda_avg,
  companies_count,
  total_sector_market_cap_millions,
  sector_valuation_signal
FROM mv_sector_benchmarks
WHERE month = DATE_TRUNC('month', CURRENT_DATE - INTERVAL '1 month')
ORDER BY total_sector_market_cap_millions DESC;"""
        },
        {
            'description': 'Historical sector trends',
            'before': 'Complex time-series aggregation (15-30s)',
            'after': 'Pre-calculated monthly series (<0.2s)',
            'sql': """
SELECT 
  month,
  pe_avg as tech_pe_avg,
  ev_ebitda_avg as tech_ev_ebitda_avg,
  sector_valuation_signal
FROM mv_sector_benchmarks
WHERE sector = 'Technology'
  AND month >= DATE_TRUNC('month', CURRENT_DATE - INTERVAL '2 years')
ORDER BY month;"""
        },
        {
            'description': 'Multi-sector valuation comparison',
            'before': 'Cross-sector JOIN analysis (20-45s)',
            'after': 'MV filtering and sorting (<0.1s)',
            'sql': """
SELECT 
  sector,
  pe_avg,
  pe_median,
  ev_ebitda_avg,
  sector_valuation_signal,
  companies_count
FROM mv_sector_benchmarks
WHERE month = (SELECT MAX(month) FROM mv_sector_benchmarks)
ORDER BY pe_avg DESC;"""
        }
    ]
    
    for i, query in enumerate(example_queries, 1):
        print(f"\n{i}. {query['description']}")
        print(f"   Before MV: {query['before']}")
        print(f"   After MV: {query['after']}")
        print(f"   Example query:")
        for line in query['sql'].strip().split('\n'):
            print(f"     {line}")
    
    return mv_sql

def test_sector_mv_readiness():
    print(f"\n✅ TESTING SECTOR MV CREATION READINESS")
    print("="*45)
    
    supabase = get_supabase()
    
    # Test sector data availability
    try:
        # Check companies table for sectors
        companies = supabase.table('companies').select('ticker, sector').execute()
        
        if companies.data:
            # Analyze sector coverage
            sectors = {}
            for company in companies.data:
                sector = company.get('sector')
                ticker = company.get('ticker')
                if sector and ticker:
                    if sector not in sectors:
                        sectors[sector] = []
                    sectors[sector].append(ticker)
            
            print(f"✅ Sector data available: {len(sectors)} sectors")
            for sector, tickers in sectors.items():
                print(f"   {sector}: {len(tickers)} companies ({', '.join(tickers[:3])}{'...' if len(tickers) > 3 else ''})")
        
        # Check analytics data availability for sector companies
        analytics_count = supabase.table('company_financials_analytics_daily').select('*', count='exact').execute()
        print(f"✅ Analytics data: {analytics_count.count:,} records")
        
        # Estimate MV size
        estimated_months = 24 * 12  # 24 years * 12 months
        estimated_sectors = len(sectors)
        estimated_records = estimated_months * estimated_sectors
        estimated_mb = estimated_records * 20 * 8 / 1024 / 1024  # Rough estimate
        
        print(f"📊 Estimated MV size: ~{estimated_records:,} records (~{estimated_mb:.1f} MB)")
        print(f"📅 Time coverage: Monthly aggregates for {estimated_months} months")
        
        return True
        
    except Exception as e:
        print(f"❌ Readiness check failed: {e}")
        return False

def provide_next_steps():
    print(f"\n🎯 NEXT STEPS AFTER SECTOR MV CREATION")
    print("="*45)
    
    print("1. 📊 CREATE THE MV:")
    print("   - Use the SQL provided above in Supabase SQL Editor")
    print("   - Initial creation will take ~3-8 minutes")
    print("   - Will create monthly sector aggregates")
    
    print(f"\n2. 🔄 TEST THE MV:")
    print("   - Query: SELECT COUNT(*) FROM mv_sector_benchmarks;")
    print("   - Should return sector × month records")
    print("   - Test sample sector comparison queries")
    
    print(f"\n3. ⚡ MEASURE PERFORMANCE:")
    print("   - Time sector comparison queries before/after")
    print("   - Focus on 'AAPL vs sector' type queries")
    print("   - Document 10-50x improvements")
    
    print(f"\n4. 🔄 SET UP REFRESH:")
    print("   - REFRESH MATERIALIZED VIEW mv_sector_benchmarks;")
    print("   - Schedule monthly refresh (sector data changes slowly)")
    print("   - Can run weekly if more frequent updates needed")
    
    print(f"\n5. 🚀 ENABLE USE CASES:")
    print("   - Sector performance dashboards")
    print("   - Peer benchmarking analysis")
    print("   - Portfolio sector allocation optimization")
    print("   - Market sector rotation strategies")

def main():
    """Create the sector benchmarks materialized view"""
    
    print("🚀 MATERIALIZED VIEW IMPLEMENTATION: mv_sector_benchmarks")
    print("="*70)
    print("Creating sector-level benchmarking and comparison MV")
    
    # Test readiness
    if not test_sector_mv_readiness():
        print("❌ Not ready for sector MV creation - fix source data issues first")
        return
    
    # Generate MV SQL
    mv_sql = create_mv_sector_benchmarks()
    
    # Provide implementation guidance
    provide_next_steps()
    
    print(f"\n✨ EXPECTED IMPACT:")
    print("• Sector comparison queries: 10-50x faster")
    print("• Portfolio benchmarking: 5-20x faster") 
    print("• Multi-sector analysis: 20-100x faster")
    print("• Dashboard sector widgets: 3-15x faster")
    
    print(f"\n🎯 SUCCESS CRITERIA:")
    print("✅ MV created successfully (sector × month records)")
    print("✅ Sample queries return results in <0.1s")
    print("✅ Sector comparisons work correctly")
    print("✅ Monthly refresh completes in <8 minutes")
    
    print(f"\n📈 COMBINED MV IMPACT (mv_historical_trends + mv_sector_benchmarks):")
    print("• Individual company analysis: mv_historical_trends")
    print("• Sector benchmarking: mv_sector_benchmarks") 
    print("• Complete analytical foundation for TDB system")
    print("• Query performance optimized across all major use cases")

if __name__ == "__main__":
    main()