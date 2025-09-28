#!/usr/bin/env python3
"""
Analyze Current Computed Metrics Tables Structure
Understand the exact schema and data available for MV creation
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import json

def analyze_computed_tables_detailed():
    print("🔍 DETAILED COMPUTED METRICS ANALYSIS")
    print("="*60)
    
    supabase = get_supabase()
    
    tables_to_analyze = [
        'company_financials_analytics_daily',
        'company_financials_analytics_weekly', 
        'company_financials_analytics_monthly'
    ]
    
    table_schemas = {}
    
    for table_name in tables_to_analyze:
        print(f"\n📊 {table_name}")
        print("-" * 50)
        
        try:
            # Get basic stats
            count_result = supabase.table(table_name).select('*', count='exact').execute()
            sample = supabase.table(table_name).select('*').limit(3).execute()
            
            print(f"Records: {count_result.count:,}")
            
            if sample.data:
                # Analyze schema in detail
                columns = list(sample.data[0].keys())
                sample_record = sample.data[0]
                
                print(f"Total columns: {len(columns)}")
                
                # Categorize columns
                categories = {
                    'identifiers': [],
                    'dates': [],
                    'ratios': [],
                    'financial_metrics': [],
                    'market_metrics': [],
                    'computed_metrics': [],
                    'metadata': []
                }
                
                for col in columns:
                    col_lower = col.lower()
                    value = sample_record[col]
                    
                    if col_lower in ['ticker', 'company_id', 'id']:
                        categories['identifiers'].append((col, type(value).__name__, value))
                    elif 'date' in col_lower or 'time' in col_lower:
                        categories['dates'].append((col, type(value).__name__, value))
                    elif any(ratio in col_lower for ratio in ['_ratio', 'pe_', 'pb_', 'ps_', 'ev_']):
                        categories['ratios'].append((col, type(value).__name__, value))
                    elif any(fin in col_lower for fin in ['revenue', 'income', 'ebitda', 'debt', 'assets', 'cash']):
                        categories['financial_metrics'].append((col, type(value).__name__, value))
                    elif any(mkt in col_lower for mkt in ['price', 'market_cap', 'volume', 'close', 'open', 'high', 'low']):
                        categories['market_metrics'].append((col, type(value).__name__, value))
                    elif any(comp in col_lower for comp in ['ltm_', 'yoy_', 'avg_', 'growth_', 'margin']):
                        categories['computed_metrics'].append((col, type(value).__name__, value))
                    else:
                        categories['metadata'].append((col, type(value).__name__, value))
                
                # Print categorized schema
                for category, items in categories.items():
                    if items:
                        print(f"\n  {category.upper()}: ({len(items)} columns)")
                        for col, col_type, sample_val in items[:3]:  # Show first 3
                            # Format sample value for display
                            if sample_val is None:
                                display_val = "NULL"
                            elif isinstance(sample_val, (int, float)):
                                display_val = f"{sample_val:,.2f}" if isinstance(sample_val, float) else f"{sample_val:,}"
                            else:
                                display_val = str(sample_val)[:20]
                            
                            print(f"    {col}: {col_type} = {display_val}")
                        
                        if len(items) > 3:
                            print(f"    ... and {len(items) - 3} more")
                
                # Get date range
                try:
                    date_col = 'date'  # Assume standard date column
                    earliest = supabase.table(table_name).select(date_col).order(date_col).limit(1).execute()
                    latest = supabase.table(table_name).select(date_col).order(date_col, desc=True).limit(1).execute()
                    
                    if earliest.data and latest.data:
                        earliest_date = earliest.data[0][date_col]
                        latest_date = latest.data[0][date_col]
                        
                        earliest_dt = datetime.fromisoformat(earliest_date)
                        latest_dt = datetime.fromisoformat(latest_date)
                        years_span = (latest_dt - earliest_dt).days / 365.25
                        
                        print(f"\n  DATE RANGE: {earliest_date} to {latest_date} ({years_span:.1f} years)")
                        
                        # Check company coverage
                        companies = supabase.table(table_name).select('ticker').execute()
                        unique_tickers = list(set([r['ticker'] for r in companies.data if r.get('ticker')]))
                        print(f"  COMPANIES: {len(unique_tickers)} ({', '.join(sorted(unique_tickers)[:5])}{'...' if len(unique_tickers) > 5 else ''})")
                    
                except Exception as e:
                    print(f"  Could not determine date range: {e}")
                
                # Store schema for MV planning
                table_schemas[table_name] = {
                    'total_columns': len(columns),
                    'categories': categories,
                    'record_count': count_result.count,
                    'sample_record': sample_record
                }
                
        except Exception as e:
            print(f"❌ Error analyzing {table_name}: {e}")
            table_schemas[table_name] = {'error': str(e)}
    
    return table_schemas

def identify_mv_opportunities(schemas):
    print(f"\n💡 MATERIALIZED VIEW OPPORTUNITIES ANALYSIS")
    print("="*60)
    
    # Analyze what MVs we can build based on available data
    opportunities = []
    
    # Check if we have the main analytics table
    daily_table = 'company_financials_analytics_daily'
    
    if daily_table in schemas and 'categories' in schemas[daily_table]:
        daily_schema = schemas[daily_table]
        categories = daily_schema['categories']
        
        print(f"✅ Primary source table available: {daily_table}")
        print(f"   Records: {daily_schema['record_count']:,}")
        
        # Opportunity 1: Sector Benchmarks
        has_ratios = len(categories.get('ratios', [])) > 0
        has_identifiers = len(categories.get('identifiers', [])) > 0
        
        if has_ratios and has_identifiers:
            opportunities.append({
                'name': 'mv_sector_benchmarks',
                'priority': 'HIGH',
                'description': 'Pre-aggregate sector-level performance metrics',
                'source_tables': [daily_table, 'companies'],
                'key_metrics': [col[0] for col in categories.get('ratios', [])[:5]],
                'estimated_records': daily_schema['record_count'] // 100,  # Rough estimate
                'benefits': ['Instant sector comparisons', 'Portfolio benchmarking', 'Relative valuation queries']
            })
            
        # Opportunity 2: Historical Trends 
        has_computed = len(categories.get('computed_metrics', [])) > 0
        has_financial = len(categories.get('financial_metrics', [])) > 0
        
        if has_computed or has_financial:
            opportunities.append({
                'name': 'mv_historical_trends',
                'priority': 'HIGH', 
                'description': 'Pre-calculate rolling averages and trend metrics',
                'source_tables': [daily_table],
                'key_metrics': [col[0] for col in categories.get('computed_metrics', [])[:3]] + [col[0] for col in categories.get('ratios', [])[:3]],
                'estimated_records': daily_schema['record_count'],
                'benefits': ['Fast trend analysis', 'Rolling calculations', 'Historical volatility']
            })
        
        # Opportunity 3: Risk Analytics
        has_market = len(categories.get('market_metrics', [])) > 0
        
        if has_market and has_ratios:
            opportunities.append({
                'name': 'mv_risk_analytics',
                'priority': 'MEDIUM',
                'description': 'Pre-calculate risk metrics and volatility measures',
                'source_tables': [daily_table, 'market_data_daily'],
                'key_metrics': ['volatility_30d', 'beta', 'sharpe_ratio', 'max_drawdown'],
                'estimated_records': daily_schema['record_count'],
                'benefits': ['Risk dashboards', 'Portfolio optimization', 'Volatility analysis']
            })
        
        print(f"\n📊 IDENTIFIED OPPORTUNITIES:")
        for i, opp in enumerate(opportunities, 1):
            print(f"\n{i}. {opp['name']} ({opp['priority']} Priority)")
            print(f"   Description: {opp['description']}")
            print(f"   Source tables: {', '.join(opp['source_tables'])}")
            print(f"   Key metrics: {', '.join(opp['key_metrics'])}")
            print(f"   Estimated records: ~{opp['estimated_records']:,}")
            print(f"   Benefits: {', '.join(opp['benefits'])}")
    
    else:
        print(f"❌ Primary analytics table not available or has issues")
        print(f"   Need to ensure {daily_table} is populated with computed metrics")
    
    return opportunities

def check_companies_table():
    print(f"\n🏢 COMPANIES TABLE ANALYSIS (Required for Sector MVs)")
    print("="*60)
    
    supabase = get_supabase()
    
    try:
        companies = supabase.table('companies').select('*').limit(3).execute()
        count = supabase.table('companies').select('*', count='exact').execute()
        
        print(f"Records: {count.count}")
        
        if companies.data:
            columns = list(companies.data[0].keys())
            sample = companies.data[0]
            
            print(f"Columns: {len(columns)}")
            
            # Check for sector/industry data
            sector_cols = [col for col in columns if 'sector' in col.lower() or 'industry' in col.lower()]
            print(f"Sector columns: {sector_cols}")
            
            if sector_cols:
                # Get unique sectors
                all_companies = supabase.table('companies').select('ticker, ' + ', '.join(sector_cols)).execute()
                
                for sector_col in sector_cols:
                    unique_values = list(set([c.get(sector_col) for c in all_companies.data if c.get(sector_col)]))
                    print(f"  {sector_col}: {len(unique_values)} unique values")
                    print(f"    Examples: {', '.join(unique_values[:5])}")
                
                return True, sector_cols
            else:
                print("⚠️  No sector/industry columns found")
                return False, []
        
    except Exception as e:
        print(f"❌ Error accessing companies table: {e}")
        return False, []

def generate_implementation_plan(opportunities, has_sectors):
    print(f"\n🚀 MATERIALIZED VIEW IMPLEMENTATION PLAN")
    print("="*60)
    
    if not opportunities:
        print("❌ No opportunities identified - need to ensure computed analytics tables are available")
        return
    
    print("📋 RECOMMENDED IMPLEMENTATION ORDER:")
    
    # Filter and prioritize
    high_priority = [o for o in opportunities if o['priority'] == 'HIGH']
    medium_priority = [o for o in opportunities if o['priority'] == 'MEDIUM']
    
    phase = 1
    
    print(f"\n📅 PHASE {phase}: Foundation MVs")
    for opp in high_priority:
        # Skip sector MV if we don't have sector data
        if 'sector' in opp['name'] and not has_sectors:
            print(f"   ⚠️  {opp['name']}: Skipped (no sector data in companies table)")
            continue
            
        print(f"   ✅ {opp['name']}")
        print(f"      {opp['description']}")
        print(f"      Impact: {', '.join(opp['benefits'][:2])}")
        phase += 1
    
    if medium_priority:
        print(f"\n📅 PHASE {phase}: Performance Enhancement MVs")
        for opp in medium_priority:
            print(f"   ⚡ {opp['name']}")
            print(f"      {opp['description']}")
    
    print(f"\n🔧 IMPLEMENTATION APPROACH:")
    print("1. Start with highest-impact MV (likely mv_historical_trends)")
    print("2. Test performance improvement and measure storage usage")
    print("3. Add sector benchmarks if sector data is available")
    print("4. Expand to risk analytics based on actual usage patterns")
    print("5. Set up automated refresh schedules")
    
    print(f"\n⏰ REFRESH STRATEGY:")
    print("• Schedule: Daily at 4:00 AM (after analytics tables update)")
    print("• Use REFRESH MATERIALIZED VIEW CONCURRENTLY to avoid locks") 
    print("• Monitor refresh times and optimize if needed")
    print("• Start with weekly refreshes if daily proves too expensive")

def main():
    """Comprehensive analysis of computed metrics for MV implementation"""
    
    print("🎯 COMPUTED METRICS → MATERIALIZED VIEWS IMPLEMENTATION")
    print("="*70)
    print("Analyzing current computed metrics structure for MV opportunities")
    
    # Step 1: Analyze current computed tables
    schemas = analyze_computed_tables_detailed()
    
    # Step 2: Check supporting tables
    has_sectors, sector_cols = check_companies_table()
    
    # Step 3: Identify MV opportunities
    opportunities = identify_mv_opportunities(schemas)
    
    # Step 4: Generate implementation plan
    generate_implementation_plan(opportunities, has_sectors)
    
    print(f"\n✨ NEXT STEPS:")
    print("1. Review the analysis above")
    print("2. Choose the first MV to implement (recommend mv_historical_trends)")
    print("3. Create the MV SQL definition")
    print("4. Test performance improvements")
    print("5. Roll out additional MVs based on results")
    
    print(f"\n🎯 SUCCESS METRICS:")
    print("• Query time improvements (measure before/after)")
    print("• Storage usage (monitor growth)")
    print("• Refresh times (ensure they complete successfully)")
    print("• User experience (faster dashboards)")

if __name__ == "__main__":
    main()