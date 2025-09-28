#!/usr/bin/env python3
"""
Comprehensive Database Test Suite
Test random companies, various metrics, timeframes, and query performance
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime, timedelta
import random
import time
import json

class ComprehensiveDatabaseTester:
    def __init__(self):
        self.supabase = get_supabase()
        self.test_results = {}
        
    def get_random_companies(self, count=10):
        """Get random companies for testing"""
        companies = self.supabase.table('companies').select('id, ticker, name').execute()
        return random.sample(companies.data, min(count, len(companies.data)))
    
    def test_basic_company_data(self, company):
        """Test basic company data retrieval"""
        ticker = company['ticker']
        print(f"\n🔍 Testing {ticker} ({company['name']})")
        
        # Test 1: Company info
        start_time = time.time()
        company_data = self.supabase.table('companies').select('*').eq('ticker', ticker).execute()
        query_time = time.time() - start_time
        
        print(f"  ✅ Company data: {len(company_data.data)} records in {query_time:.3f}s")
        
        # Test 2: Market data
        start_time = time.time()
        market_data = self.supabase.table('market_data_daily').select('*').eq('ticker', ticker).limit(10).execute()
        query_time = time.time() - start_time
        
        print(f"  📈 Market data: {len(market_data.data)} records in {query_time:.3f}s")
        
        # Test 3: Financial statements
        start_time = time.time()
        financials = self.supabase.table('financial_statements').select('*').eq('company_id', company['id']).limit(5).execute()
        query_time = time.time() - start_time
        
        print(f"  💰 Financials: {len(financials.data)} records in {query_time:.3f}s")
        
        # Test 4: Analytics
        start_time = time.time()
        analytics = self.supabase.table('company_financials_analytics_daily').select('*').eq('ticker', ticker).limit(10).execute()
        query_time = time.time() - start_time
        
        print(f"  📊 Analytics: {len(analytics.data)} records in {query_time:.3f}s")
        
        return {
            'company': len(company_data.data),
            'market': len(market_data.data),
            'financials': len(financials.data),
            'analytics': len(analytics.data)
        }
    
    def test_metrics_calculations(self, company):
        """Test various financial metrics calculations"""
        ticker = company['ticker']
        print(f"\n🧮 Testing Metrics for {ticker}")
        
        # Test 1: EV/EBITDA calculation
        start_time = time.time()
        ev_ebitda_query = f"""
        SELECT 
            ticker,
            date,
            ev_ebitda,
            enterprise_value,
            ltm_ebitda_pit
        FROM company_financials_analytics_daily 
        WHERE ticker = '{ticker}' 
        AND ev_ebitda IS NOT NULL 
        ORDER BY date DESC 
        LIMIT 5
        """
        
        result = self.supabase.rpc('exec_sql', {'query': ev_ebitda_query}).execute()
        query_time = time.time() - start_time
        
        if result.data:
            print(f"  ✅ EV/EBITDA: {len(result.data)} records in {query_time:.3f}s")
            for record in result.data[:3]:
                print(f"    {record['date']}: EV/EBITDA = {record['ev_ebitda']:.2f}")
        else:
            print(f"  ⚠️ No EV/EBITDA data found")
        
        # Test 2: P/E Ratio
        start_time = time.time()
        pe_query = f"""
        SELECT 
            ticker,
            date,
            pe_ratio,
            price_usd,
            ltm_net_income_pit
        FROM company_financials_analytics_daily 
        WHERE ticker = '{ticker}' 
        AND pe_ratio IS NOT NULL 
        ORDER BY date DESC 
        LIMIT 5
        """
        
        result = self.supabase.rpc('exec_sql', {'query': pe_query}).execute()
        query_time = time.time() - start_time
        
        if result.data:
            print(f"  ✅ P/E Ratio: {len(result.data)} records in {query_time:.3f}s")
            for record in result.data[:3]:
                print(f"    {record['date']}: P/E = {record['pe_ratio']:.2f}")
        else:
            print(f"  ⚠️ No P/E data found")
        
        # Test 3: Price to Sales
        start_time = time.time()
        p2s_query = f"""
        SELECT 
            ticker,
            date,
            price_to_sales,
            price_usd,
            ltm_revenue_pit
        FROM company_financials_analytics_daily 
        WHERE ticker = '{ticker}' 
        AND price_to_sales IS NOT NULL 
        ORDER BY date DESC 
        LIMIT 5
        """
        
        result = self.supabase.rpc('exec_sql', {'query': p2s_query}).execute()
        query_time = time.time() - start_time
        
        if result.data:
            print(f"  ✅ Price/Sales: {len(result.data)} records in {query_time:.3f}s")
            for record in result.data[:3]:
                print(f"    {record['date']}: P/S = {record['price_to_sales']:.2f}")
        else:
            print(f"  ⚠️ No Price/Sales data found")
    
    def test_timeframe_queries(self, company):
        """Test queries across different timeframes"""
        ticker = company['ticker']
        print(f"\n⏰ Testing Timeframes for {ticker}")
        
        timeframes = [
            ('1 Month', 30),
            ('3 Months', 90),
            ('6 Months', 180),
            ('1 Year', 365),
            ('2 Years', 730)
        ]
        
        for name, days in timeframes:
            start_time = time.time()
            query = f"""
            SELECT 
                ticker,
                date,
                price_usd,
                volume,
                market_cap_usd
            FROM market_data_daily 
            WHERE ticker = '{ticker}' 
            AND date >= NOW() - INTERVAL '{days} days'
            ORDER BY date DESC
            """
            
            result = self.supabase.rpc('exec_sql', {'query': query}).execute()
            query_time = time.time() - start_time
            
            print(f"  📅 {name}: {len(result.data)} records in {query_time:.3f}s")
    
    def test_performance_benchmarks(self):
        """Test database performance with various query patterns"""
        print(f"\n🚀 Performance Benchmarks")
        
        # Test 1: Large dataset query
        start_time = time.time()
        large_query = """
        SELECT 
            ticker,
            COUNT(*) as record_count,
            MIN(date) as earliest_date,
            MAX(date) as latest_date
        FROM market_data_daily 
        GROUP BY ticker 
        ORDER BY record_count DESC 
        LIMIT 20
        """
        
        result = self.supabase.rpc('exec_sql', {'query': large_query}).execute()
        query_time = time.time() - start_time
        
        print(f"  📊 Large aggregation query: {len(result.data)} results in {query_time:.3f}s")
        
        # Test 2: Complex join query
        start_time = time.time()
        join_query = """
        SELECT 
            c.ticker,
            c.name,
            COUNT(m.date) as trading_days,
            COUNT(f.period_end) as financial_periods,
            COUNT(a.date) as analytics_days
        FROM companies c
        LEFT JOIN market_data_daily m ON c.ticker = m.ticker
        LEFT JOIN financial_statements f ON c.id = f.company_id
        LEFT JOIN company_financials_analytics_daily a ON c.ticker = a.ticker
        GROUP BY c.id, c.ticker, c.name
        ORDER BY trading_days DESC
        LIMIT 10
        """
        
        result = self.supabase.rpc('exec_sql', {'query': join_query}).execute()
        query_time = time.time() - start_time
        
        print(f"  🔗 Complex join query: {len(result.data)} results in {query_time:.3f}s")
        
        # Test 3: Materialized view performance
        start_time = time.time()
        mv_query = """
        SELECT * FROM mv_sector_benchmarks 
        ORDER BY sector, date DESC 
        LIMIT 10
        """
        
        try:
            result = self.supabase.rpc('exec_sql', {'query': mv_query}).execute()
            query_time = time.time() - start_time
            print(f"  📋 Materialized view query: {len(result.data)} results in {query_time:.3f}s")
        except:
            print(f"  ⚠️ Materialized view not available")
    
    def test_data_quality(self, company):
        """Test data quality and consistency"""
        ticker = company['ticker']
        print(f"\n🔍 Data Quality Check for {ticker}")
        
        # Test 1: Date consistency
        start_time = time.time()
        date_query = f"""
        SELECT 
            MIN(date) as earliest_date,
            MAX(date) as latest_date,
            COUNT(DISTINCT date) as unique_dates,
            COUNT(*) as total_records
        FROM market_data_daily 
        WHERE ticker = '{ticker}'
        """
        
        result = self.supabase.rpc('exec_sql', {'query': date_query}).execute()
        query_time = time.time() - start_time
        
        if result.data:
            data = result.data[0]
            print(f"  📅 Date range: {data['earliest_date']} to {data['latest_date']}")
            print(f"  📊 Records: {data['total_records']} over {data['unique_dates']} dates")
            print(f"  ⏱️ Query time: {query_time:.3f}s")
        
        # Test 2: Financial data consistency
        start_time = time.time()
        fin_query = f"""
        SELECT 
            statement_type,
            period_type,
            COUNT(*) as record_count,
            MIN(period_end) as earliest_period,
            MAX(period_end) as latest_period
        FROM financial_statements 
        WHERE company_id = '{company['id']}'
        GROUP BY statement_type, period_type
        ORDER BY statement_type, period_type
        """
        
        result = self.supabase.rpc('exec_sql', {'query': fin_query}).execute()
        query_time = time.time() - start_time
        
        print(f"  💰 Financial data types: {len(result.data)} categories in {query_time:.3f}s")
        for record in result.data:
            print(f"    {record['statement_type']} ({record['period_type']}): {record['record_count']} records")
    
    def run_comprehensive_test(self):
        """Run the complete test suite"""
        print("🚀 COMPREHENSIVE DATABASE TEST SUITE")
        print("=" * 60)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get random companies
        test_companies = self.get_random_companies(8)
        print(f"\n🎯 Testing {len(test_companies)} random companies")
        
        total_start = time.time()
        
        # Run tests for each company
        for company in test_companies:
            try:
                # Basic data tests
                data_counts = self.test_basic_company_data(company)
                
                # Metrics tests
                self.test_metrics_calculations(company)
                
                # Timeframe tests
                self.test_timeframe_queries(company)
                
                # Data quality tests
                self.test_data_quality(company)
                
                print(f"  ✅ {company['ticker']} tests completed successfully")
                
            except Exception as e:
                print(f"  ❌ {company['ticker']} tests failed: {e}")
        
        # Performance benchmarks
        self.test_performance_benchmarks()
        
        total_time = time.time() - total_start
        
        print(f"\n🎉 COMPREHENSIVE TEST COMPLETED")
        print(f"Total test time: {total_time:.2f} seconds")
        print(f"Companies tested: {len(test_companies)}")
        print(f"Average time per company: {total_time/len(test_companies):.2f} seconds")
        
        return test_companies

if __name__ == "__main__":
    tester = ComprehensiveDatabaseTester()
    test_companies = tester.run_comprehensive_test()








