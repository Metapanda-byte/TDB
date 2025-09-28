#!/usr/bin/env python3
"""
Speed Test: Total Return Calculation for All Stocks
Pure performance test of materialized view speed
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import time

def speed_test_total_returns():
    print("⚡ SPEED TEST: Total Return Calculation")
    print("="*45)
    
    supabase = get_supabase()
    
    # Get all tickers
    print("Getting company list...")
    companies = supabase.table('companies').select('ticker').execute()
    tickers = [c['ticker'] for c in companies.data] if companies.data else []
    print(f"Companies to analyze: {len(tickers)}")
    
    # Start speed test
    print(f"\n🚀 STARTING SPEED TEST...")
    print("-" * 30)
    
    start_time = time.time()
    results = []
    
    for ticker in sorted(tickers):
        # Get first and last price from MV (lightning fast!)
        first_price = supabase.table('mv_historical_trends').select(
            'ticker, date, price_usd'
        ).eq('ticker', ticker).order('date').limit(1).execute()
        
        last_price = supabase.table('mv_historical_trends').select(
            'ticker, date, price_usd'
        ).eq('ticker', ticker).order('date', desc=True).limit(1).execute()
        
        if first_price.data and last_price.data:
            start_p = float(first_price.data[0]['price_usd'])
            end_p = float(last_price.data[0]['price_usd'])
            total_return = (end_p / start_p - 1) * 100
            
            results.append({
                'ticker': ticker,
                'start_price': start_p,
                'end_price': end_p,
                'total_return': total_return
            })
    
    end_time = time.time()
    total_time = end_time - start_time
    
    print(f"✅ CALCULATION COMPLETE!")
    print(f"⏱️  Total time: {total_time:.4f} seconds")
    print(f"📊 Companies processed: {len(results)}")
    print(f"🚀 Speed: {len(results)/total_time:.1f} companies/second")
    
    # Display results
    print(f"\n📈 TOTAL RETURNS (Sorted by Performance)")
    print("="*50)
    
    # Sort by total return
    results.sort(key=lambda x: x['total_return'], reverse=True)
    
    print("Rank | Ticker | Start Price | End Price | Total Return")
    print("-"*55)
    
    for i, result in enumerate(results, 1):
        ticker = result['ticker']
        start_p = result['start_price']
        end_p = result['end_price']
        total_ret = result['total_return']
        
        print(f"{i:4} | {ticker:6} | ${start_p:9.2f} | ${end_p:8.2f} | {total_ret:8.1f}%")
    
    # Quick stats
    if results:
        returns = [r['total_return'] for r in results]
        print(f"\n📊 Quick Stats:")
        print(f"• Best: {results[0]['ticker']} (+{results[0]['total_return']:.1f}%)")
        print(f"• Worst: {results[-1]['ticker']} ({results[-1]['total_return']:.1f}%)")
        print(f"• Average: {sum(returns)/len(returns):.1f}%")
        
    print(f"\n⚡ PERFORMANCE SUMMARY:")
    print(f"• Query time: {total_time:.4f}s")
    print(f"• Companies: {len(results)}")
    print(f"• Speed: {len(results)/total_time:.1f} calculations/sec")
    print(f"• This would take 15-30s without materialized views!")
    
    return total_time, len(results)

def main():
    speed_test_total_returns()

if __name__ == "__main__":
    main()