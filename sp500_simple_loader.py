#!/usr/bin/env python3
"""
S&P 500 Simple Data Loader
Loads only raw financial data and market data without computed fields
Works with existing TDB database constraints
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
from datetime import datetime
from tdb_context import get_supabase
from typing import List, Dict, Any

class SP500SimpleLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        # Top 10 S&P 500 companies for testing
        self.target_tickers = [
            'NVDA', 'MSFT', 'AMZN', 'META', 'AVGO', 
            'GOOGL', 'GOOG', 'TSLA', 'ORCL', 'LLY'
        ]
        
    def add_companies(self):
        """Add missing companies to the companies table"""
        print("🏢 Adding S&P 500 companies...")
        
        # Get existing companies
        existing_result = self.supabase.table('companies').select('ticker, id').execute()
        existing_tickers = {c['ticker']: c['id'] for c in existing_result.data}
        
        added_count = 0
        company_ids = {}
        
        for ticker in self.target_tickers:
            if ticker in existing_tickers:
                company_ids[ticker] = existing_tickers[ticker]
                print(f"  ✅ {ticker} already exists")
            else:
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
                            'currency': profile.get('currency', 'USD')
                        }
                        
                        result = self.supabase.table('companies').insert(company_data).execute()
                        
                        if result.data:
                            company_ids[ticker] = result.data[0]['id']
                            added_count += 1
                            print(f"  ➕ Added {ticker} - {profile.get('companyName', 'N/A')}")
                    
                    time.sleep(0.2)  # Rate limiting
                        
                except Exception as e:
                    print(f"  ❌ Failed to add {ticker}: {e}")
        
        print(f"✅ Added {added_count} new companies, total available: {len(company_ids)}")
        return company_ids
    
    def load_financial_data(self, ticker: str, company_id: str):
        """Load raw financial data - only what's essential"""
        print(f"📊 Loading financial data for {ticker}...")
        
        loaded_counts = {'income': 0, 'balance': 0}
        
        # Load income statements (simplified)
        try:
            url = f"{self.base_url}/income-statement/{ticker}?period=quarter&limit=20&apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=30)
            
            if response.ok and response.json():
                data = response.json()
                
                for item in data:
                    try:
                        # Only load essential fields, let database handle computed ones
                        result = self.supabase.table('financial_statements').insert({
                            'company_id': company_id,
                            'period_end': item.get('date'),
                            'period_type': 'quarterly',
                            'statement_type': 'income',
                            'data': item,  # Raw JSON data
                            'reported_currency': item.get('reportedCurrency', 'USD')
                        }).execute()
                        
                        if result.data:
                            loaded_counts['income'] += 1
                            
                    except Exception as e:
                        # Skip duplicates and other errors
                        if 'duplicate' not in str(e).lower():
                            print(f"    ⚠️  Income error: {str(e)[:50]}")
        
        except Exception as e:
            print(f"  ❌ Income statement fetch failed: {e}")
        
        # Load balance sheets (simplified)
        try:
            url = f"{self.base_url}/balance-sheet-statement/{ticker}?period=quarter&limit=20&apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=30)
            
            if response.ok and response.json():
                data = response.json()
                
                for item in data:
                    try:
                        result = self.supabase.table('financial_statements').insert({
                            'company_id': company_id,
                            'period_end': item.get('date'),
                            'period_type': 'quarterly',
                            'statement_type': 'balance',
                            'data': item,  # Raw JSON data
                            'reported_currency': item.get('reportedCurrency', 'USD')
                        }).execute()
                        
                        if result.data:
                            loaded_counts['balance'] += 1
                            
                    except Exception as e:
                        # Skip duplicates and other errors
                        if 'duplicate' not in str(e).lower():
                            print(f"    ⚠️  Balance error: {str(e)[:50]}")
        
        except Exception as e:
            print(f"  ❌ Balance sheet fetch failed: {e}")
        
        return loaded_counts
    
    def load_market_data(self, ticker: str):
        """Load market data using existing schema"""
        print(f"📈 Loading market data for {ticker}...")
        
        loaded_count = 0
        
        try:
            url = f"{self.base_url}/historical-price-full/{ticker}?apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=30)
            
            if response.ok and response.json():
                data = response.json()
                
                if 'historical' in data:
                    historical_data = data['historical'][:1000]  # Limit to ~4 years
                    
                    # Batch insert market data
                    batch_size = 100
                    for i in range(0, len(historical_data), batch_size):
                        batch = historical_data[i:i + batch_size]
                        market_records = []
                        
                        for item in batch:
                            market_records.append({
                                'ticker': ticker,
                                'date': item.get('date'),
                                'open_usd': item.get('open'),
                                'high_usd': item.get('high'),
                                'low_usd': item.get('low'),
                                'close_usd': item.get('close'),
                                'volume': item.get('volume')
                            })
                        
                        try:
                            result = self.supabase.table('market_data_daily').upsert(
                                market_records,
                                on_conflict='ticker,date'
                            ).execute()
                            
                            if result.data:
                                loaded_count += len(result.data)
                                
                        except Exception as e:
                            if 'duplicate' not in str(e).lower():
                                print(f"    ⚠️  Market batch error: {str(e)[:50]}")
        
        except Exception as e:
            print(f"  ❌ Market data fetch failed: {e}")
        
        return loaded_count
    
    def run_load(self):
        """Execute the complete loading process"""
        print("🚀 S&P 500 SIMPLE DATA LOADER")
        print("=" * 50)
        print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        start_time = time.time()
        
        # 1. Add companies
        company_ids = self.add_companies()
        
        # 2. Load data for each company
        results = {
            'success': [],
            'failed': [],
            'counts': {'income': 0, 'balance': 0, 'market': 0}
        }
        
        for i, ticker in enumerate(self.target_tickers, 1):
            if ticker in company_ids:
                print(f"\n[{i}/{len(self.target_tickers)}] Processing {ticker}...")
                
                try:
                    # Load financial data
                    financial_counts = self.load_financial_data(ticker, company_ids[ticker])
                    
                    # Load market data
                    market_count = self.load_market_data(ticker)
                    
                    # Update totals
                    results['counts']['income'] += financial_counts['income']
                    results['counts']['balance'] += financial_counts['balance']
                    results['counts']['market'] += market_count
                    
                    results['success'].append(ticker)
                    print(f"  ✅ {ticker}: {financial_counts['income']}I, {financial_counts['balance']}B, {market_count}M")
                    
                    time.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    results['failed'].append(f"{ticker}: {str(e)}")
                    print(f"  ❌ {ticker} failed: {e}")
            else:
                results['failed'].append(f"{ticker}: Not found in companies")
        
        # 3. Generate summary
        elapsed_time = time.time() - start_time
        
        print("\n" + "=" * 60)
        print("📊 LOADING SUMMARY")
        print("=" * 60)
        
        print(f"\n⏱️  PERFORMANCE:")
        print(f"• Total time: {elapsed_time:.1f} seconds")
        print(f"• Success rate: {len(results['success'])}/{len(self.target_tickers)} ({100*len(results['success'])/len(self.target_tickers):.1f}%)")
        
        print(f"\n📈 DATA LOADED:")
        total_records = 0
        for data_type, count in results['counts'].items():
            print(f"• {data_type.title()}: {count:,}")
            total_records += count
        print(f"• Total records: {total_records:,}")
        
        print(f"\n✅ SUCCESSFUL: {', '.join(results['success'])}")
        
        if results['failed']:
            print(f"\n❌ FAILED: {len(results['failed'])}")
            for failure in results['failed']:
                print(f"  • {failure}")
        
        print(f"\n🎯 NEXT STEPS:")
        print(f"• Run ETL pipeline to compute analytics")
        print(f"• Refresh materialized views")
        print(f"• Scale to full S&P 500 (500 companies)")
        
        return results

def main():
    loader = SP500SimpleLoader()
    return loader.run_load()

if __name__ == "__main__":
    results = main()