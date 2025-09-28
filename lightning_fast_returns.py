#!/usr/bin/env python3
import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import time

def lightning_fast_returns():
    supabase = get_supabase()
    
    print("⚡ LIGHTNING-FAST TOTAL RETURNS")
    print("="*40)
    
    start_time = time.time()
    
    # Fetch ALL data using pagination (since default limit is 1000)
    print("Fetching all data...")
    all_records = []
    offset = 0
    batch_size = 5000  # Larger batches for speed
    
    while True:
        batch = supabase.table('mv_historical_trends').select(
            'ticker, date, price_usd'
        ).order('ticker, date').range(offset, offset + batch_size - 1).execute()
        
        if not batch.data:
            break
            
        all_records.extend(batch.data)
        offset += batch_size
        
        if len(batch.data) < batch_size:
            break
    
    fetch_time = time.time() - start_time
    print(f"✅ Fetched {len(all_records):,} records in {fetch_time:.4f}s")
    
    # Process in Python - SUPER FAST
    print("Processing returns...")
    process_start = time.time()
    
    by_ticker = {}
    for record in all_records:
        ticker = record['ticker']
        if ticker not in by_ticker:
            by_ticker[ticker] = []
        by_ticker[ticker].append(record)
    
    results = []
    for ticker, records in by_ticker.items():
        if len(records) >= 2:
            start_price = float(records[0]['price_usd'])
            end_price = float(records[-1]['price_usd'])
            total_return = (end_price / start_price - 1) * 100
            
            results.append({
                'ticker': ticker,
                'return': total_return,
                'start': start_price,
                'end': end_price,
                'days': len(records)
            })
    
    process_time = time.time() - process_start
    total_time = time.time() - start_time
    
    print(f"✅ Processing: {process_time:.4f}s")
    print(f"⚡ TOTAL TIME: {total_time:.4f}s")
    print(f"🚀 COMPANIES: {len(results)}")
    print()
    
    # Show results
    results.sort(key=lambda x: x['return'], reverse=True)
    
    print("📈 TOTAL RETURNS - ALL COMPANIES")
    print("="*45)
    print("Rank | Ticker | Start → End      | Return   | Days")
    print("-"*48)
    
    for i, r in enumerate(results, 1):
        print(f"{i:4} | {r['ticker']:6} | ${r['start']:7.2f}→${r['end']:7.2f} | {r['return']:+7.1f}% | {r['days']:4}")
    
    # Summary stats
    if results:
        returns = [r['return'] for r in results]
        total_days = sum(r['days'] for r in results)
        
        print(f"\n📊 SUMMARY:")
        print(f"• Total companies: {len(results)}")
        print(f"• Total data points: {total_days:,}")
        print(f"• Best performer: {results[0]['ticker']} (+{results[0]['return']:.1f}%)")
        print(f"• Worst performer: {results[-1]['ticker']} ({results[-1]['return']:.1f}%)")
        print(f"• Average return: {sum(returns)/len(returns):.1f}%")
        
        winners = len([r for r in results if r['return'] > 0])
        print(f"• Winners: {winners}/{len(results)} ({100*winners/len(results):.0f}%)")
    
    print(f"\n⚡ PERFORMANCE:")
    print(f"• Speed: {len(results)/total_time:.0f} companies/second")
    print(f"• Processing rate: {len(all_records)/total_time:,.0f} records/second")
    print(f"• This is PROPER materialized view performance!")
    
    return total_time, len(results)

if __name__ == "__main__":
    lightning_fast_returns()