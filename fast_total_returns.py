#!/usr/bin/env python3
"""
FAST Total Return Calculation - Proper Implementation
Get all data in minimal queries, process in Python
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import time

def fast_total_returns():
    print("⚡ FAST TOTAL RETURNS - OPTIMIZED VERSION")
    print("="*50)
    
    supabase = get_supabase()
    
    print("🚀 STARTING OPTIMIZED CALCULATION...")
    start_time = time.time()
    
    # FAST APPROACH: Get ALL data in one query, sort by ticker and date
    print("Fetching all price data in single query...")
    fetch_start = time.time()
    
    all_data = supabase.table('mv_historical_trends').select(
        'ticker, date, price_usd'
    ).order('ticker, date').execute()
    
    fetch_time = time.time() - fetch_start
    
    print(f"✅ Data fetched: {len(all_data.data):,} records in {fetch_time:.4f}s")
    
    # FAST PROCESSING: Group by ticker and calculate in Python
    print("Processing returns in Python...")
    process_start = time.time()
    
    # Group data by ticker
    by_ticker = {}
    for record in all_data.data:
        ticker = record['ticker']
        if ticker not in by_ticker:
            by_ticker[ticker] = []
        by_ticker[ticker].append(record)
    
    # Calculate total returns
    results = []
    for ticker, records in by_ticker.items():
        if len(records) >= 2:
            first_record = records[0]  # Already sorted by date
            last_record = records[-1]
            
            start_price = float(first_record['price_usd'])
            end_price = float(last_record['price_usd'])
            total_return = (end_price / start_price - 1) * 100
            
            results.append({
                'ticker': ticker,
                'start_price': start_price,
                'end_price': end_price,
                'total_return': total_return,
                'records': len(records)
            })
    
    process_time = time.time() - process_start
    total_time = time.time() - start_time
    
    print(f"✅ Processing complete: {process_time:.4f}s")
    print(f"⚡ TOTAL TIME: {total_time:.4f}s")
    print(f"🚀 Speed: {len(results)/total_time:.1f} companies/second")
    
    # Show results
    print(f"\n📈 TOTAL RETURNS (Top 10)")
    print("="*45)
    
    # Sort by total return
    results.sort(key=lambda x: x['total_return'], reverse=True)
    
    print("Rank | Ticker | Start → End    | Return  | Records")
    print("-"*50)
    
    for i, result in enumerate(results[:10], 1):
        ticker = result['ticker']
        start_p = result['start_price']
        end_p = result['end_price']
        total_ret = result['total_return']
        records = result['records']
        
        print(f"{i:4} | {ticker:6} | ${start_p:6.2f}→${end_p:6.2f} | {total_ret:6.1f}% | {records:7}")
    
    print(f"\n⚡ PERFORMANCE COMPARISON:")
    print(f"• OLD WAY (54 queries): ~5.19s")
    print(f"• NEW WAY (1 query):    {total_time:.4f}s")
    print(f"• IMPROVEMENT:          {5.19/total_time:.1f}x faster!")
    
    if results:
        returns = [r['total_return'] for r in results]
        print(f"\n📊 All {len(results)} Companies:")
        print(f"• Best: {results[0]['ticker']} (+{results[0]['total_return']:.1f}%)")
        print(f"• Worst: {results[-1]['ticker']} ({results[-1]['total_return']:.1f}%)")
        print(f"• Average: {sum(returns)/len(returns):.1f}%")
    
    return total_time, len(results)

def main():
    fast_total_returns()

if __name__ == "__main__":
    main()