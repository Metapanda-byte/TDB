#!/usr/bin/env python3
"""
S&P 500 Test Batch Loader
Test the loading process with a small batch of companies first
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from sp500_data_loader import SP500DataLoader
import time
from datetime import datetime

def test_small_batch():
    """Test loading process with 10 new companies"""
    print("🧪 S&P 500 TEST BATCH - LOADING 10 COMPANIES")
    print("=" * 55)
    
    loader = SP500DataLoader()
    
    # Select 10 diverse companies for testing
    test_companies = [
        'PLTR',   # Palantir - Tech
        'COIN',   # Coinbase - Fintech  
        'DASH',   # DoorDash - Consumer discretionary
        'CRWD',   # CrowdStrike - Cybersecurity
        'ABNB',   # Airbnb - Travel
        'GEV',    # GE Vernova - Energy
        'SMCI',   # Super Micro - Hardware
        'TPG',    # TPG - Private equity
        'ENPH',   # Enphase - Solar
        'SEDG'    # SolarEdge - Solar
    ]
    
    print(f"📊 Testing with {len(test_companies)} companies:")
    print(f"   {', '.join(test_companies)}")
    
    start_time = time.time()
    
    # Override the ticker list for testing
    original_tickers = loader.sp500_tickers
    loader.sp500_tickers = test_companies
    loader.progress['total_companies'] = len(test_companies)
    
    # 1. Check existing companies
    existing_companies = loader.check_existing_companies()
    companies = loader.add_missing_companies(existing_companies)
    
    print(f"\n📋 Company setup complete:")
    print(f"   Existing: {len(existing_companies)}")
    print(f"   After additions: {len(companies)}")
    
    # 2. Load data for test batch
    print(f"\n⚡ Loading data...")
    
    results = {
        'success': [],
        'failed': [],
        'total_counts': {'income': 0, 'balance': 0, 'cashflow': 0, 'market': 0}
    }
    
    for ticker in test_companies:
        if ticker in companies:
            print(f"\n📊 Processing {ticker}...")
            try:
                counts = loader.load_company_data(ticker, companies[ticker])
                
                # Update totals
                for key, value in counts.items():
                    results['total_counts'][key] += value
                
                results['success'].append(ticker)
                print(f"  ✅ {ticker}: {counts['income']}I, {counts['balance']}B, {counts['cashflow']}C, {counts['market']}M")
                
                # Small delay to avoid overwhelming the API
                time.sleep(0.5)
                
            except Exception as e:
                error_msg = f"{ticker}: {str(e)}"
                results['failed'].append(error_msg)
                print(f"  ❌ {ticker} failed: {e}")
        else:
            results['failed'].append(f"{ticker}: Company not found after setup")
    
    # 3. Generate test report
    elapsed_time = time.time() - start_time
    
    print("\n" + "=" * 60)
    print("📊 TEST BATCH RESULTS")
    print("=" * 60)
    
    print(f"\n⏱️  TEST PERFORMANCE:")
    print(f"• Total time: {elapsed_time:.1f} seconds")
    print(f"• Companies tested: {len(results['success'])}/{len(test_companies)}")
    print(f"• Success rate: {(len(results['success'])/len(test_companies))*100:.1f}%")
    print(f"• Average time per company: {elapsed_time/len(test_companies):.1f}s")
    
    print(f"\n📈 DATA LOADED:")
    total_records = 0
    for data_type, count in results['total_counts'].items():
        print(f"• {data_type.title()} statements: {count:,}")
        total_records += count
    
    print(f"• Total records: {total_records:,}")
    if elapsed_time > 0:
        print(f"• Records per second: {total_records/elapsed_time:.1f}")
    
    print(f"\n✅ SUCCESSFUL COMPANIES ({len(results['success'])}):")
    print(f"  {', '.join(results['success'])}")
    
    if results['failed']:
        print(f"\n❌ FAILED COMPANIES ({len(results['failed'])}):")
        for failure in results['failed']:
            print(f"  • {failure}")
    
    # 4. Verify data quality
    print(f"\n🔍 QUICK DATA QUALITY CHECK:")
    from tdb_context import get_supabase
    supabase = get_supabase()
    
    for ticker in results['success']:
        try:
            # Check financial statements
            company = [c for c in companies.items() if c[0] == ticker][0]
            company_id = company[1]
            
            income_count = supabase.table('financial_statements').select('*', count='exact').eq('company_id', company_id).eq('statement_type', 'income').execute()
            market_count = supabase.table('market_data_daily').select('*', count='exact').eq('ticker', ticker).execute()
            
            print(f"  {ticker}: {income_count.count} income statements, {market_count.count} market data points")
            
        except Exception as e:
            print(f"  {ticker}: Error checking data - {e}")
    
    print(f"\n🎯 TEST ASSESSMENT:")
    if len(results['success']) >= len(test_companies) * 0.8:  # 80% success rate
        print("✅ TEST PASSED - Ready for full S&P 500 load!")
        print("   Recommended next step: Run full sp500_data_loader.py")
    else:
        print("⚠️ TEST NEEDS ATTENTION - Issues detected")
        print("   Recommended: Debug failures before full load")
    
    # Restore original ticker list
    loader.sp500_tickers = original_tickers
    
    return results

if __name__ == "__main__":
    print(f"🚀 Starting test batch at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    results = test_small_batch()
    print(f"✅ Test complete at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")