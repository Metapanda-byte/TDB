#!/usr/bin/env python3
"""
Phase 1 Performance Test
Run this AFTER executing phase1_immediate_fixes.sql to validate improvements
"""

import time
from supabase import create_client
from datetime import datetime

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class Phase1PerformanceTester:
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    def log(self, message):
        """Log with timestamp"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] {message}")
    
    def test_query_performance(self, name, table, query, filters=None):
        """Test query performance and return results"""
        try:
            start_time = time.time()
            
            # Build query
            query_obj = self.supabase.table(table).select(query)
            if filters:
                for key, value in filters.items():
                    if isinstance(value, list):
                        query_obj = query_obj.in_(key, value)
                    else:
                        query_obj = query_obj.eq(key, value)
            
            result = query_obj.execute()
            query_time = (time.time() - start_time) * 1000
            record_count = len(result.data) if result.data else 0
            
            # Performance assessment
            if query_time < 50:
                status = "🟢 EXCELLENT"
            elif query_time < 100:
                status = "✅ GOOD"
            elif query_time < 200:
                status = "🟡 OK"
            else:
                status = "🔴 SLOW"
            
            self.log(f"{name}: {query_time:.1f}ms, {record_count} records {status}")
            
            return {
                'name': name,
                'time_ms': query_time,
                'records': record_count,
                'status': status,
                'success': True
            }
            
        except Exception as e:
            self.log(f"❌ {name} failed: {e}")
            return {
                'name': name,
                'time_ms': -1,
                'records': 0,
                'status': '🔴 ERROR',
                'success': False,
                'error': str(e)
            }
    
    def test_new_views(self):
        """Test the newly created views"""
        self.log("🔍 TESTING NEW VIEWS")
        print("=" * 60)
        
        view_tests = [
            {
                'name': 'v_ltm_metrics_simple View',
                'table': 'v_ltm_metrics_simple',
                'query': 'ticker, name, ltm_revenue, ltm_ebitda, pe_ratio_ltm',
                'filters': {'ticker': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']}
            },
            {
                'name': 'mv_financials_simple View',
                'table': 'mv_financials_simple',
                'query': 'ticker, period_end, revenue, ebitda, statement_type',
                'filters': {'ticker': 'AAPL', 'statement_type': 'income'}
            },
            {
                'name': 'company_metrics_daily View',
                'table': 'company_metrics_daily',
                'query': 'ticker, date, ev_ebitda, pe_ratio, price_usd',
                'filters': {'ticker': 'AAPL'}
            }
        ]
        
        results = []
        for test in view_tests:
            result = self.test_query_performance(
                test['name'], test['table'], test['query'], test.get('filters')
            )
            results.append(result)
        
        return results
    
    def test_indexed_queries(self):
        """Test queries that should benefit from new indexes"""
        self.log("⚡ TESTING INDEXED QUERY PERFORMANCE")
        print("=" * 60)
        
        index_tests = [
            {
                'name': 'Analytics Ticker+Date Lookup',
                'table': 'company_financials_analytics_daily',
                'query': 'ticker, date, ev_ebitda, pe_ratio',
                'filters': {'ticker': 'AAPL'}
            },
            {
                'name': 'Market Data Ticker+Date Lookup',
                'table': 'market_data_daily',
                'query': 'ticker, date, close_usd, volume',
                'filters': {'ticker': 'AAPL'}
            },
            {
                'name': 'Cross-Company Date Query',
                'table': 'company_financials_analytics_daily',
                'query': 'ticker, date, ev_ebitda',
                'filters': {'ticker': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META']}
            },
            {
                'name': 'Financial Statements by Company',
                'table': 'financial_statements',
                'query': 'period_end, revenue, ebitda, statement_type',
                'filters': None  # Will get first 1000 records
            }
        ]
        
        results = []
        for test in index_tests:
            result = self.test_query_performance(
                test['name'], test['table'], test['query'], test.get('filters')
            )
            results.append(result)
        
        return results
    
    def test_application_queries(self):
        """Test typical application queries"""
        self.log("📱 TESTING APPLICATION QUERY PATTERNS")
        print("=" * 60)
        
        app_tests = [
            {
                'name': 'Dashboard LTM Metrics',
                'table': 'v_ltm_metrics_simple',
                'query': 'ticker, name, ltm_revenue, ltm_ebitda, pe_ratio_ltm, ebitda_margin_ltm',
                'filters': None  # Top companies
            },
            {
                'name': 'Historical Chart Data',
                'table': 'company_financials_analytics_daily',
                'query': 'date, ev_ebitda, pe_ratio, price_usd',
                'filters': {'ticker': 'AAPL'}
            },
            {
                'name': 'Peer Comparison Data',
                'table': 'v_ltm_metrics_simple',
                'query': 'ticker, name, ltm_revenue, ltm_ebitda, pe_ratio_ltm',
                'filters': {'ticker': ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'TSLA']}
            }
        ]
        
        results = []
        for test in app_tests:
            result = self.test_query_performance(
                test['name'], test['table'], test['query'], test.get('filters')
            )
            results.append(result)
        
        return results
    
    def run_complete_performance_test(self):
        """Run all performance tests"""
        print("🚀 PHASE 1 PERFORMANCE VALIDATION")
        print("=" * 70)
        self.log(f"Started performance testing at {datetime.now()}")
        
        all_results = []
        
        # Test 1: New views
        view_results = self.test_new_views()
        all_results.extend(view_results)
        
        print()  # Add spacing
        
        # Test 2: Indexed queries
        index_results = self.test_indexed_queries()
        all_results.extend(index_results)
        
        print()  # Add spacing
        
        # Test 3: Application queries
        app_results = self.test_application_queries()
        all_results.extend(app_results)
        
        # Summary
        print("\n" + "=" * 70)
        print("📊 PHASE 1 PERFORMANCE SUMMARY")
        print("=" * 70)
        
        successful_tests = [r for r in all_results if r['success']]
        failed_tests = [r for r in all_results if not r['success']]
        
        if successful_tests:
            fast_queries = [r for r in successful_tests if r['time_ms'] < 100]
            avg_time = sum(r['time_ms'] for r in successful_tests) / len(successful_tests)
            total_records = sum(r['records'] for r in successful_tests)
            
            print(f"✅ Successful tests: {len(successful_tests)}/{len(all_results)}")
            print(f"⚡ Fast queries (<100ms): {len(fast_queries)}/{len(successful_tests)}")
            print(f"📊 Average query time: {avg_time:.1f}ms")
            print(f"📈 Total records retrieved: {total_records:,}")
        
        if failed_tests:
            print(f"\n❌ Failed tests: {len(failed_tests)}")
            for test in failed_tests:
                print(f"  - {test['name']}: {test.get('error', 'Unknown error')}")
        
        # Performance assessment
        success_rate = len(successful_tests) / len(all_results) * 100
        if success_rate >= 90 and len(fast_queries) >= len(successful_tests) * 0.8:
            overall_status = "🎉 EXCELLENT"
        elif success_rate >= 80 and len(fast_queries) >= len(successful_tests) * 0.6:
            overall_status = "✅ GOOD"
        elif success_rate >= 70:
            overall_status = "🟡 NEEDS IMPROVEMENT"
        else:
            overall_status = "🔴 ISSUES DETECTED"
        
        print(f"\n🎯 Overall Performance: {overall_status}")
        
        if overall_status in ["🎉 EXCELLENT", "✅ GOOD"]:
            print("\n✅ Phase 1 optimization successful!")
            print("Ready to proceed with Phase 2 schema standardization.")
        else:
            print("\n⚠️ Some issues detected. Review failed tests above.")
            print("You may want to re-run the SQL script or check for errors.")
        
        return {
            'total_tests': len(all_results),
            'successful_tests': len(successful_tests),
            'fast_queries': len(fast_queries) if successful_tests else 0,
            'average_time': avg_time if successful_tests else 0,
            'overall_status': overall_status,
            'results': all_results
        }

def main():
    """Run Phase 1 performance testing"""
    tester = Phase1PerformanceTester()
    
    try:
        results = tester.run_complete_performance_test()
        
        print("\n" + "=" * 70)
        print("📋 NEXT STEPS")
        print("=" * 70)
        
        if results['overall_status'] in ["🎉 EXCELLENT", "✅ GOOD"]:
            print("1. ✅ Phase 1 completed successfully!")
            print("2. 🎯 Test your web application - it should be faster")
            print("3. 🚀 When ready, run Phase 2:")
            print("   python3 phase2_schema_standardization.py")
        else:
            print("1. ⚠️ Review and fix any failed tests")
            print("2. 🔄 Re-run the SQL script if needed")
            print("3. 🧪 Run this test again to verify fixes")
    
    except Exception as e:
        print(f"\n💥 PERFORMANCE TEST FAILED: {e}")
        print("Please check your database connection and ensure Phase 1 SQL was executed.")

if __name__ == "__main__":
    main()
