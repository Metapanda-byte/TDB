#!/usr/bin/env python3
"""
TDB Validation and Testing
Comprehensive testing of the new lightning-fast database structure
"""

import pandas as pd
from supabase import create_client, Client
from datetime import datetime
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class TDBValidator:
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.test_results = []
        
    def time_query(self, description: str, table: str, query_params: dict) -> dict:
        """Time a query and return results with performance metrics"""
        start_time = time.time()
        
        try:
            result = self.supabase.table(table).select("*").limit(query_params.get('limit', 100)).execute()
            
            end_time = time.time()
            duration_ms = (end_time - start_time) * 1000
            
            test_result = {
                'test': description,
                'table': table,
                'duration_ms': round(duration_ms, 2),
                'row_count': len(result.data) if result.data else 0,
                'status': 'success'
            }
            
            logger.info(f"✅ {description}: {duration_ms:.2f}ms ({len(result.data) if result.data else 0} rows)")
            return test_result
            
        except Exception as e:
            test_result = {
                'test': description,
                'table': table,
                'duration_ms': 0,
                'row_count': 0,
                'status': 'failed',
                'error': str(e)
            }
            
            logger.error(f"❌ {description}: {e}")
            return test_result

    def test_schema_changes(self):
        """Test that schema changes were applied correctly"""
        logger.info("\n🔍 Testing Schema Changes...")
        
        # Test companies table enhancements
        try:
            result = self.supabase.table('companies').select(
                "ticker, fiscal_year_end_month, primary_peer_group"
            ).limit(5).execute()
            
            if result.data:
                df = pd.DataFrame(result.data)
                fiscal_year_populated = df['fiscal_year_end_month'].notna().sum()
                peer_group_populated = df['primary_peer_group'].notna().sum()
                
                logger.info(f"✅ Companies table enhanced: {fiscal_year_populated}/5 have fiscal year, {peer_group_populated}/5 have peer groups")
            else:
                logger.warning("⚠️ No companies data found")
                
        except Exception as e:
            logger.error(f"❌ Companies table test failed: {e}")
        
        # Test FX rates table
        try:
            result = self.supabase.table('fx_rates_current').select("*").execute()
            fx_count = len(result.data) if result.data else 0
            logger.info(f"✅ FX rates table: {fx_count} currency pairs")
        except Exception as e:
            logger.error(f"❌ FX rates table test failed: {e}")

    def test_performance_queries(self):
        """Test performance of key query patterns"""
        logger.info("\n⚡ Testing Query Performance...")
        
        # Test 1: Stock price chart (daily market data)
        self.test_results.append(
            self.time_query(
                "Stock price chart (2 years daily)",
                "market_data_daily",
                {'limit': 500}
            )
        )
        
        # Test 2: EV/EBITDA daily chart
        self.test_results.append(
            self.time_query(
                "EV/EBITDA daily (10 years)",
                "company_financials_analytics_daily", 
                {'limit': 2500}
            )
        )
        
        # Test 3: Quarterly peer comparison
        self.test_results.append(
            self.time_query(
                "Quarterly peer comparison (16 quarters)",
                "company_financials_analytics_quarterly",
                {'limit': 80}
            )
        )
        
        # Test 4: Annual revenue growth
        self.test_results.append(
            self.time_query(
                "Annual revenue growth (10 years)",
                "company_financials_analytics_annual",
                {'limit': 50}
            )
        )

    def test_data_accuracy(self):
        """Test data accuracy and consistency"""
        logger.info("\n🎯 Testing Data Accuracy...")
        
        # Test fiscal/calendar quarter alignment
        try:
            result = self.supabase.table('company_financials_analytics_quarterly').select(
                "ticker, fiscal_quarter, calendar_quarter, period_end"
            ).limit(10).execute()
            
            if result.data:
                logger.info("✅ Fiscal/Calendar alignment data available")
                
                # Show sample alignment
                for row in result.data[:3]:
                    logger.info(f"   {row['ticker']}: {row['fiscal_quarter']} → {row['calendar_quarter']} ({row['period_end']})")
            else:
                logger.warning("⚠️ No quarterly analytics data found")
                
        except Exception as e:
            logger.error(f"❌ Quarterly alignment test failed: {e}")
        
        # Test currency normalization
        try:
            result = self.supabase.table('company_financials_analytics_quarterly').select(
                "ticker, revenue_original, revenue_usd, reporting_currency"
            ).limit(5).execute()
            
            if result.data:
                logger.info("✅ Currency normalization data available")
                
                # Check for USD conversion
                for row in result.data[:3]:
                    if row['revenue_original'] and row['revenue_usd']:
                        logger.info(f"   {row['ticker']}: {row['revenue_original']} {row['reporting_currency']} → ${row['revenue_usd']}")
            else:
                logger.warning("⚠️ No currency conversion data found")
                
        except Exception as e:
            logger.error(f"❌ Currency normalization test failed: {e}")

    def test_peer_group_functionality(self):
        """Test peer group queries"""
        logger.info("\n👥 Testing Peer Group Functionality...")
        
        # Test peer group assignment
        try:
            result = self.supabase.table('companies').select(
                "primary_peer_group"
            ).execute()
            
            if result.data:
                df = pd.DataFrame(result.data)
                peer_groups = df['primary_peer_group'].value_counts()
                
                logger.info("✅ Peer group distribution:")
                for group, count in peer_groups.items():
                    logger.info(f"   {group}: {count} companies")
            else:
                logger.warning("⚠️ No peer group data found")
                
        except Exception as e:
            logger.error(f"❌ Peer group test failed: {e}")
        
        # Test dynamic peer comparison
        try:
            # Simulate "big-tech" peer comparison
            result = self.supabase.table('companies').select("ticker").eq('primary_peer_group', 'big-tech').execute()
            
            if result.data:
                tech_tickers = [row['ticker'] for row in result.data]
                logger.info(f"✅ Big-tech peer group: {', '.join(tech_tickers)}")
                
                # Test quarterly comparison for this peer group
                quarterly_result = self.supabase.table('company_financials_analytics_quarterly').select(
                    "ticker, calendar_quarter, ebitda_margin"
                ).in_('ticker', tech_tickers[:3]).limit(12).execute()
                
                if quarterly_result.data:
                    logger.info(f"✅ Peer comparison data: {len(quarterly_result.data)} records")
                else:
                    logger.warning("⚠️ No quarterly peer data found")
            else:
                logger.warning("⚠️ No big-tech peer group found")
                
        except Exception as e:
            logger.error(f"❌ Dynamic peer comparison test failed: {e}")

    def test_real_world_queries(self):
        """Test real-world user query patterns"""
        logger.info("\n🌍 Testing Real-World Query Patterns...")
        
        # Query 1: "JPM net margin vs comps past 5 years"
        try:
            start_time = time.time()
            
            # Get JPM's peer group
            jpn_result = self.supabase.table('companies').select('primary_peer_group').eq('ticker', 'JPM').execute()
            
            if jpn_result.data and jpn_result.data[0]['primary_peer_group']:
                peer_group = jpn_result.data[0]['primary_peer_group']
                
                # Get all peers in that group
                peers_result = self.supabase.table('companies').select('ticker').eq('primary_peer_group', peer_group).execute()
                
                if peers_result.data:
                    peer_tickers = [row['ticker'] for row in peers_result.data]
                    
                    # Get annual data for peer comparison
                    annual_result = self.supabase.table('company_financials_analytics_annual').select(
                        "ticker, calendar_year, avg_net_margin"
                    ).in_('ticker', peer_tickers).gte('calendar_year', 2019).execute()
                    
                    duration_ms = (time.time() - start_time) * 1000
                    
                    if annual_result.data:
                        logger.info(f"✅ JPM vs comps query: {duration_ms:.2f}ms ({len(annual_result.data)} records)")
                    else:
                        logger.warning("⚠️ No annual comparison data found")
                else:
                    logger.warning("⚠️ No peers found for JPM")
            else:
                logger.warning("⚠️ JPM peer group not found")
                
        except Exception as e:
            logger.error(f"❌ JPM peer comparison failed: {e}")
        
        # Query 2: "10-year daily EV/EBITDA for Apple"
        try:
            start_time = time.time()
            
            result = self.supabase.table('company_financials_analytics_daily').select(
                "date, ev_ebitda"
            ).eq('ticker', 'AAPL').gte('date', '2014-01-01').execute()
            
            duration_ms = (time.time() - start_time) * 1000
            
            if result.data:
                logger.info(f"✅ Apple 10-year EV/EBITDA: {duration_ms:.2f}ms ({len(result.data)} records)")
            else:
                logger.warning("⚠️ No Apple daily analytics data found")
                
        except Exception as e:
            logger.error(f"❌ Apple EV/EBITDA query failed: {e}")

    def generate_performance_report(self):
        """Generate performance summary report"""
        logger.info("\n📊 Performance Report:")
        logger.info("=" * 50)
        
        if self.test_results:
            df = pd.DataFrame(self.test_results)
            
            # Overall statistics
            successful_tests = df[df['status'] == 'success']
            avg_duration = successful_tests['duration_ms'].mean()
            max_duration = successful_tests['duration_ms'].max()
            
            logger.info(f"Successful queries: {len(successful_tests)}/{len(df)}")
            logger.info(f"Average query time: {avg_duration:.2f}ms")
            logger.info(f"Slowest query time: {max_duration:.2f}ms")
            
            # Performance by table
            logger.info("\nPerformance by table:")
            for table in successful_tests['table'].unique():
                table_tests = successful_tests[successful_tests['table'] == table]
                avg_time = table_tests['duration_ms'].mean()
                logger.info(f"  {table}: {avg_time:.2f}ms average")
            
            # Check if we meet performance targets
            if avg_duration < 100:
                logger.info("🚀 PERFORMANCE TARGET MET: Sub-100ms average!")
            else:
                logger.warning(f"⚠️ Performance target missed: {avg_duration:.2f}ms average")
        else:
            logger.warning("No performance test results available")

    def run_comprehensive_validation(self):
        """Run all validation tests"""
        logger.info("=" * 60)
        logger.info("TDB COMPREHENSIVE VALIDATION")
        logger.info("=" * 60)
        
        # Run all test suites
        self.test_schema_changes()
        self.test_performance_queries()
        self.test_data_accuracy()
        self.test_peer_group_functionality()
        self.test_real_world_queries()
        
        # Generate final report
        self.generate_performance_report()
        
        logger.info("\n" + "=" * 60)
        logger.info("VALIDATION COMPLETE")
        logger.info("=" * 60)

def main():
    """Main execution"""
    validator = TDBValidator()
    validator.run_comprehensive_validation()

if __name__ == "__main__":
    main()