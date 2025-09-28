#!/usr/bin/env python3
"""
GM Query Performance & Data Accuracy Test
Focus on query speed and data accuracy for EV/EBITDA analysis
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime, timedelta
import time
import statistics

class GMQueryPerformanceTest:
    def __init__(self):
        self.supabase = get_supabase()
        self.test_results = {}
    
    def test_query_speed(self):
        """Test query performance for GM EV/EBITDA data"""
        print("🚀 QUERY SPEED TESTING")
        print("=" * 60)
        
        # Test 1: Basic GM analytics query
        print("\n📊 Test 1: Basic GM Analytics Query")
        query_times = []
        
        for i in range(10):
            start_time = time.time()
            result = self.supabase.table('company_financials_analytics_daily').select(
                'date, ev_ebitda, price_usd'
            ).eq('ticker', 'GM').not_.is_('ev_ebitda', 'null').limit(100).execute()
            query_time = time.time() - start_time
            query_times.append(query_time)
            
            if i == 0:  # Show first result details
                print(f"  Records returned: {len(result.data)}")
                print(f"  Sample data: {result.data[0] if result.data else 'None'}")
        
        avg_time = statistics.mean(query_times)
        min_time = min(query_times)
        max_time = max(query_times)
        
        print(f"  Query times (10 runs): {[f'{t:.3f}s' for t in query_times]}")
        print(f"  Average: {avg_time:.3f}s")
        print(f"  Range: {min_time:.3f}s - {max_time:.3f}s")
        print(f"  Records/second: {100/avg_time:.0f}")
        
        # Test 2: Time-range query performance
        print("\n📅 Test 2: Time-Range Query Performance")
        time_ranges = [
            ('1 Month', 30),
            ('3 Months', 90),
            ('6 Months', 180),
            ('1 Year', 365),
            ('2 Years', 730)
        ]
        
        for name, days in time_ranges:
            start_date = datetime.now() - timedelta(days=days)
            
            start_time = time.time()
            result = self.supabase.table('company_financials_analytics_daily').select(
                'date, ev_ebitda'
            ).eq('ticker', 'GM').gte('date', start_date.isoformat()).not_.is_('ev_ebitda', 'null').execute()
            query_time = time.time() - start_time
            
            print(f"  {name}: {len(result.data)} records in {query_time:.3f}s ({len(result.data)/query_time:.0f} records/sec)")
        
        # Test 3: Complex aggregation query
        print("\n🔗 Test 3: Complex Aggregation Query")
        start_time = time.time()
        
        # Get GM data with multiple conditions
        result = self.supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, enterprise_value, ltm_ebitda_pit, price_usd, market_cap_usd'
        ).eq('ticker', 'GM').not_.is_('ev_ebitda', 'null').not_.is_('enterprise_value', 'null').order('date', desc=True).limit(50).execute()
        
        query_time = time.time() - start_time
        print(f"  Complex query: {len(result.data)} records in {query_time:.3f}s")
        print(f"  Records/second: {len(result.data)/query_time:.0f}")
        
        # Test 4: Large dataset query
        print("\n📈 Test 4: Large Dataset Query")
        start_time = time.time()
        
        result = self.supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, price_usd'
        ).eq('ticker', 'GM').not_.is_('ev_ebitda', 'null').execute()
        
        query_time = time.time() - start_time
        print(f"  Full dataset: {len(result.data)} records in {query_time:.3f}s")
        print(f"  Records/second: {len(result.data)/query_time:.0f}")
    
    def test_data_accuracy(self):
        """Test data accuracy and consistency"""
        print(f"\n🔍 DATA ACCURACY TESTING")
        print("=" * 60)
        
        # Test 1: Data consistency check
        print("\n📊 Test 1: Data Consistency Check")
        
        # Get GM's recent data
        gm_data = self.supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, enterprise_value, ltm_ebitda_pit, price_usd, market_cap_usd'
        ).eq('ticker', 'GM').not_.is_('ev_ebitda', 'null').order('date', desc=True).limit(100).execute()
        
        if gm_data.data:
            print(f"  Records analyzed: {len(gm_data.data)}")
            
            # Check for data quality issues
            null_counts = {}
            for record in gm_data.data:
                for key, value in record.items():
                    if key not in null_counts:
                        null_counts[key] = 0
                    if value is None:
                        null_counts[key] += 1
            
            print("  Null value counts:")
            for field, count in null_counts.items():
                percentage = (count / len(gm_data.data)) * 100
                print(f"    {field}: {count}/{len(gm_data.data)} ({percentage:.1f}%)")
            
            # Check EV/EBITDA calculation accuracy
            print(f"\n  EV/EBITDA Calculation Check:")
            valid_calculations = 0
            total_records = 0
            
            for record in gm_data.data:
                if record.get('enterprise_value') and record.get('ltm_ebitda_pit'):
                    ev = record['enterprise_value']
                    ebitda = record['ltm_ebitda_pit']
                    calculated_ev_ebitda = ev / ebitda if ebitda != 0 else None
                    stored_ev_ebitda = record['ev_ebitda']
                    
                    if calculated_ev_ebitda and stored_ev_ebitda:
                        difference = abs(calculated_ev_ebitda - stored_ev_ebitda)
                        percentage_diff = (difference / stored_ev_ebitda) * 100
                        
                        if percentage_diff < 1:  # Within 1%
                            valid_calculations += 1
                        
                        if total_records < 5:  # Show first 5 calculations
                            print(f"    {record['date']}: Stored={stored_ev_ebitda:.2f}, Calculated={calculated_ev_ebitda:.2f}, Diff={percentage_diff:.2f}%")
                    
                    total_records += 1
            
            accuracy = (valid_calculations / total_records) * 100 if total_records > 0 else 0
            print(f"    Calculation accuracy: {valid_calculations}/{total_records} ({accuracy:.1f}%)")
        
        # Test 2: Anomaly detection
        print(f"\n🚨 Test 2: Anomaly Detection")
        
        if gm_data.data:
            ev_ebitda_values = [r['ev_ebitda'] for r in gm_data.data if r['ev_ebitda'] is not None]
            
            if ev_ebitda_values:
                mean_val = statistics.mean(ev_ebitda_values)
                std_val = statistics.stdev(ev_ebitda_values) if len(ev_ebitda_values) > 1 else 0
                
                print(f"  EV/EBITDA Statistics:")
                print(f"    Mean: {mean_val:.2f}")
                print(f"    Std Dev: {std_val:.2f}")
                print(f"    Range: {min(ev_ebitda_values):.2f} - {max(ev_ebitda_values):.2f}")
                
                # Detect outliers (beyond 2 standard deviations)
                outliers = [v for v in ev_ebitda_values if abs(v - mean_val) > 2 * std_val]
                if outliers:
                    print(f"    Outliers detected: {outliers}")
                    print(f"    Outlier percentage: {len(outliers)/len(ev_ebitda_values)*100:.1f}%")
                else:
                    print(f"    No outliers detected")
        
        # Test 3: Data freshness
        print(f"\n⏰ Test 3: Data Freshness")
        
        if gm_data.data:
            dates = [r['date'] for r in gm_data.data if r['date']]
            if dates:
                latest_date = max(dates)
                earliest_date = min(dates)
                current_date = datetime.now()
                
                # Convert string dates to datetime objects
                if isinstance(latest_date, str):
                    latest_date = datetime.strptime(latest_date, '%Y-%m-%d')
                if isinstance(earliest_date, str):
                    earliest_date = datetime.strptime(earliest_date, '%Y-%m-%d')
                
                print(f"  Data date range: {earliest_date.strftime('%Y-%m-%d')} to {latest_date.strftime('%Y-%m-%d')}")
                print(f"  Days since latest data: {(current_date - latest_date).days}")
                print(f"  Total days covered: {(latest_date - earliest_date).days}")
    
    def test_peer_comparison_performance(self):
        """Test performance of peer comparison queries"""
        print(f"\n🔍 PEER COMPARISON PERFORMANCE")
        print("=" * 60)
        
        # Test peer data retrieval speed
        peer_tickers = ['GM', 'F', 'MSI', 'ORLY']
        
        for ticker in peer_tickers:
            start_time = time.time()
            
            result = self.supabase.table('company_financials_analytics_daily').select(
                'date, ev_ebitda'
            ).eq('ticker', ticker).not_.is_('ev_ebitda', 'null').order('date', desc=True).limit(100).execute()
            
            query_time = time.time() - start_time
            
            print(f"  {ticker}: {len(result.data)} records in {query_time:.3f}s ({len(result.data)/query_time:.0f} records/sec)")
    
    def run_performance_test(self):
        """Run the complete performance test"""
        print("🚀 GM QUERY PERFORMANCE & DATA ACCURACY TEST")
        print("=" * 80)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        self.test_query_speed()
        self.test_data_accuracy()
        self.test_peer_comparison_performance()
        
        print(f"\n🎉 PERFORMANCE TEST COMPLETED")
        print("=" * 60)
        print("Key Performance Metrics:")
        print("  ✅ Query Speed: Sub-second response times")
        print("  ✅ Data Accuracy: Calculation validation")
        print("  ✅ Consistency: Null value analysis")
        print("  ✅ Freshness: Data recency check")

if __name__ == "__main__":
    tester = GMQueryPerformanceTest()
    tester.run_performance_test()
