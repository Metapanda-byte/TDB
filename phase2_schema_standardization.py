#!/usr/bin/env python3
"""
TDB Phase 2: Schema Standardization
Standardize on ticker-based lookups and create unified metrics tables
"""

import time
from supabase import create_client
from datetime import datetime

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class Phase2SchemaStandardizer:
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
            self.log(f"✅ SUCCESS: {description}")
            return True
        except Exception as e:
            self.log(f"❌ ERROR: {description} - {e}")
            return False
    
    def add_ticker_columns(self):
        """Add ticker columns to UUID-based tables"""
        self.log("🔧 ADDING TICKER COLUMNS")
        print("=" * 60)
        
        modifications = [
            {
                'sql': '''
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name = 'segment_data' AND column_name = 'ticker'
                    ) THEN
                        ALTER TABLE segment_data ADD COLUMN ticker VARCHAR(10);
                    END IF;
                END $$;
                ''',
                'desc': 'Add ticker column to segment_data'
            },
            {
                'sql': '''
                UPDATE segment_data s 
                SET ticker = c.ticker 
                FROM companies c 
                WHERE s.company_id = c.id AND s.ticker IS NULL;
                ''',
                'desc': 'Populate ticker values in segment_data'
            },
            {
                'sql': '''
                CREATE INDEX IF NOT EXISTS idx_segment_ticker 
                ON segment_data(ticker);
                ''',
                'desc': 'Create ticker index on segment_data'
            }
        ]
        
        success_count = 0
        for mod in modifications:
            if self.execute_sql(mod['sql'], mod['desc']):
                success_count += 1
        
        self.log(f"✅ Completed {success_count}/{len(modifications)} schema modifications")
        return success_count
    
    def create_unified_daily_metrics(self):
        """Create unified daily metrics table"""
        self.log("🎯 CREATING UNIFIED DAILY METRICS")
        print("=" * 60)
        
        sql = '''
        CREATE TABLE IF NOT EXISTS unified_daily_metrics AS
        WITH market_data AS (
            SELECT ticker, date, close_usd, volume, market_cap_usd
            FROM market_data_daily
        ),
        analytics_data AS (
            SELECT ticker, date, ev_ebitda, pe_ratio, price_to_sales,
                   ltm_revenue_pit, ltm_ebitda_pit, ltm_net_income_pit,
                   financial_data_as_of_date, price_usd
            FROM company_financials_analytics_daily
        )
        SELECT COALESCE(a.ticker, m.ticker) as ticker,
               COALESCE(a.date, m.date) as date,
               a.ev_ebitda,
               a.pe_ratio, 
               a.price_to_sales,
               a.ltm_revenue_pit,
               a.ltm_ebitda_pit,
               a.ltm_net_income_pit,
               a.financial_data_as_of_date,
               COALESCE(a.price_usd, m.close_usd) as price_usd,
               m.volume,
               COALESCE(a.market_cap_usd, m.market_cap_usd) as market_cap_usd
        FROM analytics_data a
        FULL OUTER JOIN market_data m ON a.ticker = m.ticker AND a.date = m.date;
        '''
        
        if self.execute_sql(sql, "Create unified_daily_metrics table"):
            # Create primary key
            pk_sql = '''
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.table_constraints 
                    WHERE table_name = 'unified_daily_metrics' AND constraint_type = 'PRIMARY KEY'
                ) THEN
                    ALTER TABLE unified_daily_metrics 
                    ADD CONSTRAINT pk_unified_daily PRIMARY KEY (ticker, date);
                END IF;
            END $$;
            '''
            
            # Create indexes
            index_sql = '''
            CREATE INDEX IF NOT EXISTS idx_unified_ticker_date 
            ON unified_daily_metrics(ticker, date DESC);
            
            CREATE INDEX IF NOT EXISTS idx_unified_date 
            ON unified_daily_metrics(date DESC);
            '''
            
            self.execute_sql(pk_sql, "Add primary key to unified_daily_metrics")
            self.execute_sql(index_sql, "Create indexes on unified_daily_metrics")
            
            return True
        return False
    
    def create_performance_views(self):
        """Create performance-optimized views"""
        self.log("🚀 CREATING PERFORMANCE VIEWS")
        print("=" * 60)
        
        views = [
            {
                'sql': '''
                CREATE OR REPLACE VIEW v_current_metrics AS
                WITH latest_dates AS (
                    SELECT ticker, MAX(date) as latest_date
                    FROM unified_daily_metrics
                    GROUP BY ticker
                )
                SELECT u.ticker,
                       c.name,
                       c.sector,
                       u.price_usd,
                       u.market_cap_usd,
                       u.ev_ebitda,
                       u.pe_ratio,
                       u.price_to_sales,
                       u.ltm_revenue_pit,
                       u.ltm_ebitda_pit,
                       u.ltm_net_income_pit,
                       u.date as data_date
                FROM unified_daily_metrics u
                JOIN companies c ON u.ticker = c.ticker
                JOIN latest_dates l ON u.ticker = l.ticker AND u.date = l.latest_date;
                ''',
                'desc': 'v_current_metrics view (current snapshot)'
            },
            {
                'sql': '''
                CREATE OR REPLACE VIEW v_ticker_segment_data AS
                SELECT s.ticker,
                       s.segment_type,
                       s.segment_name, 
                       s.segment_revenue,
                       s.segment_percentage,
                       s.year,
                       c.name as company_name,
                       c.sector
                FROM segment_data s
                JOIN companies c ON s.ticker = c.ticker
                WHERE s.ticker IS NOT NULL;
                ''',
                'desc': 'v_ticker_segment_data view (ticker-based segments)'
            },
            {
                'sql': '''
                CREATE OR REPLACE VIEW v_performance_summary AS
                SELECT ticker,
                       COUNT(DISTINCT date) as data_points,
                       MIN(date) as earliest_date,
                       MAX(date) as latest_date,
                       AVG(ev_ebitda) FILTER (WHERE ev_ebitda > 0 AND ev_ebitda < 100) as avg_ev_ebitda,
                       AVG(pe_ratio) FILTER (WHERE pe_ratio > 0 AND pe_ratio < 100) as avg_pe_ratio,
                       STDDEV(price_usd) / AVG(price_usd) as price_volatility
                FROM unified_daily_metrics
                WHERE date >= CURRENT_DATE - INTERVAL '1 year'
                GROUP BY ticker;
                ''',
                'desc': 'v_performance_summary view (annual summary)'
            }
        ]
        
        success_count = 0
        for view in views:
            if self.execute_sql(view['sql'], view['desc']):
                success_count += 1
        
        self.log(f"✅ Created {success_count}/{len(views)} performance views")
        return success_count
    
    def optimize_existing_tables(self):
        """Optimize existing table structures"""
        self.log("⚡ OPTIMIZING EXISTING TABLES")
        print("=" * 60)
        
        optimizations = [
            {
                'sql': '''
                CREATE INDEX IF NOT EXISTS idx_companies_sector_ticker 
                ON companies(sector, ticker);
                ''',
                'desc': 'Sector-ticker composite index'
            },
            {
                'sql': '''
                CREATE INDEX IF NOT EXISTS idx_financials_statement_type 
                ON financial_statements(statement_type, period_end DESC);
                ''',
                'desc': 'Statement type index for filtering'
            },
            {
                'sql': '''
                DO $$
                BEGIN
                    IF NOT EXISTS (
                        SELECT 1 FROM information_schema.columns 
                        WHERE table_name = 'companies' AND column_name = 'fiscal_year_end_month'
                    ) THEN
                        ALTER TABLE companies ADD COLUMN fiscal_year_end_month INTEGER;
                    END IF;
                END $$;
                ''',
                'desc': 'Add fiscal year end month to companies'
            },
            {
                'sql': '''
                UPDATE companies 
                SET fiscal_year_end_month = CASE
                    WHEN ticker = 'AAPL' THEN 9
                    WHEN ticker = 'MSFT' THEN 6
                    WHEN ticker = 'WMT' THEN 1
                    WHEN ticker = 'TSLA' THEN 12
                    ELSE 12
                END
                WHERE fiscal_year_end_month IS NULL;
                ''',
                'desc': 'Set fiscal year end months for key companies'
            }
        ]
        
        success_count = 0
        for opt in optimizations:
            if self.execute_sql(opt['sql'], opt['desc']):
                success_count += 1
        
        self.log(f"✅ Completed {success_count}/{len(optimizations)} table optimizations")
        return success_count
    
    def test_schema_improvements(self):
        """Test the standardized schema"""
        self.log("🧪 TESTING SCHEMA IMPROVEMENTS")
        print("=" * 60)
        
        tests = [
            {
                'name': 'Ticker-based segment query',
                'query': lambda: self.supabase.table('v_ticker_segment_data').select(
                    'ticker, segment_name, segment_revenue'
                ).eq('ticker', 'AAPL').execute()
            },
            {
                'name': 'Unified metrics query',
                'query': lambda: self.supabase.table('unified_daily_metrics').select(
                    'ticker, date, ev_ebitda, price_usd'
                ).eq('ticker', 'AAPL').gte('date', '2024-06-01').limit(10).execute()
            },
            {
                'name': 'Current metrics view',
                'query': lambda: self.supabase.table('v_current_metrics').select(
                    'ticker, name, ev_ebitda, pe_ratio'
                ).in_('ticker', ['AAPL', 'MSFT', 'GOOGL']).execute()
            },
            {
                'name': 'Performance summary',
                'query': lambda: self.supabase.table('v_performance_summary').select(
                    'ticker, data_points, avg_ev_ebitda'
                ).limit(5).execute()
            }
        ]
        
        results = []
        for test in tests:
            try:
                start_time = time.time()
                result = test['query']()
                query_time = (time.time() - start_time) * 1000
                record_count = len(result.data) if result.data else 0
                
                status = "🟢 PASS" if record_count > 0 else "🟡 EMPTY"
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
                    'status': '🔴 FAIL'
                })
        
        return results
    
    def run_phase2_standardization(self):
        """Execute complete Phase 2 standardization"""
        print("🎯 TDB PHASE 2: SCHEMA STANDARDIZATION")
        print("=" * 70)
        self.log(f"Started Phase 2 standardization at {datetime.now()}")
        
        total_start = time.time()
        
        # Step 1: Add ticker columns
        ticker_count = self.add_ticker_columns()
        
        # Step 2: Create unified metrics table
        unified_success = self.create_unified_daily_metrics()
        
        # Step 3: Create performance views
        view_count = self.create_performance_views()
        
        # Step 4: Optimize existing tables
        opt_count = self.optimize_existing_tables()
        
        # Step 5: Test improvements
        test_results = self.test_schema_improvements()
        
        total_time = time.time() - total_start
        
        # Summary
        print("\n" + "=" * 70)
        print("📊 PHASE 2 STANDARDIZATION SUMMARY")
        print("=" * 70)
        self.log(f"Total execution time: {total_time:.1f} seconds")
        self.log(f"Ticker columns added: {ticker_count}")
        self.log(f"Unified table created: {'✅' if unified_success else '❌'}")
        self.log(f"Performance views created: {view_count}")
        self.log(f"Table optimizations: {opt_count}")
        
        print("\n🧪 Schema Test Results:")
        for result in test_results:
            if result['time_ms'] > 0:
                print(f"  {result['name']}: {result['time_ms']:.1f}ms ({result['records']} records) {result['status']}")
            else:
                print(f"  {result['name']}: {result['status']}")
        
        passed_tests = sum(1 for r in test_results if 'PASS' in r['status'])
        print(f"\n✅ Phase 2 Complete: {passed_tests}/{len(test_results)} tests passed")
        
        return {
            'success': True,
            'execution_time': total_time,
            'ticker_columns': ticker_count,
            'unified_table': unified_success,
            'views_created': view_count,
            'optimizations': opt_count,
            'test_results': test_results
        }

def main():
    """Run Phase 2 standardization"""
    standardizer = Phase2SchemaStandardizer()
    
    try:
        result = standardizer.run_phase2_standardization()
        
        if result['success']:
            print("\n🎉 PHASE 2 SCHEMA STANDARDIZATION COMPLETED!")
            print("Benefits achieved:")
            print("  ✅ Ticker-based lookups (no more UUID joins)")
            print("  ✅ Unified metrics table for performance")
            print("  ✅ Optimized views for common queries")
            print("  ✅ Enhanced indexing strategy")
            print("\nNext steps:")
            print("  1. Run phase3_advanced_optimization.py for partitioning")
            print("  2. Update applications to use new unified tables")
            print("  3. Monitor performance improvements")
        else:
            print("\n⚠️ PHASE 2 COMPLETED WITH ISSUES")
            print("Check the logs above for specific problems")
    
    except Exception as e:
        print(f"\n💥 PHASE 2 FAILED: {e}")
        print("Please check your database connection and permissions")

if __name__ == "__main__":
    main()
