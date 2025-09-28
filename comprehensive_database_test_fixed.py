#!/usr/bin/env python3
"""
Comprehensive Database Test Suite - FIXED VERSION
Test random companies, various metrics, timeframes, and query performance
Uses direct Supabase table queries instead of raw SQL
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
        ev_ebitda_data = self.supabase.table('company_financials_analytics_daily').select(
            'ticker, date, ev_ebitda, enterprise_value, ltm_ebitda_pit'
        ).eq('ticker', ticker).not_.is_('ev_ebitda', 'null').order('date', desc=True).limit(5).execute()
        query_time = time.time() - start_time
        
        if ev_ebitda_data.data:
            print(f"  ✅ EV/EBITDA: {len(ev_ebitda_data.data)} records in {query_time:.3f}s")
            for record in ev_ebitda_data.data[:3]:
                print(f"    {record['date']}: EV/EBITDA = {record['ev_ebitda']:.2f}")
        else:
            print(f"  ⚠️ No EV/EBITDA data found")
        
        # Test 2: P/E Ratio
        start_time = time.time()
        pe_data = self.supabase.table('company_financials_analytics_daily').select(
            'ticker, date, pe_ratio, price_usd, ltm_net_income_pit'
        ).eq('ticker', ticker).not_.is_('pe_ratio', 'null').order('date', desc=True).limit(5).execute()
        query_time = time.time() - start_time
        
        if pe_data.data:
            print(f"  ✅ P/E Ratio: {len(pe_data.data)} records in {query_time:.3f}s")
            for record in pe_data.data[:3]:
                print(f"    {record['date']}: P/E = {record['pe_ratio']:.2f}")
        else:
            print(f"  ⚠️ No P/E data found")
        
        # Test 3: Price to Sales
        start_time = time.time()
        p2s_data = self.supabase.table('company_financials_analytics_daily').select(
            'ticker, date, price_to_sales, price_usd, ltm_revenue_pit'
        ).eq('ticker', ticker).not_.is_('price_to_sales', 'null').order('date', desc=True).limit(5).execute()
        query_time = time.time() - start_time
        
        if p2s_data.data:
            print(f"  ✅ Price/Sales: {len(p2s_data.data)} records in {query_time:.3f}s")
            for record in p2s_data.data[:3]:
                print(f"    {record['date']}: P/S = {record['price_to_sales']:.2f}")
        else:
            print(f"  ⚠️ No Price/Sales data found")
    
    def test_timeframe_queries(self, company):
        """Test queries across different timeframes"""
        ticker = company['ticker']
        print(f"\n⏰ Testing Timeframes for {ticker}")
        
        # Calculate date ranges
        end_date = datetime.now()
        timeframes = [
            ('1 Month', end_date - timedelta(days=30)),
            ('3 Months', end_date - timedelta(days=90)),
            ('6 Months', end_date - timedelta(days=180)),
            ('1 Year', end_date - timedelta(days=365)),
            ('2 Years', end_date - timedelta(days=730))
        ]
        
        for name, start_date in timeframes:
            start_time = time.time()
            market_data = self.supabase.table('market_data_daily').select(
                'ticker, date, close_usd, volume, market_cap_usd'
            ).eq('ticker', ticker).gte('date', start_date.isoformat()).order('date', desc=True).execute()
            query_time = time.time() - start_time
            
            print(f"  📅 {name}: {len(market_data.data)} records in {query_time:.3f}s")
    
    def test_performance_benchmarks(self):
        """Test database performance with various query patterns"""
        print(f"\n🚀 Performance Benchmarks")
        
        # Test 1: Large dataset query - get market data counts by ticker
        start_time = time.time()
        # Get all tickers first
        tickers = self.supabase.table('market_data_daily').select('ticker').execute()
        unique_tickers = list(set([r['ticker'] for r in tickers.data]))
        
        # Sample some tickers for performance test
        sample_tickers = random.sample(unique_tickers, min(20, len(unique_tickers)))
        
        results = []
        for ticker in sample_tickers:
            count_result = self.supabase.table('market_data_daily').select('ticker', count='exact').eq('ticker', ticker).execute()
            results.append({
                'ticker': ticker,
                'record_count': count_result.count
            })
        
        # Sort by record count
        results.sort(key=lambda x: x['record_count'], reverse=True)
        query_time = time.time() - start_time
        
        print(f"  📊 Large aggregation query: {len(results)} results in {query_time:.3f}s")
        top_5_str = ', '.join([f"{r['ticker']}({r['record_count']})" for r in results[:5]])
        print(f"    Top 5: {top_5_str}")
        
        # Test 2: Complex data analysis - get companies with most data
        start_time = time.time()
        companies_with_data = []
        
        for ticker in sample_tickers[:10]:  # Test first 10
            # Get company info
            company_info = self.supabase.table('companies').select('name').eq('ticker', ticker).execute()
            company_name = company_info.data[0]['name'] if company_info.data else 'Unknown'
            
            # Get market data count
            market_count = self.supabase.table('market_data_daily').select('ticker', count='exact').eq('ticker', ticker).execute()
            
            # Get financial count
            company_id = self.supabase.table('companies').select('id').eq('ticker', ticker).execute()
            if company_id.data:
                fin_count = self.supabase.table('financial_statements').select('id', count='exact').eq('company_id', company_id.data[0]['id']).execute()
                financial_count = fin_count.count
            else:
                financial_count = 0
            
            # Get analytics count
            analytics_count = self.supabase.table('company_financials_analytics_daily').select('ticker', count='exact').eq('ticker', ticker).execute()
            
            companies_with_data.append({
                'ticker': ticker,
                'name': company_name,
                'trading_days': market_count.count,
                'financial_periods': financial_count,
                'analytics_days': analytics_count.count
            })
        
        # Sort by trading days
        companies_with_data.sort(key=lambda x: x['trading_days'], reverse=True)
        query_time = time.time() - start_time
        
        print(f"  🔗 Complex data analysis: {len(companies_with_data)} results in {query_time:.3f}s")
        top_3_str = ', '.join([f"{r['ticker']}({r['trading_days']}d)" for r in companies_with_data[:3]])
        print(f"    Top 3: {top_3_str}")
        
        # Test 3: Materialized view performance (if available)
        start_time = time.time()
        try:
            # Try to access materialized views
            mv_tables = ['mv_sector_benchmarks', 'mv_daily_ltm_summary', 'mv_company_cagr_metrics']
            
            for mv_name in mv_tables:
                try:
                    mv_data = self.supabase.table(mv_name).select('*').limit(5).execute()
                    query_time = time.time() - start_time
                    print(f"  📋 {mv_name}: {len(mv_data.data)} results in {query_time:.3f}s")
                    break
                except:
                    continue
            else:
                print(f"  ⚠️ No materialized views available")
        except Exception as e:
            print(f"  ⚠️ Materialized view test failed: {e}")
    
    def test_data_quality(self, company):
        """Test data quality and consistency"""
        ticker = company['ticker']
        print(f"\n🔍 Data Quality Check for {ticker}")
        
        # Test 1: Date consistency
        start_time = time.time()
        market_data = self.supabase.table('market_data_daily').select('date').eq('ticker', ticker).execute()
        query_time = time.time() - start_time
        
        if market_data.data:
            dates = [r['date'] for r in market_data.data]
            earliest = min(dates)
            latest = max(dates)
            unique_dates = len(set(dates))
            total_records = len(market_data.data)
            
            print(f"  📅 Date range: {earliest} to {latest}")
            print(f"  📊 Records: {total_records} over {unique_dates} dates")
            print(f"  ⏱️ Query time: {query_time:.3f}s")
        
        # Test 2: Financial data consistency
        start_time = time.time()
        financials = self.supabase.table('financial_statements').select('statement_type, period_type, period_end').eq('company_id', company['id']).execute()
        query_time = time.time() - start_time
        
        if financials.data:
            # Group by statement type and period type
            data_summary = {}
            for record in financials.data:
                key = (record['statement_type'], record['period_type'])
                if key not in data_summary:
                    data_summary[key] = {
                        'count': 0,
                        'earliest': record['period_end'],
                        'latest': record['period_end']
                    }
                data_summary[key]['count'] += 1
                if record['period_end'] < data_summary[key]['earliest']:
                    data_summary[key]['earliest'] = record['period_end']
                if record['period_end'] > data_summary[key]['latest']:
                    data_summary[key]['latest'] = record['period_end']
            
            print(f"  💰 Financial data types: {len(data_summary)} categories in {query_time:.3f}s")
            for (stmt_type, period_type), summary in data_summary.items():
                print(f"    {stmt_type} ({period_type}): {summary['count']} records")
    
    def test_advanced_queries(self, company):
        """Test advanced query patterns and data relationships"""
        ticker = company['ticker']
        print(f"\n🚀 Advanced Queries for {ticker}")
        
        # Test 1: Price performance over time
        start_time = time.time()
        price_data = self.supabase.table('market_data_daily').select(
            'date, close_usd, volume'
        ).eq('ticker', ticker).order('date', desc=True).limit(30).execute()
        query_time = time.time() - start_time
        
        if price_data.data:
            print(f"  📈 Price data: {len(price_data.data)} records in {query_time:.3f}s")
            
            # Calculate some basic stats
            prices = [r['close_usd'] for r in price_data.data if r['close_usd']]
            if prices:
                avg_price = sum(prices) / len(prices)
                min_price = min(prices)
                max_price = max(prices)
                print(f"    Price range: ${min_price:.2f} - ${max_price:.2f}, Avg: ${avg_price:.2f}")
        
        # Test 2: Financial ratios over time
        start_time = time.time()
        ratio_data = self.supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, pe_ratio, price_to_sales'
        ).eq('ticker', ticker).order('date', desc=True).limit(20).execute()
        query_time = time.time() - start_time
        
        if ratio_data.data:
            print(f"  📊 Ratio data: {len(ratio_data.data)} records in {query_time:.3f}s")
            
            # Count non-null ratios
            ev_ebitda_count = sum(1 for r in ratio_data.data if r.get('ev_ebitda') is not None)
            pe_count = sum(1 for r in ratio_data.data if r.get('pe_ratio') is not None)
            p2s_count = sum(1 for r in ratio_data.data if r.get('price_to_sales') is not None)
            
            print(f"    EV/EBITDA: {ev_ebitda_count}/{len(ratio_data.data)} records")
            print(f"    P/E Ratio: {pe_count}/{len(ratio_data.data)} records")
            print(f"    Price/Sales: {p2s_count}/{len(ratio_data.data)} records")
    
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
                
                # Advanced queries
                self.test_advanced_queries(company)
                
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
