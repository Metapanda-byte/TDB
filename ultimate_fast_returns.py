#!/usr/bin/env python3
"""
ULTIMATE Fast Total Returns - Handling Supabase Limits Properly
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import time

def ultimate_fast_returns():
    print("⚡ ULTIMATE FAST RETURNS - Supabase Limit Fixed")
    print("="*55)
    
    supabase = get_supabase()
    
    overall_start = time.time()
    
    # Step 1: Get total count first
    print("Getting total record count...")
    count_result = supabase.table('company_financials_analytics_daily').select('*', count='exact').execute()
    total_records = count_result.count
    print(f"📊 Total records available: {total_records:,}")
    
    # Step 2: Efficient pagination to get ALL data
    print("Fetching all data with efficient pagination...")
    fetch_start = time.time()
    
    all_records = []
    page_size = 1000  # Supabase limit
    pages_fetched = 0
    
    for offset in range(0, total_records, page_size):
        batch = supabase.table('company_financials_analytics_daily').select(
            'ticker, date, price_usd'
        ).range(offset, offset + page_size - 1).order('ticker, date').execute()
        
        if batch.data:
            all_records.extend(batch.data)
            pages_fetched += 1
            
        # Progress indicator for large datasets
        if pages_fetched % 10 == 0:
            print(f"  📦 Fetched {len(all_records):,} records ({pages_fetched} pages)...")
    
    fetch_time = time.time() - fetch_start
    print(f"✅ Fetched {len(all_records):,} records in {fetch_time:.4f}s ({pages_fetched} pages)")
    
    # Step 3: Lightning-fast Python processing
    print("Processing returns...")
    process_start = time.time()
    
    # Group by ticker
    by_ticker = {}
    for record in all_records:
        ticker = record['ticker']
        if ticker not in by_ticker:
            by_ticker[ticker] = []
        by_ticker[ticker].append(record)
    
    # Calculate returns
    results = []
    for ticker, records in by_ticker.items():
        if len(records) >= 2:
            # Records are already sorted by date
            start_price = float(records[0]['price_usd'])
            end_price = float(records[-1]['price_usd'])
            total_return = (end_price / start_price - 1) * 100
            
            results.append({
                'ticker': ticker,
                'start_price': start_price,
                'end_price': end_price,
                'total_return': total_return,
                'days': len(records),
                'start_date': records[0]['date'],
                'end_date': records[-1]['date']
            })
    
    process_time = time.time() - process_start
    total_time = time.time() - overall_start
    
    print(f"✅ Processing: {process_time:.4f}s")
    print(f"⚡ TOTAL TIME: {total_time:.4f}s")
    print(f"🎯 Companies: {len(results)}")
    
    # Display results
    print(f"\n📈 COMPLETE TOTAL RETURNS - ALL COMPANIES")
    print("="*60)
    
    results.sort(key=lambda x: x['total_return'], reverse=True)
    
    print("Rank | Ticker | Period         | Start→End      | Return   | Days")
    print("-"*70)
    
    for i, r in enumerate(results, 1):
        period = f"{r['start_date'][:7]} to {r['end_date'][:7]}"
        price_change = f"${r['start_price']:.2f}→${r['end_price']:.2f}"
        
        print(f"{i:4} | {r['ticker']:6} | {period} | {price_change:>13} | {r['total_return']:+7.1f}% | {r['days']:4}")
    
    # Summary statistics
    if results:
        returns = [r['total_return'] for r in results]
        total_data_points = sum(r['days'] for r in results)
        
        print(f"\n📊 FINAL SUMMARY:")
        print(f"• Total companies processed: {len(results)}")
        print(f"• Total data points: {total_data_points:,}")
        print(f"• Date range: {min(r['start_date'] for r in results)} to {max(r['end_date'] for r in results)}")
        print(f"• Best performer: {results[0]['ticker']} (+{results[0]['total_return']:.1f}%)")
        print(f"• Worst performer: {results[-1]['ticker']} ({results[-1]['total_return']:.1f}%)")
        print(f"• Average return: {sum(returns)/len(returns):.1f}%")
        print(f"• Median return: {sorted(returns)[len(returns)//2]:.1f}%")
        
        winners = len([r for r in results if r['total_return'] > 0])
        print(f"• Winners: {winners}/{len(results)} ({100*winners/len(results):.0f}%)")
    
    print(f"\n⚡ PERFORMANCE METRICS:")
    print(f"• Fetch speed: {len(all_records)/fetch_time:,.0f} records/second")
    print(f"• Processing speed: {len(all_records)/process_time:,.0f} records/second")
    print(f"• Overall speed: {len(results)/total_time:.0f} companies/second")
    print(f"• Pages fetched: {pages_fetched}")
    
    print(f"\n🎯 SUPABASE LIMIT SOLUTION:")
    print(f"• Used proper pagination to bypass 1,000 record limit")
    print(f"• Fetched {len(all_records):,} records in {pages_fetched} efficient batches")
    print(f"• This approach scales to any dataset size!")
    
    return total_time, len(results), len(all_records)

if __name__ == "__main__":
    ultimate_fast_returns()