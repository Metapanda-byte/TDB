#!/usr/bin/env python3
"""
S&P 500 Market Data Loader for Remaining 257 Companies
Loads historical market price data for companies that only have financial data
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime, timedelta
import pandas as pd
from typing import List, Dict, Tuple

class SP500MarketDataLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        # Get companies that need market data (completeness score 4/10)
        self.companies_needing_market_data = self.get_companies_needing_market_data()
        
    def get_companies_needing_market_data(self) -> List[Tuple[str, str, str]]:
        """Get companies that have financial data but no market data"""
        print("🔍 IDENTIFYING COMPANIES NEEDING MARKET DATA")
        print("=" * 70)
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker, name').execute()
        
        companies_needing_data = []
        
        for company in companies.data:
            company_id = company['id']
            ticker = company['ticker']
            name = company['name']
            
            # Check if has financial data
            financial_data = self.supabase.table('financial_statements') \
                .select('company_id') \
                .eq('company_id', company_id) \
                .limit(1) \
                .execute()
            
            # Check if has market data
            market_data = self.supabase.table('market_data') \
                .select('company_id') \
                .eq('company_id', company_id) \
                .limit(1) \
                .execute()
            
            # If has financial but no market data, add to list
            if financial_data.data and not market_data.data:
                companies_needing_data.append((ticker, company_id, name))
        
        print(f"📊 Found {len(companies_needing_data)} companies needing market data")
        
        # Show sample
        print(f"📋 Sample companies:")
        for ticker, _, name in companies_needing_data[:10]:
            short_name = name[:30] + ".." if len(name) > 32 else name
            print(f"   • {ticker:<6} {short_name}")
        
        if len(companies_needing_data) > 10:
            print(f"   ... and {len(companies_needing_data) - 10} more")
            
        return companies_needing_data
    
    def load_market_data_for_company(self, ticker: str, company_id: str) -> Dict[str, int]:
        """Load historical market data for a single company"""
        
        # Load 5 years of daily market data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=5*365)  # 5 years
        
        start_date_str = start_date.strftime('%Y-%m-%d')
        end_date_str = end_date.strftime('%Y-%m-%d')
        
        url = f"{self.base_url}/historical-price-full/{ticker}"
        params = {
            'from': start_date_str,
            'to': end_date_str,
            'apikey': self.fmp_api_key
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            
            if not response.ok:
                return {'error': f"API error: {response.status_code}"}
            
            data = response.json()
            
            if not data or 'historical' not in data:
                return {'error': 'No historical data returned'}
            
            historical_data = data['historical']
            
            if not historical_data:
                return {'error': 'Empty historical data'}
            
            print(f"      📊 Retrieved {len(historical_data)} market data records")
            
            # Process and insert market data
            inserted_records = 0
            batch_size = 100
            
            for i in range(0, len(historical_data), batch_size):
                batch = historical_data[i:i + batch_size]
                batch_records = []
                
                for record in batch:
                    try:
                        market_record = {
                            'company_id': company_id,
                            'date': record.get('date'),
                            'open': float(record.get('open', 0)) if record.get('open') else None,
                            'high': float(record.get('high', 0)) if record.get('high') else None,
                            'low': float(record.get('low', 0)) if record.get('low') else None,
                            'close': float(record.get('close', 0)) if record.get('close') else None,
                            'adjusted_close': float(record.get('adjClose', 0)) if record.get('adjClose') else None,
                            'volume': int(record.get('volume', 0)) if record.get('volume') else None,
                            'unadjusted_volume': int(record.get('unadjustedVolume', 0)) if record.get('unadjustedVolume') else None,
                            'change': float(record.get('change', 0)) if record.get('change') else None,
                            'change_percent': float(record.get('changePercent', 0)) if record.get('changePercent') else None,
                            'vwap': float(record.get('vwap', 0)) if record.get('vwap') else None,
                            'label': record.get('label'),
                            'change_over_time': float(record.get('changeOverTime', 0)) if record.get('changeOverTime') else None
                        }
                        batch_records.append(market_record)
                    except Exception as e:
                        print(f"        ⚠️ Record processing error: {str(e)[:40]}")
                        continue
                
                if batch_records:
                    try:
                        # Use upsert to handle any duplicates
                        result = self.supabase.table('market_data').upsert(
                            batch_records, 
                            on_conflict='company_id,date'
                        ).execute()
                        
                        if result.data:
                            inserted_records += len(result.data)
                            
                    except Exception as e:
                        if 'duplicate' not in str(e).lower() and 'conflict' not in str(e).lower():
                            print(f"        ⚠️ Batch insert error: {str(e)[:40]}")
            
            return {'inserted': inserted_records, 'total_retrieved': len(historical_data)}
            
        except Exception as e:
            return {'error': f"Request error: {str(e)[:50]}"}
    
    def run_market_data_loading(self):
        """Load market data for all companies needing it"""
        print(f"\n🚀 STARTING MARKET DATA LOADING")
        print("=" * 70)
        print(f"📊 Target: {len(self.companies_needing_market_data)} companies")
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"⏱️ Estimated time: {len(self.companies_needing_market_data) * 2 / 60:.1f} minutes")
        
        if not self.companies_needing_market_data:
            print("✅ No companies need market data loading!")
            return
        
        start_time = time.time()
        results = {
            'success': [],
            'failed': [],
            'total_records_inserted': 0,
            'total_api_calls': 0
        }
        
        for i, (ticker, company_id, name) in enumerate(self.companies_needing_market_data, 1):
            progress = (i / len(self.companies_needing_market_data)) * 100
            elapsed = time.time() - start_time
            rate = i / elapsed * 60 if elapsed > 0 else 0
            eta_minutes = (len(self.companies_needing_market_data) - i) / rate if rate > 0 else 0
            
            print(f"\n[{i:3}/{len(self.companies_needing_market_data)}] 📊 Loading {ticker} ({progress:5.1f}%)")
            print(f"      Company: {name[:50]}...")
            print(f"      Rate: {rate:.1f}/min, ETA: {eta_minutes:.1f} min")
            sys.stdout.flush()
            
            # Load market data
            load_result = self.load_market_data_for_company(ticker, company_id)
            results['total_api_calls'] += 1
            
            if 'error' in load_result:
                results['failed'].append(ticker)
                print(f"      ❌ {ticker}: {load_result['error']}")
            else:
                results['success'].append(ticker)
                results['total_records_inserted'] += load_result.get('inserted', 0)
                print(f"      ✅ {ticker}: {load_result.get('inserted', 0):,} records inserted")
            
            # Progress checkpoints
            if i % 10 == 0:
                elapsed_mins = elapsed / 60
                print(f"\n📊 CHECKPOINT ({i}/{len(self.companies_needing_market_data)}):")
                print(f"   ⏱️ Time: {elapsed_mins:.1f} min, Rate: {rate:.1f}/min")
                print(f"   ✅ Success: {len(results['success'])}, ❌ Failed: {len(results['failed'])}")
                print(f"   📈 Records inserted: {results['total_records_inserted']:,}")
                sys.stdout.flush()
            
            # Rate limiting to respect API limits
            time.sleep(1.2)  # ~50 calls per minute
        
        # Final summary
        total_time = time.time() - start_time
        success_rate = (len(results['success']) / len(self.companies_needing_market_data)) * 100
        
        print(f"\n" + "=" * 80)
        print(f"🎉 MARKET DATA LOADING COMPLETE!")
        print(f"=" * 80)
        print(f"⏱️ Total time: {total_time/60:.1f} minutes")
        print(f"📊 Companies processed: {len(self.companies_needing_market_data)}")
        print(f"✅ Success rate: {len(results['success'])}/{len(self.companies_needing_market_data)} ({success_rate:.1f}%)")
        print(f"📈 Total market records loaded: {results['total_records_inserted']:,}")
        print(f"🌐 API calls made: {results['total_api_calls']:,}")
        
        if results['success']:
            print(f"\n✅ SUCCESSFUL COMPANIES ({len(results['success'])}):")
            # Show first 20, then summary
            for ticker in results['success'][:20]:
                print(f"   • {ticker}")
            if len(results['success']) > 20:
                print(f"   ... and {len(results['success']) - 20} more")
        
        if results['failed']:
            print(f"\n❌ FAILED COMPANIES ({len(results['failed'])}):")
            for ticker in results['failed']:
                print(f"   • {ticker}")
        
        print(f"\n🎯 NEXT STEPS:")
        print(f"• Run market data processing (market_data → market_data_daily)")
        print(f"• Run analytics ETL for companies with complete data")
        print(f"• Update pipeline monitoring to verify progress")
        
        sys.stdout.flush()
        return results

def main():
    """Main execution function"""
    print("🚀 S&P 500 MARKET DATA LOADER")
    print("Loading historical market data for companies with missing market data")
    print("=" * 80)
    
    loader = SP500MarketDataLoader()
    results = loader.run_market_data_loading()
    
    return results

if __name__ == "__main__":
    results = main()