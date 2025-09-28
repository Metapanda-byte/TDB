#!/usr/bin/env python3
"""
Measure Query Speed for META EV/EBITDA Retrieval
Tests performance of different query approaches
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime, timedelta
import time

def measure_query_performance():
    supabase = get_supabase()
    
    print("="*80)
    print("⏱️  QUERY PERFORMANCE MEASUREMENT")
    print("="*80)
    
    # Test 1: Full 5-year query with pagination
    print("\n📊 TEST 1: FULL 5-YEAR QUERY (WITH PAGINATION)")
    print("-" * 50)
    
    five_years_ago = (datetime.now() - timedelta(days=5*365)).strftime('%Y-%m-%d')
    
    start_time = time.time()
    
    # Full query with pagination
    offset = 0
    all_data = []
    batch_times = []
    
    while True:
        batch_start = time.time()
        
        batch = supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, price_usd, market_cap_usd, enterprise_value, ltm_ebitda_pit'
        ).eq('ticker', 'META').gte('date', five_years_ago).range(offset, offset + 999).order('date').execute()
        
        batch_time = (time.time() - batch_start) * 1000  # Convert to ms
        batch_times.append(batch_time)
        
        if not batch.data:
            break
            
        all_data.extend(batch.data)
        
        if len(batch.data) < 1000:
            break
            
        offset += 1000
    
    total_query_time = (time.time() - start_time) * 1000  # Convert to ms
    
    print(f"✅ Total rows retrieved: {len(all_data)}")
    print(f"📍 Number of API calls: {len(batch_times)}")
    print(f"⏱️  Individual batch times:")
    for i, bt in enumerate(batch_times):
        print(f"    Batch {i+1}: {bt:.1f}ms")
    print(f"⏱️  TOTAL QUERY TIME: {total_query_time:.1f}ms")
    print(f"📊 Average time per row: {total_query_time/len(all_data):.2f}ms")
    
    # Test 2: Single year query (no pagination needed)
    print("\n📊 TEST 2: SINGLE YEAR QUERY (NO PAGINATION)")
    print("-" * 50)
    
    one_year_ago = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
    
    start_time = time.time()
    
    result = supabase.table('company_financials_analytics_daily').select(
        'date, ev_ebitda, price_usd'
    ).eq('ticker', 'META').gte('date', one_year_ago).execute()
    
    single_query_time = (time.time() - start_time) * 1000
    
    print(f"✅ Rows retrieved: {len(result.data)}")
    print(f"⏱️  QUERY TIME: {single_query_time:.1f}ms")
    print(f"📊 Average time per row: {single_query_time/len(result.data):.2f}ms")
    
    # Test 3: Latest value only
    print("\n📊 TEST 3: LATEST VALUE ONLY")
    print("-" * 50)
    
    start_time = time.time()
    
    result = supabase.table('company_financials_analytics_daily').select(
        'date, ev_ebitda, price_usd'
    ).eq('ticker', 'META').order('date', desc=True).limit(1).execute()
    
    latest_query_time = (time.time() - start_time) * 1000
    
    print(f"✅ Latest EV/EBITDA: {result.data[0]['ev_ebitda']:.1f}x")
    print(f"⏱️  QUERY TIME: {latest_query_time:.1f}ms")
    
    # Test 4: Multiple tickers comparison
    print("\n📊 TEST 4: MULTIPLE TICKERS (AAPL, MSFT, META)")
    print("-" * 50)
    
    start_time = time.time()
    
    result = supabase.table('company_financials_analytics_daily').select(
        'ticker, date, ev_ebitda'
    ).in_('ticker', ['AAPL', 'MSFT', 'META']).gte('date', one_year_ago).execute()
    
    multi_ticker_time = (time.time() - start_time) * 1000
    
    if result.data:
        df = pd.DataFrame(result.data)
        ticker_counts = df['ticker'].value_counts()
        print(f"✅ Total rows retrieved: {len(result.data)}")
        for ticker, count in ticker_counts.items():
            print(f"    {ticker}: {count} rows")
    
    print(f"⏱️  QUERY TIME: {multi_ticker_time:.1f}ms")
    print(f"📊 Average time per row: {multi_ticker_time/len(result.data):.2f}ms")
    
    # Test 5: Aggregated query (using SQL functions)
    print("\n📊 TEST 5: AGGREGATED STATS (MIN, MAX, AVG)")
    print("-" * 50)
    
    start_time = time.time()
    
    # Note: Supabase doesn't support direct aggregation in select, 
    # so we fetch all and calculate in Python
    result = supabase.table('company_financials_analytics_daily').select(
        'ev_ebitda'
    ).eq('ticker', 'META').gte('date', five_years_ago).execute()
    
    if result.data:
        values = [r['ev_ebitda'] for r in result.data if r['ev_ebitda']]
        stats = {
            'min': min(values),
            'max': max(values),
            'avg': sum(values) / len(values)
        }
    
    aggregation_time = (time.time() - start_time) * 1000
    
    print(f"✅ Stats calculated: Min={stats['min']:.1f}x, Max={stats['max']:.1f}x, Avg={stats['avg']:.1f}x")
    print(f"⏱️  QUERY + CALC TIME: {aggregation_time:.1f}ms")
    
    # Performance Summary
    print("\n" + "="*80)
    print("📈 PERFORMANCE SUMMARY")
    print("="*80)
    
    print(f"""
Query Type                          | Time (ms) | Rows  | ms/row
------------------------------------|-----------|-------|--------
5-Year Full Query (paginated)      | {total_query_time:>9.1f} | {len(all_data):>5} | {total_query_time/len(all_data):>6.2f}
1-Year Query (no pagination)       | {single_query_time:>9.1f} | {len(result.data):>5} | {single_query_time/len(result.data):>6.2f}
Latest Value Only                  | {latest_query_time:>9.1f} |     1 | {latest_query_time:>6.2f}
Multi-Ticker (3 tickers, 1 year)   | {multi_ticker_time:>9.1f} | {len(df) if 'df' in locals() else 0:>5} | {multi_ticker_time/len(df) if 'df' in locals() else 0:>6.2f}
Aggregated Stats (5 years)         | {aggregation_time:>9.1f} | {len(values) if 'values' in locals() else 0:>5} | {aggregation_time/len(values) if 'values' in locals() else 0:>6.2f}
""")
    
    # Performance Analysis
    print("📊 PERFORMANCE ANALYSIS:")
    print("-" * 50)
    
    if total_query_time < 50:
        print("✅ EXCELLENT: 5-year query under 50ms target!")
    elif total_query_time < 100:
        print("✅ GOOD: 5-year query under 100ms")
    elif total_query_time < 500:
        print("⚠️  ACCEPTABLE: 5-year query under 500ms")
    else:
        print("❌ SLOW: 5-year query over 500ms - optimization needed")
    
    print(f"\n🔍 Bottleneck Analysis:")
    print(f"   - Network latency per API call: ~{sum(batch_times)/len(batch_times):.1f}ms")
    print(f"   - Pagination overhead: {len(batch_times)-1} extra API calls")
    print(f"   - Data transfer: {len(all_data)} rows × ~6 columns")
    
    return {
        'total_query_time': total_query_time,
        'rows_retrieved': len(all_data),
        'performance_rating': 'EXCELLENT' if total_query_time < 50 else 'GOOD' if total_query_time < 100 else 'ACCEPTABLE' if total_query_time < 500 else 'SLOW'
    }

if __name__ == "__main__":
    measure_query_performance()