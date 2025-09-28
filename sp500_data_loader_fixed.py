#!/usr/bin/env python3
"""
S&P 500 Complete Data Loader - FIXED VERSION
Loads comprehensive financial and market data for all S&P 500 companies
Compatible with existing TDB database schema
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
import json
from datetime import datetime, timedelta
import concurrent.futures
from tdb_context import get_supabase
from typing import List, Dict, Any, Tuple

class SP500DataLoaderFixed:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        # S&P 500 companies list (current as of 2025) - First 20 for testing
        self.sp500_tickers = [
            'NVDA', 'MSFT', 'AAPL', 'AMZN', 'META', 'AVGO', 'GOOGL', 'GOOG', 'TSLA', 
            'BRK.B', 'JPM', 'WMT', 'V', 'ORCL', 'LLY', 'MA', 'NFLX', 'XOM', 'JNJ', 
            'COST'
        ]
        
        # Track progress
        self.progress = {
            'total_companies': len(self.sp500_tickers),
            'completed': 0,
            'failed': [],
            'start_time': None
        }
        
    def check_existing_companies(self) -> Dict[str, str]:
        """Check which companies already exist in the database"""
        print("🔍 Checking existing companies...")
        
        existing_result = self.supabase.table('companies').select('ticker, id').execute()
        existing_companies = {c['ticker']: c['id'] for c in existing_result.data}
        
        print(f"✅ Found {len(existing_companies)} existing companies")
        print(f"📊 Need to add {len([t for t in self.sp500_tickers if t not in existing_companies])} new companies")
        
        return existing_companies
    
    def add_missing_companies(self, existing_companies: Dict[str, str]) -> Dict[str, str]:
        """Add missing companies to the companies table"""
        print("➕ Adding missing companies to database...")
        
        missing_tickers = [ticker for ticker in self.sp500_tickers if ticker not in existing_companies]
        
        if not missing_tickers:
            print("✅ All target companies already exist")
            return existing_companies
        
        print(f"📝 Adding {len(missing_tickers)} new companies...")
        
        # Get company profiles from FMP
        added_count = 0
        for ticker in missing_tickers:
            try:
                # Get company profile
                url = f"{self.base_url}/profile/{ticker}?apikey={self.fmp_api_key}"
                response = requests.get(url, timeout=10)
                
                if response.ok and response.json():
                    profile = response.json()[0]
                    
                    company_data = {
                        'ticker': ticker,
                        'name': profile.get('companyName', ticker),
                        'sector': profile.get('sector', 'Unknown'),
                        'industry': profile.get('industry', 'Unknown'),
                        'country': profile.get('country', 'US'),
                        'exchange_short_name': profile.get('exchangeShortName', 'NASDAQ'),
                        'mkt_cap': profile.get('mktCap'),
                        'website': profile.get('website'),
                        'description': profile.get('description'),
                        'ceo': profile.get('ceo'),
                        'full_time_employees': profile.get('fullTimeEmployees'),
                        'currency': profile.get('currency', 'USD'),
                        'image': profile.get('image'),
                        'ipo_date': profile.get('ipoDate'),
                        'is_actively_trading': profile.get('isActivelyTrading', True)
                    }
                    
                    result = self.supabase.table('companies').insert(company_data).execute()
                    
                    if result.data:
                        existing_companies[ticker] = result.data[0]['id']
                        added_count += 1
                        print(f"  ✅ Added {ticker} - {profile.get('companyName', 'N/A')}")
                    
                time.sleep(0.1)  # Rate limiting
                    
            except Exception as e:
                print(f"  ❌ Failed to add {ticker}: {e}")
                self.progress['failed'].append(f"{ticker} (profile): {str(e)}")
        
        print(f"✅ Added {added_count} new companies")
        return existing_companies
    
    def fetch_financial_data(self, ticker: str, data_type: str, period: str = 'quarter', limit: int = 20) -> List[Dict]:
        """Fetch financial data from FMP API"""
        try:
            if data_type == 'income':
                endpoint = 'income-statement'
            elif data_type == 'balance':
                endpoint = 'balance-sheet-statement'
            elif data_type == 'market':
                endpoint = 'historical-price-full'
            else:
                print(f"⚠️  Skipping unsupported data type: {data_type}")
                return []
            
            if data_type == 'market':
                url = f"{self.base_url}/{endpoint}/{ticker}?apikey={self.fmp_api_key}"
            else:
                url = f"{self.base_url}/{endpoint}/{ticker}?period={period}&limit={limit}&apikey={self.fmp_api_key}"
            
            response = requests.get(url, timeout=30)
            
            if response.ok:
                data = response.json()
                if data_type == 'market' and 'historical' in data:
                    return data['historical'][:limit * 4]  # Get ~5 years of daily data
                elif isinstance(data, list):
                    return data
            
            return []
            
        except Exception as e:
            print(f"❌ Error fetching {data_type} data for {ticker}: {e}")
            return []
    
    def load_company_data(self, ticker: str, company_id: str) -> Dict[str, int]:
        """Load all data for a single company"""
        print(f"📊 Loading data for {ticker}...")
        
        loaded_counts = {
            'income': 0,
            'balance': 0,
            'market': 0
        }
        
        # Load financial statements (5 years = 20 quarters) - Only income and balance
        for statement_type in ['income', 'balance']:
            data = self.fetch_financial_data(ticker, statement_type, 'quarter', 20)
            
            if data:
                for item in data:
                    try:
                        result = self.supabase.table('financial_statements').upsert({
                            'company_id': company_id,
                            'period_end': item.get('date') or item.get('calendarDate'),
                            'period_type': 'quarterly',
                            'statement_type': statement_type,
                            'data': item,
                            'reported_currency': item.get('reportedCurrency', 'USD'),
                            'revenue': item.get('revenue'),
                            'net_income': item.get('netIncome'),
                            'ebitda': item.get('ebitda'),
                            'total_assets': item.get('totalAssets'),
                            'total_liabilities': item.get('totalLiabilities'),
                        }, on_conflict='company_id,period_end,statement_type,period_type').execute()
                        
                        if result.data:
                            loaded_counts[statement_type] += 1
                            
                    except Exception as e:
                        print(f"  ⚠️  Error loading {statement_type} statement: {str(e)[:100]}")
        
        # Load market data (5 years of daily data) - Use existing schema
        market_data = self.fetch_financial_data(ticker, 'market', limit=1000)
        
        if market_data:
            # Batch load market data (100 records at a time for efficiency)
            batch_size = 100
            for i in range(0, len(market_data), batch_size):
                batch = market_data[i:i + batch_size]
                market_records = []
                
                for item in batch:
                    market_records.append({
                        'ticker': ticker,
                        'date': item.get('date'),
                        'open_usd': item.get('open'),
                        'high_usd': item.get('high'),
                        'low_usd': item.get('low'),
                        'close_usd': item.get('close'),
                        'volume': item.get('volume'),
                        'market_cap_usd': item.get('marketCap'),  # If available
                        'shares_outstanding': item.get('sharesOutstanding')  # If available
                    })
                
                try:
                    result = self.supabase.table('market_data_daily').upsert(
                        market_records,
                        on_conflict='ticker,date'
                    ).execute()
                    
                    if result.data:
                        loaded_counts['market'] += len(result.data)
                        
                except Exception as e:
                    print(f"  ⚠️  Error loading market data batch: {str(e)[:100]}")
        
        return loaded_counts
    
    def load_sp500_data_simple(self) -> Dict[str, Any]:
        """Load data for S&P 500 companies (simplified version)"""
        print("🚀 S&P 500 DATA LOADER - SCHEMA COMPATIBLE VERSION")
        print("=" * 60)
        
        self.progress['start_time'] = time.time()
        
        # 1. Setup companies
        existing_companies = self.check_existing_companies()
        companies = self.add_missing_companies(existing_companies)
        
        print(f"\n📋 Ready to load data for {len([t for t in self.sp500_tickers if t in companies])} companies")
        
        # 2. Load data sequentially with progress tracking
        all_results = {
            'success': [],
            'failed': [],
            'total_counts': {'income': 0, 'balance': 0, 'market': 0}
        }
        
        for i, ticker in enumerate(self.sp500_tickers, 1):
            if ticker in companies:
                print(f"\n[{i}/{len(self.sp500_tickers)}] Processing {ticker}...")
                try:
                    counts = self.load_company_data(ticker, companies[ticker])
                    
                    # Update totals
                    for key, value in counts.items():
                        all_results['total_counts'][key] += value
                    
                    all_results['success'].append(ticker)
                    print(f"  ✅ {ticker}: {counts['income']}I, {counts['balance']}B, {counts['market']}M")
                    
                    # Small delay to avoid overwhelming API
                    time.sleep(1)
                    
                except Exception as e:
                    error_msg = f"{ticker}: {str(e)}"
                    all_results['failed'].append(error_msg)
                    print(f"  ❌ {ticker} failed: {e}")
            else:
                print(f"\n[{i}/{len(self.sp500_tickers)}] Skipping {ticker} - not found in companies table")
                all_results['failed'].append(f"{ticker}: Company not found in database")
                
            # Progress update
            elapsed = time.time() - self.progress['start_time']
            progress_pct = (i / len(self.sp500_tickers)) * 100
            print(f"  Progress: {progress_pct:.1f}% - Elapsed: {elapsed:.1f}s")
        
        return all_results
    
    def generate_summary_report(self, results: Dict[str, Any]) -> None:
        """Generate comprehensive summary report"""
        elapsed_time = time.time() - self.progress['start_time']
        
        print("\n" + "=" * 70)
        print("📊 S&P 500 DATA LOADING SUMMARY REPORT")
        print("=" * 70)
        
        print(f"\n⏱️  PERFORMANCE METRICS:")
        print(f"• Total time: {elapsed_time:.1f} seconds ({elapsed_time/60:.1f} minutes)")
        print(f"• Companies processed: {len(results['success'])}/{len(self.sp500_tickers)}")
        print(f"• Success rate: {(len(results['success'])/len(self.sp500_tickers))*100:.1f}%")
        print(f"• Average time per company: {elapsed_time/len(self.sp500_tickers):.1f}s")
        
        print(f"\n📈 DATA LOADED:")
        for data_type, count in results['total_counts'].items():
            print(f"• {data_type.title()} statements: {count:,}")
        
        total_records = sum(results['total_counts'].values())
        print(f"• Total records: {total_records:,}")
        if elapsed_time > 0:
            print(f"• Records per second: {total_records/elapsed_time:.1f}")
        
        if results['failed']:
            print(f"\n❌ FAILED COMPANIES ({len(results['failed'])}):")
            for failure in results['failed'][:10]:  # Show first 10 failures
                print(f"  • {failure}")
            if len(results['failed']) > 10:
                print(f"  ... and {len(results['failed']) - 10} more failures")
        
        print(f"\n✅ SUCCESSFUL COMPANIES ({len(results['success'])}):")
        print(f"  {', '.join(results['success'])}")
        
        print(f"\n🎯 NEXT STEPS:")
        print(f"• Run ETL pipeline to generate analytics tables")
        print(f"• Refresh materialized views to include new companies")
        print(f"• Verify data quality and completeness")
        
        print("\n" + "=" * 70)

def main():
    """Run the S&P 500 data loading process"""
    loader = SP500DataLoaderFixed()
    
    print(f"🎯 Starting S&P 500 data load for {len(loader.sp500_tickers)} companies")
    print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Load all data
    results = loader.load_sp500_data_simple()
    
    # Generate report
    loader.generate_summary_report(results)
    
    return results

if __name__ == "__main__":
    results = main()