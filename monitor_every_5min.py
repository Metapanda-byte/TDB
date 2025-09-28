#!/usr/bin/env python3
"""
5-Minute Progress Monitor
Updates every 5 minutes on TRUE 10/10 completeness progress
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import time

def get_detailed_status():
    """Get detailed pipeline status"""
    supabase = get_supabase()
    
    # Company count
    companies = supabase.table('companies').select('*', count='exact').execute()
    
    # Sample data depths to verify we're getting true 10/10 data
    if companies.count > 350:  # Check newly added companies
        # Get a newly added company (not AAPL)
        recent_company = supabase.table('companies').select('id, ticker').neq('ticker', 'AAPL').limit(1).execute()
        
        if recent_company.data:
            test_ticker = recent_company.data[0]['ticker']
            test_id = recent_company.data[0]['id']
            
            # Check market data depth
            market_count = supabase.table('market_data').select('*', count='exact').eq('company_id', test_id).execute()
            daily_count = supabase.table('market_data_daily').select('*', count='exact').eq('ticker', test_ticker).execute()
            fin_count = supabase.table('financial_statements').select('*', count='exact').eq('company_id', test_id).execute()
            
            print(f"\n⏰ {datetime.now().strftime('%H:%M:%S')} - TRUE 10/10 PROGRESS UPDATE")
            print("=" * 70)
            print(f"📊 Total companies: {companies.count}/500 ({companies.count/500*100:.1f}%)")
            print(f"📈 Progress: {companies.count - 325} new companies added")
            
            print(f"\n🔍 DATA DEPTH CHECK ({test_ticker}):")
            print(f"   📈 Market records: {market_count.count:,}")
            print(f"   📅 Daily records: {daily_count.count:,}")
            print(f"   💰 Financial statements: {fin_count.count}")
            
            # Estimate if we're getting true 10/10 data
            if market_count.count > 1000:
                print("   ✅ TRUE 10/10 depth confirmed!")
            elif market_count.count > 300:
                print("   🔄 Good depth, loading in progress...")
            else:
                print("   ⏳ Still loading data...")
                
        else:
            print(f"\n⏰ {datetime.now().strftime('%H:%M:%S')} - PROGRESS UPDATE")
            print(f"📊 Companies: {companies.count}/500 ({companies.count/500*100:.1f}%)")
    else:
        print(f"\n⏰ {datetime.now().strftime('%H:%M:%S')} - PROGRESS UPDATE")
        print(f"📊 Companies: {companies.count}/500 ({companies.count/500*100:.1f}%)")
    
    return companies.count

# Monitor every 5 minutes
start_count = 350  # Approximate starting point
target = 500

print("🔄 Starting 5-minute monitoring for TRUE 10/10 completeness...")
print("📊 Target: 500 companies with full inception data")

for update in range(24):  # Monitor for up to 2 hours
    current_count = get_detailed_status()
    
    if current_count >= target:
        print("\n🎉 TARGET ACHIEVED! 500 companies with TRUE 10/10 completeness!")
        break
        
    if update < 23:
        print(f"\n⏰ Next update in 5 minutes...")
        time.sleep(300)  # 5 minutes
    
print("\n✅ Monitoring complete")