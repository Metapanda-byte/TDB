#!/usr/bin/env python3
"""
Robust Pagination Validation
Properly handle Supabase pagination and thoroughly validate data
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import time

class RobustPaginationValidator:
    def __init__(self):
        self.supabase = get_supabase()
    
    def get_all_tickers_with_pagination(self):
        """Get all tickers using proper pagination"""
        print("🔍 GETTING ALL TICKERS WITH PROPER PAGINATION")
        print("=" * 60)
        
        all_tickers = set()
        offset = 0
        limit = 1000  # Supabase default limit
        
        while True:
            try:
                result = self.supabase.table('market_data_daily').select('ticker').range(offset, offset + limit - 1).execute()
                
                if not result.data:
                    break
                
                batch_tickers = set([r['ticker'] for r in result.data])
                all_tickers.update(batch_tickers)
                
                print(f"  Batch {offset//limit + 1}: {len(batch_tickers)} tickers, Total so far: {len(all_tickers)}")
                
                # If we got fewer records than the limit, we've reached the end
                if len(result.data) < limit:
                    break
                
                offset += limit
                
            except Exception as e:
                print(f"❌ Error at offset {offset}: {e}")
                break
        
        print(f"✅ Total unique tickers found: {len(all_tickers)}")
        return list(all_tickers)
    
    def validate_shares_data_thoroughly(self, tickers):
        """Thoroughly validate shares data for multiple companies"""
        print(f"\n🔍 THOROUGH SHARES DATA VALIDATION")
        print("=" * 60)
        
        # Sample a diverse set of tickers
        sample_size = min(20, len(tickers))
        sample_tickers = tickers[:sample_size]  # Take first 20 for consistency
        
        print(f"Analyzing {len(sample_tickers)} sample tickers: {sample_tickers}")
        
        shares_analysis = {}
        
        for ticker in sample_tickers:
            print(f"\n📊 Analyzing {ticker}...")
            
            try:
                # Get total record count for this ticker
                total_count = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', ticker).execute()
                
                if total_count.count == 0:
                    print(f"  ❌ No market data found for {ticker}")
                    shares_analysis[ticker] = {'status': 'no_data', 'total': 0, 'with_shares': 0, 'shares_values': []}
                    continue
                
                print(f"  Total records: {total_count.count}")
                
                # Get records with shares data (non-NULL)
                shares_count = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', ticker).not_.is_('shares_outstanding', 'null').execute()
                
                print(f"  Records with shares data: {shares_count.count}")
                
                if shares_count.count > 0:
                    # Get actual shares values to validate
                    shares_data = self.supabase.table('market_data_daily').select(
                        'date, shares_outstanding, close_usd, market_cap_usd'
                    ).eq('ticker', ticker).not_.is_('shares_outstanding', 'null').limit(10).execute()
                    
                    shares_values = []
                    for record in shares_data.data:
                        shares = record.get('shares_outstanding')
                        price = record.get('close_usd')
                        market_cap = record.get('market_cap_usd')
                        
                        shares_values.append({
                            'date': record['date'],
                            'shares': shares,
                            'price': price,
                            'market_cap': market_cap
                        })
                        
                        print(f"    {record['date']}: Shares={shares}, Price=${price}, Market Cap=${market_cap}")
                    
                    shares_analysis[ticker] = {
                        'status': 'has_shares',
                        'total': total_count.count,
                        'with_shares': shares_count.count,
                        'shares_values': shares_values
                    }
                else:
                    print(f"  ⚠️ No shares data found for {ticker}")
                    shares_analysis[ticker] = {
                        'status': 'no_shares',
                        'total': total_count.count,
                        'with_shares': 0,
                        'shares_values': []
                    }
                
            except Exception as e:
                print(f"  ❌ Error analyzing {ticker}: {e}")
                shares_analysis[ticker] = {'status': 'error', 'error': str(e)}
        
        return shares_analysis
    
    def validate_market_cap_calculation(self, shares_analysis):
        """Validate market cap calculations where we have shares data"""
        print(f"\n🧮 MARKET CAP CALCULATION VALIDATION")
        print("=" * 60)
        
        for ticker, analysis in shares_analysis.items():
            if analysis['status'] == 'has_shares' and analysis['shares_values']:
                print(f"\n📊 Validating {ticker} market cap calculations:")
                
                for data_point in analysis['shares_values']:
                    shares = data_point['shares']
                    price = data_point['price']
                    stored_market_cap = data_point['market_cap']
                    
                    if shares and price:
                        calculated_market_cap = shares * price
                        
                        print(f"  {data_point['date']}:")
                        print(f"    Shares: {shares:,.0f}")
                        print(f"    Price: ${price:.2f}")
                        print(f"    Calculated Market Cap: ${calculated_market_cap:,.0f}")
                        print(f"    Stored Market Cap: ${stored_market_cap:,.0f}" if stored_market_cap else "    Stored Market Cap: NULL")
                        
                        if stored_market_cap:
                            difference = abs(calculated_market_cap - stored_market_cap)
                            percentage_diff = (difference / stored_market_cap * 100) if stored_market_cap != 0 else 0
                            print(f"    Difference: ${difference:,.0f} ({percentage_diff:.2f}%)")
                            
                            if percentage_diff > 1.0:  # More than 1% difference
                                print(f"    ⚠️ SIGNIFICANT DIFFERENCE DETECTED!")
    
    def check_analytics_table_shares(self, tickers):
        """Check if the analytics table has shares data"""
        print(f"\n📊 ANALYTICS TABLE SHARES VALIDATION")
        print("=" * 60)
        
        sample_tickers = tickers[:10]  # Check first 10
        
        for ticker in sample_tickers:
            try:
                # Check if analytics table has shares data
                analytics_shares = self.supabase.table('company_financials_analytics_daily').select(
                    'ticker, shares_outstanding, market_cap_usd'
                ).eq('ticker', ticker).not_.is_('shares_outstanding', 'null').limit(1).execute()
                
                if analytics_shares.data:
                    shares = analytics_shares.data[0]['shares_outstanding']
                    market_cap = analytics_shares.data[0].get('market_cap_usd')
                    print(f"✅ {ticker}: Shares={shares:,.0f}, Market Cap=${market_cap:,.0f}" if market_cap else f"✅ {ticker}: Shares={shares:,.0f}, Market Cap=NULL")
                else:
                    print(f"❌ {ticker}: No shares data in analytics")
                    
            except Exception as e:
                print(f"❌ {ticker}: Error - {e}")
    
    def run_comprehensive_validation(self):
        """Run the complete comprehensive validation"""
        print("🚀 ROBUST PAGINATION VALIDATION")
        print("=" * 80)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Step 1: Get all tickers with proper pagination
        start_time = time.time()
        all_tickers = self.get_all_tickers_with_pagination()
        pagination_time = time.time() - start_time
        print(f"Pagination completed in {pagination_time:.2f} seconds")
        
        if not all_tickers:
            print("❌ No tickers found - stopping analysis")
            return
        
        # Step 2: Thorough shares validation
        start_time = time.time()
        shares_analysis = self.validate_shares_data_thoroughly(all_tickers)
        validation_time = time.time() - start_time
        print(f"Shares validation completed in {validation_time:.2f} seconds")
        
        # Step 3: Market cap calculation validation
        start_time = time.time()
        self.validate_market_cap_calculation(shares_analysis)
        calc_validation_time = time.time() - start_time
        print(f"Market cap validation completed in {calc_validation_time:.2f} seconds")
        
        # Step 4: Analytics table validation
        start_time = time.time()
        self.check_analytics_table_shares(all_tickers)
        analytics_time = time.time() - start_time
        print(f"Analytics validation completed in {analytics_time:.2f} seconds")
        
        # Summary
        total_time = time.time() - start_time
        print(f"\n🎉 COMPREHENSIVE VALIDATION COMPLETED")
        print("=" * 60)
        print(f"Total time: {total_time:.2f} seconds")
        print(f"Companies analyzed: {len(all_tickers)}")
        print(f"Sample companies validated: {len(shares_analysis)}")
        
        # Analysis summary
        status_counts = {}
        for ticker, analysis in shares_analysis.items():
            status = analysis.get('status', 'unknown')
            if status not in status_counts:
                status_counts[status] = 0
            status_counts[status] += 1
        
        print(f"\n📊 VALIDATION SUMMARY:")
        for status, count in status_counts.items():
            print(f"  {status}: {count} companies")

if __name__ == "__main__":
    validator = RobustPaginationValidator()
    validator.run_comprehensive_validation()








