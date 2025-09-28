#!/usr/bin/env python3
import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import time

supabase = get_supabase()

print("ULTRA-FAST TOTAL RETURNS")
print("="*30)

start_time = time.time()

# Get ALL data in one query
print("Fetching data...")
all_data = supabase.table('mv_historical_trends').select(
    'ticker, date, price_usd'
).order('ticker, date').limit(50000).execute()

fetch_time = time.time() - start_time
print(f"Fetched {len(all_data.data):,} records in {fetch_time:.4f}s")

# Process in Python
by_ticker = {}
for record in all_data.data:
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

total_time = time.time() - start_time

print(f"TOTAL TIME: {total_time:.4f}s")
print(f"Companies: {len(results)}")
print()

# Show top performers
results.sort(key=lambda x: x['return'], reverse=True)

print("TOP PERFORMERS:")
for i, r in enumerate(results[:10], 1):
    print(f"{i:2}. {r['ticker']:6}: {r['return']:+7.1f}%  (${r['start']:.2f} -> ${r['end']:.2f})")

print()
print(f"SPEED: {len(results)/total_time:.0f} companies/second")
print(f"DATA: {sum(r['days'] for r in results):,} total price points processed")

if results:
    avg_return = sum(r['return'] for r in results) / len(results)
    print(f"AVERAGE RETURN: {avg_return:.1f}%")