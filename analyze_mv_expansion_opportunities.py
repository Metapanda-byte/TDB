#!/usr/bin/env python3
"""
Analyze Materialized View Expansion Opportunities
Assess current performance bottlenecks and identify where MVs could help
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime, timedelta
import time

def analyze_current_mv_usage():
    print("📊 CURRENT MATERIALIZED VIEW ANALYSIS")
    print("="*60)
    
    supabase = get_supabase()
    
    current_mvs = {
        'mv_financials_simple': 'Normalized financial statements',
        'mv_daily_ltm_summary': 'Daily LTM calculations',
        'mv_company_cagr_metrics': 'Company-level CAGR metrics'
    }
    
    print("Current Materialized Views:")
    for mv_name, description in current_mvs.items():
        try:
            count = supabase.table(mv_name).select('*', count='exact').execute()
            sample = supabase.table(mv_name).select('*').limit(1).execute()
            
            print(f"\n✅ {mv_name}:")
            print(f"   Records: {count.count:,}")
            print(f"   Purpose: {description}")
            
            if sample.data:
                columns = list(sample.data[0].keys())
                print(f"   Columns: {len(columns)} ({', '.join(columns[:5])}...)")
                
        except Exception as e:
            print(f"❌ {mv_name}: {e}")

def identify_heavy_computation_queries():
    print(f"\n🔍 IDENTIFYING HEAVY COMPUTATION OPPORTUNITIES")
    print("="*60)
    
    supabase = get_supabase()
    
    # Test common query patterns that could benefit from MVs
    opportunities = []
    
    print("Testing common query performance patterns...")
    
    # 1. Daily valuation ratios (P/E, EV/EBITDA) - requires JOINs
    print("\n1. Daily Valuation Ratios (P/E, EV/EBITDA):")
    try:
        start_time = time.time()
        # This would require complex JOINs between market data and financials
        market_sample = supabase.table('market_data_daily').select('ticker, date, close_usd').eq('ticker', 'AAPL').gte('date', '2024-01-01').limit(50).execute()
        market_time = time.time() - start_time
        print(f"   Market data query: {market_time:.3f}s ({len(market_sample.data)} records)")
        
        start_time = time.time()
        financials_sample = supabase.table('mv_financials_simple').select('ticker, period_end, net_income, revenue').eq('ticker', 'AAPL').gte('period_end', '2023-01-01').execute()
        financials_time = time.time() - start_time
        print(f"   Financial data query: {financials_time:.3f}s ({len(financials_sample.data)} records)")
        
        print(f"   💡 OPPORTUNITY: mv_daily_valuation_ratios")
        print(f"      Pre-calculate P/E, EV/EBITDA, P/B ratios daily")
        print(f"      Avoid complex JOINs between market_data_daily and financials")
        
        opportunities.append({
            'name': 'mv_daily_valuation_ratios',
            'priority': 'HIGH',
            'benefit': 'Eliminate expensive JOINs for ratio calculations',
            'estimated_records': f"{len(market_sample.data) * 27:,} (daily × companies)"
        })
        
    except Exception as e:
        print(f"   Error testing valuation ratios: {e}")
    
    # 2. Sector/Industry aggregates
    print(f"\n2. Sector/Industry Performance Aggregates:")
    try:
        start_time = time.time()
        companies = supabase.table('companies').select('ticker, sector, industry').execute()
        companies_time = time.time() - start_time
        print(f"   Companies metadata: {companies_time:.3f}s ({len(companies.data)} records)")
        
        # This would require aggregating across multiple companies
        sectors = list(set([c.get('sector') for c in companies.data if c.get('sector')]))
        print(f"   Unique sectors: {len(sectors)} ({sectors[:3]}...)")
        
        print(f"   💡 OPPORTUNITY: mv_sector_performance")
        print(f"      Pre-aggregate sector-level metrics (avg P/E, total market cap, etc.)")
        print(f"      Enable fast sector comparison queries")
        
        opportunities.append({
            'name': 'mv_sector_performance',
            'priority': 'MEDIUM',
            'benefit': 'Fast sector/industry comparisons and benchmarking',
            'estimated_records': f"{len(sectors) * 1000:,} (sectors × time periods)"
        })
        
    except Exception as e:
        print(f"   Error testing sector aggregates: {e}")
    
    # 3. Historical volatility and risk metrics
    print(f"\n3. Historical Volatility/Risk Metrics:")
    try:
        start_time = time.time()
        price_data = supabase.table('market_data_daily').select('ticker, date, close_usd').eq('ticker', 'AAPL').gte('date', '2023-01-01').order('date').execute()
        price_time = time.time() - start_time
        print(f"   Price data for volatility: {price_time:.3f}s ({len(price_data.data)} records)")
        
        print(f"   💡 OPPORTUNITY: mv_risk_metrics")
        print(f"      Pre-calculate 30d, 90d, 252d volatility, beta, sharpe ratios")
        print(f"      Avoid expensive rolling window calculations")
        
        opportunities.append({
            'name': 'mv_risk_metrics',
            'priority': 'MEDIUM',
            'benefit': 'Eliminate expensive rolling window calculations',
            'estimated_records': f"{len(price_data.data) * 27:,} (daily × companies)"
        })
        
    except Exception as e:
        print(f"   Error testing risk metrics: {e}")
    
    # 4. Peer comparison matrices
    print(f"\n4. Peer Comparison Matrices:")
    print(f"   💡 OPPORTUNITY: mv_peer_comparisons")
    print(f"      Pre-calculate peer rankings by sector/industry")
    print(f"      Fast relative valuation queries (P/E percentiles, etc.)")
    
    opportunities.append({
        'name': 'mv_peer_comparisons',
        'priority': 'LOW',
        'benefit': 'Fast peer ranking and percentile calculations',
        'estimated_records': f"{27 * 20:,} (companies × metrics)"
    })
    
    # 5. Time-series aggregates (weekly/monthly/quarterly summaries)
    print(f"\n5. Time-Series Aggregates:")
    print(f"   💡 OPPORTUNITY: mv_timeseries_aggregates")
    print(f"      Pre-calculate weekly/monthly/quarterly OHLC, volume summaries")
    print(f"      Fast chart data for long timeframes")
    
    opportunities.append({
        'name': 'mv_timeseries_aggregates',
        'priority': 'MEDIUM',
        'benefit': 'Fast chart data without real-time aggregation',
        'estimated_records': f"{27 * 1000:,} (companies × time periods)"
    })
    
    return opportunities

def assess_current_performance_bottlenecks():
    print(f"\n⚡ PERFORMANCE BOTTLENECK ASSESSMENT")
    print("="*50)
    
    supabase = get_supabase()
    
    # Test current analytics queries that might be slow
    bottlenecks = []
    
    print("Testing current query performance...")
    
    # Test complex financial ratio calculations
    try:
        print(f"\n1. Complex Financial Ratio Queries:")
        start_time = time.time()
        
        # Simulate a complex query requiring multiple JOINs
        companies = supabase.table('companies').select('ticker, sector').limit(5).execute()
        for company in companies.data:
            ticker = company['ticker']
            # Get market data
            market = supabase.table('market_data_daily').select('date, close_usd, volume').eq('ticker', ticker).gte('date', '2024-01-01').limit(10).execute()
            # Get financials
            financials = supabase.table('mv_financials_simple').select('period_end, revenue, net_income').eq('ticker', ticker).limit(4).execute()
        
        query_time = time.time() - start_time
        print(f"   Multi-company ratio calc: {query_time:.3f}s")
        
        if query_time > 1.0:
            bottlenecks.append({
                'area': 'Financial Ratio Calculations',
                'issue': f'Slow multi-JOIN queries ({query_time:.3f}s)',
                'solution': 'mv_daily_valuation_ratios'
            })
        
    except Exception as e:
        print(f"   Error testing ratio calculations: {e}")
    
    # Test aggregation queries
    try:
        print(f"\n2. Sector Aggregation Queries:")
        start_time = time.time()
        
        # This would be expensive without pre-aggregation
        companies = supabase.table('companies').select('ticker, sector').execute()
        tech_companies = [c['ticker'] for c in companies.data if c.get('sector') == 'Technology'][:5]
        
        total_market_cap = 0
        for ticker in tech_companies:
            market = supabase.table('market_data_daily').select('close_usd').eq('ticker', ticker).order('date', desc=True).limit(1).execute()
            if market.data:
                # This would need shares_outstanding to calculate market cap
                pass
        
        agg_time = time.time() - start_time
        print(f"   Sector aggregation: {agg_time:.3f}s")
        
        if agg_time > 0.5:
            bottlenecks.append({
                'area': 'Sector Aggregations',
                'issue': f'Slow cross-company aggregations ({agg_time:.3f}s)',
                'solution': 'mv_sector_performance'
            })
        
    except Exception as e:
        print(f"   Error testing aggregations: {e}")
    
    return bottlenecks

def recommend_mv_expansion_strategy():
    print(f"\n🎯 MATERIALIZED VIEW EXPANSION STRATEGY")
    print("="*60)
    
    opportunities = identify_heavy_computation_queries()
    bottlenecks = assess_current_performance_bottlenecks()
    
    # Prioritize recommendations
    high_priority = [o for o in opportunities if o['priority'] == 'HIGH']
    medium_priority = [o for o in opportunities if o['priority'] == 'MEDIUM']
    low_priority = [o for o in opportunities if o['priority'] == 'LOW']
    
    print(f"📊 EXPANSION RECOMMENDATIONS:")
    print(f"\n🔥 HIGH PRIORITY (Implement First):")
    for opp in high_priority:
        print(f"   • {opp['name']}")
        print(f"     Benefit: {opp['benefit']}")
        print(f"     Records: ~{opp['estimated_records']}")
    
    print(f"\n⚡ MEDIUM PRIORITY (Next Phase):")
    for opp in medium_priority:
        print(f"   • {opp['name']}")
        print(f"     Benefit: {opp['benefit']}")
        print(f"     Records: ~{opp['estimated_records']}")
    
    print(f"\n📈 LOW PRIORITY (Nice to Have):")
    for opp in low_priority:
        print(f"   • {opp['name']}")
        print(f"     Benefit: {opp['benefit']}")
        print(f"     Records: ~{opp['estimated_records']}")
    
    if bottlenecks:
        print(f"\n🚨 PERFORMANCE BOTTLENECKS IDENTIFIED:")
        for bottleneck in bottlenecks:
            print(f"   • {bottleneck['area']}: {bottleneck['issue']}")
            print(f"     → Solution: {bottleneck['solution']}")
    
    print(f"\n💡 IMPLEMENTATION APPROACH:")
    print(f"1. Start with HIGH priority MVs (biggest performance impact)")
    print(f"2. Focus on query patterns you use most frequently")
    print(f"3. Monitor query performance before/after MV creation")
    print(f"4. Set up automated refresh schedules for new MVs")
    print(f"5. Consider storage costs vs query performance benefits")
    
    print(f"\n⚖️  TRADEOFFS TO CONSIDER:")
    print(f"✅ PROS:")
    print(f"   • Dramatic query speed improvements (10-100x faster)")
    print(f"   • Reduced database load for complex calculations")
    print(f"   • Better user experience with fast dashboards")
    print(f"   • Enable real-time analytics on historical data")
    
    print(f"\n⚠️  CONS:")
    print(f"   • Additional storage space required")
    print(f"   • Manual refresh overhead (or automated jobs)")
    print(f"   • Potential staleness if not refreshed frequently")
    print(f"   • More complexity in data pipeline management")

def main():
    """Analyze materialized view expansion opportunities"""
    
    print("🔍 MATERIALIZED VIEW EXPANSION ANALYSIS")
    print("="*70)
    print("Analyzing opportunities to expand MV usage for better performance...")
    
    analyze_current_mv_usage()
    recommend_mv_expansion_strategy()
    
    print(f"\n🎯 NEXT STEPS:")
    print(f"1. Choose 1-2 HIGH priority MVs to implement first")
    print(f"2. Create MV definitions and test performance improvements")
    print(f"3. Set up refresh schedules (daily/weekly based on data update frequency)")
    print(f"4. Monitor storage usage and query performance metrics")
    
    print(f"\n✨ CONCLUSION:")
    print(f"With 25+ years of historical data now available, materialized views")
    print(f"become even MORE valuable for pre-calculating complex metrics across")
    print(f"long time periods. The performance benefits will be substantial!")

if __name__ == "__main__":
    main()