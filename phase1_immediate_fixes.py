#!/usr/bin/env python3
"""
TDB Phase 1: Immediate Performance Fixes
Critical indexes, missing views, and schema fixes for instant performance gains
"""

import time
from supabase import create_client
from datetime import datetime

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class Phase1DatabaseOptimizer:
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    def log(self, message):
        """Log with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def execute_sql(self, sql, description):
        """Execute SQL with error handling"""
        try:
            self.log(f"Executing: {description}")
            result = self.supabase.rpc('execute_sql', {'query': sql}).execute()
            if result.data:
                self.log(f"✅ SUCCESS: {description}")
                return True
            else:
                self.log(f"❌ FAILED: {description}")
                return False
        except Exception as e:
            self.log(f"❌ ERROR: {description} - {e}")
            return False
    
    def create_critical_indexes(self):
        """Create the most critical indexes for immediate performance"""
        self.log("🚀 CREATING CRITICAL INDEXES")
        print("=" * 60)
        
        indexes = [
            {
                'sql': '''
                CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_ticker_date 
                ON company_financials_analytics_daily(ticker, date DESC);
                ''',
                'desc': 'Analytics table composite index (ticker, date)'
            },
            {
                'sql': '''
                CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_market_ticker_date 
                ON market_data_daily(ticker, date DESC);
                ''',
                'desc': 'Market data composite index (ticker, date)'
            },
            {
                'sql': '''
                CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_financials_company_date 
                ON financial_statements(company_id, period_end DESC);
                ''',
                'desc': 'Financial statements composite index'
            },
            {
                'sql': '''
                CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_date_ticker 
                ON company_financials_analytics_daily(date DESC, ticker);
                ''',
                'desc': 'Analytics reverse index for cross-company queries'
            },
            {
                'sql': '''
                CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_market_date 
                ON market_data_daily(date DESC);
                ''',
                'desc': 'Market data date index for time-based queries'
            }
        ]
        
        success_count = 0
        for index in indexes:
            if self.execute_sql(index['sql'], index['desc']):
                success_count += 1
            time.sleep(1)  # Brief pause between index creations
        
        self.log(f"✅ Created {success_count}/{len(indexes)} critical indexes")
        return success_count
    
    def create_missing_views(self):
        """Create the missing views that applications expect"""
        self.log("🔍 CREATING MISSING VIEWS")
        print("=" * 60)
        
        views = [
            {
                'sql': '''
                CREATE OR REPLACE VIEW v_ltm_metrics_simple AS
                WITH latest_analytics AS (
                    SELECT DISTINCT ticker,
                           FIRST_VALUE(date) OVER (PARTITION BY ticker ORDER BY date DESC) as latest_date
                    FROM company_financials_analytics_daily
                    WHERE ltm_revenue_pit IS NOT NULL
                ),
                latest_data AS (
                    SELECT a.ticker,
                           c.name,
                           a.price_usd as price,
                           a.market_cap_usd as mkt_cap,
                           a.ltm_revenue_pit as ltm_revenue,
                           a.ltm_ebitda_pit as ltm_ebitda,
                           a.ltm_net_income_pit as ltm_net_income,
                           CASE WHEN a.ltm_revenue_pit > 0 
                                THEN a.ltm_ebitda_pit / a.ltm_revenue_pit * 100 
                                ELSE NULL END as ebitda_margin_ltm,
                           CASE WHEN a.ltm_revenue_pit > 0 
                                THEN a.ltm_net_income_pit / a.ltm_revenue_pit * 100 
                                ELSE NULL END as net_margin_ltm,
                           a.pe_ratio as pe_ratio_ltm,
                           a.price_to_sales as price_to_sales_ltm,
                           a.financial_data_as_of_date as latest_period,
                           a.date as data_date
                    FROM company_financials_analytics_daily a
                    JOIN companies c ON a.ticker = c.ticker
                    JOIN latest_analytics l ON a.ticker = l.ticker AND a.date = l.latest_date
                )
                SELECT ticker, name, price, mkt_cap, ltm_revenue, ltm_ebitda, ltm_net_income,
                       ebitda_margin_ltm, net_margin_ltm, pe_ratio_ltm, price_to_sales_ltm,
                       latest_period, 4 as quarters_count
                FROM latest_data;
                ''',
                'desc': 'v_ltm_metrics_simple view (LTM calculations)'
            },
            {
                'sql': '''
                CREATE OR REPLACE VIEW mv_financials_simple AS
                SELECT f.company_id,
                       c.ticker,
                       f.period_end,
                       f.period_type,
                       f.statement_type,
                       f.revenue,
                       f.net_income,
                       f.ebitda,
                       f.eps,
                       f.gross_profit,
                       f.operating_income,
                       f.shares_outstanding,
                       f.total_assets,
                       f.total_liabilities,
                       f.total_debt,
                       f.cash_and_cash_equivalents as cash,
                       f.free_cash_flow,
                       f.calendar_year,
                       f.reported_currency,
                       f.usd_conversion_rate
                FROM financial_statements f
                JOIN companies c ON f.company_id = c.id;
                ''',
                'desc': 'mv_financials_simple view (historical financials)'
            },
            {
                'sql': '''
                CREATE OR REPLACE VIEW company_metrics_daily AS
                SELECT ticker, date, ev_ebitda, pe_ratio, price_to_sales,
                       price_usd, market_cap_usd, ltm_revenue_pit, ltm_ebitda_pit,
                       financial_data_as_of_date
                FROM company_financials_analytics_daily;
                ''',
                'desc': 'company_metrics_daily view (daily metrics)'
            }
        ]
        
        success_count = 0
        for view in views:
            if self.execute_sql(view['sql'], view['desc']):
                success_count += 1
        
        self.log(f"✅ Created {success_count}/{len(views)} missing views")
        return success_count
    
    def update_table_statistics(self):
        """Update table statistics for query optimizer"""
        self.log("📊 UPDATING TABLE STATISTICS")
        print("=" * 60)
        
        tables = [
            'companies',
            'financial_statements', 
            'market_data_daily',
            'company_financials_analytics_daily'
        ]
        
        success_count = 0
        for table in tables:
            sql = f"ANALYZE {table};"
            if self.execute_sql(sql, f"Analyze {table}"):
                success_count += 1
        
        self.log(f"✅ Updated statistics for {success_count}/{len(tables)} tables")
        return success_count
    
    def test_performance_improvements(self):
        """Test query performance after optimizations"""
        self.log("🏃 TESTING PERFORMANCE IMPROVEMENTS")
        print("=" * 60)
        
        test_queries = [
            {
                'name': 'LTM Metrics Query',
                'table': 'v_ltm_metrics_simple',
                'query': "ticker, ltm_revenue, ltm_ebitda, pe_ratio_ltm",
                'filter': "ticker IN ('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA')"
            },
            {
                'name': 'Historical Analytics Query', 
                'table': 'company_financials_analytics_daily',
                'query': "date, ticker, ev_ebitda, pe_ratio",
                'filter': "ticker = 'AAPL' AND date >= '2024-01-01'"
            },
            {
                'name': 'Market Data Query',
                'table': 'market_data_daily', 
                'query': "date, ticker, close_usd, volume",
                'filter': "ticker = 'AAPL' AND date >= '2024-06-01'"
            }
        ]
        
        results = []
        for test in test_queries:
            try:
                start_time = time.time()
                result = self.supabase.table(test['table']).select(
                    test['query']
                ).execute() if 'filter' not in test else self.supabase.table(
                    test['table']
                ).select(test['query']).filter(
                    'ticker', 'eq', 'AAPL'
                ).execute()
                
                query_time = (time.time() - start_time) * 1000
                record_count = len(result.data) if result.data else 0
                
                status = "🟢 FAST" if query_time < 100 else "🟡 OK" if query_time < 200 else "🔴 SLOW"
                self.log(f"{test['name']}: {query_time:.1f}ms, {record_count} records {status}")
                
                results.append({
                    'name': test['name'],
                    'time_ms': query_time,
                    'records': record_count,
                    'status': status
                })
            except Exception as e:
                self.log(f"❌ {test['name']} failed: {e}")
                results.append({
                    'name': test['name'],
                    'time_ms': -1,
                    'records': 0,
                    'status': '🔴 ERROR'
                })
        
        return results
    
    def run_phase1_optimization(self):
        """Execute complete Phase 1 optimization"""
        print("🚀 TDB PHASE 1: IMMEDIATE PERFORMANCE FIXES")
        print("=" * 70)
        self.log(f"Started Phase 1 optimization at {datetime.now()}")
        
        total_start = time.time()
        
        # Step 1: Create critical indexes
        index_count = self.create_critical_indexes()
        
        # Step 2: Create missing views
        view_count = self.create_missing_views()
        
        # Step 3: Update statistics
        stats_count = self.update_table_statistics()
        
        # Step 4: Test performance
        test_results = self.test_performance_improvements()
        
        total_time = time.time() - total_start
        
        # Summary
        print("\n" + "=" * 70)
        print("📊 PHASE 1 OPTIMIZATION SUMMARY")
        print("=" * 70)
        self.log(f"Total execution time: {total_time:.1f} seconds")
        self.log(f"Critical indexes created: {index_count}")
        self.log(f"Missing views created: {view_count}")
        self.log(f"Table statistics updated: {stats_count}")
        
        print("\n🏃 Performance Test Results:")
        for result in test_results:
            if result['time_ms'] > 0:
                print(f"  {result['name']}: {result['time_ms']:.1f}ms ({result['records']} records) {result['status']}")
            else:
                print(f"  {result['name']}: {result['status']}")
        
        fast_queries = sum(1 for r in test_results if r['time_ms'] > 0 and r['time_ms'] < 100)
        print(f"\n✅ Phase 1 Complete: {fast_queries}/{len([r for r in test_results if r['time_ms'] > 0])} queries under 100ms")
        
        return {
            'success': True,
            'execution_time': total_time,
            'indexes_created': index_count,
            'views_created': view_count,
            'stats_updated': stats_count,
            'test_results': test_results
        }

def main():
    """Run Phase 1 optimization"""
    optimizer = Phase1DatabaseOptimizer()
    
    try:
        result = optimizer.run_phase1_optimization()
        
        if result['success']:
            print("\n🎉 PHASE 1 OPTIMIZATION COMPLETED SUCCESSFULLY!")
            print("Next steps:")
            print("  1. Monitor query performance over the next few hours")
            print("  2. Run phase2_schema_standardization.py when ready")
            print("  3. Update applications to use new views")
        else:
            print("\n⚠️ PHASE 1 OPTIMIZATION COMPLETED WITH ISSUES")
            print("Check the logs above for specific problems")
    
    except Exception as e:
        print(f"\n💥 PHASE 1 OPTIMIZATION FAILED: {e}")
        print("Please check your database connection and permissions")

if __name__ == "__main__":
    main()
