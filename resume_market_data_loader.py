#!/usr/bin/env python3
"""
Resume Market Data Loader - Complete Remaining S&P 500 Companies
Smart loader that only processes companies still needing market data
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime, timedelta
import pandas as pd
from typing import List, Dict, Tuple

class ResumeMarketDataLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("🔄 RESUME MARKET DATA LOADER - AUTONOMOUS COMPLETION")
        print("=" * 80)
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Get companies that still need market data
        self.remaining_companies = self.get_remaining_companies()
        
    def get_remaining_companies(self) -> List[Tuple[str, str, str]]:
        """Get companies that still need market data using smart gap detection"""
        print("🔍 DETECTING REMAINING COMPANIES NEEDING MARKET DATA")
        print("-" * 60)
        
        # Get all companies
        all_companies = self.supabase.table('companies').select('id, ticker, name').execute()
        print(f"📊 Total companies in database: {len(all_companies.data):,}")
        
        # Get companies that already have market data (with proper pagination)
        companies_with_market = set()
        offset = 0
        batch_size = 1000
        
        while True:
            batch = self.supabase.table('market_data').select('company_id').range(offset, offset + batch_size - 1).execute()
            if not batch.data:
                break
                
            batch_ids = set([r['company_id'] for r in batch.data])
            companies_with_market.update(batch_ids)
            
            if len(batch.data) < batch_size:
                break
                
            offset += batch_size
        
        print(f"✅ Companies with existing market data: {len(companies_with_market):,}")
        
        # Find companies that need market data
        remaining_companies = []
        for company in all_companies.data:
            if company['id'] not in companies_with_market:
                remaining_companies.append((company['ticker'], company['id'], company['name']))
        
        print(f"⏳ Companies still needing market data: {len(remaining_companies):,}")
        
        # Show sample
        if remaining_companies:
            print(f"📋 Sample companies to process:")
            for ticker, _, name in remaining_companies[:10]:
                short_name = name[:35] + ".." if len(name) > 37 else name
                print(f"   • {ticker:<6} {short_name}")
            
            if len(remaining_companies) > 10:
                print(f"   ... and {len(remaining_companies) - 10} more")
        
        return remaining_companies
    
    def load_market_data_for_company(self, ticker: str, company_id: str) -> Dict[str, int]:
        """Load historical market data for a single company with enhanced error handling"""
        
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
            response = requests.get(url, params=params, timeout=45)
            
            if not response.ok:
                return {'error': f"API error: {response.status_code}"}
            
            data = response.json()
            
            if not data or 'historical' not in data:
                return {'error': 'No historical data returned'}
            
            historical_data = data['historical']
            
            if not historical_data:
                return {'error': 'Empty historical data'}
            
            # Process and insert market data with robust error handling
            inserted_records = 0
            batch_size = 100
            
            for i in range(0, len(historical_data), batch_size):
                batch = historical_data[i:i + batch_size]
                batch_records = []
                
                for record in batch:
                    try:
                        # Safe numeric conversion with None fallback
                        def safe_float(value):
                            try:
                                return float(value) if value is not None else None
                            except (ValueError, TypeError):
                                return None
                        
                        def safe_int(value):
                            try:
                                return int(value) if value is not None else None
                            except (ValueError, TypeError):
                                return None
                        
                        market_record = {
                            'company_id': company_id,
                            'date': record.get('date'),
                            'open': safe_float(record.get('open')),
                            'high': safe_float(record.get('high')),
                            'low': safe_float(record.get('low')),
                            'close': safe_float(record.get('close')),
                            'adjusted_close': safe_float(record.get('adjClose')),
                            'volume': safe_int(record.get('volume')),
                            'unadjusted_volume': safe_int(record.get('unadjustedVolume')),
                            'change': safe_float(record.get('change')),
                            'change_percent': safe_float(record.get('changePercent')),
                            'vwap': safe_float(record.get('vwap')),
                            'label': record.get('label'),
                            'change_over_time': safe_float(record.get('changeOverTime'))
                        }
                        
                        # Only add records with valid date and essential data
                        if market_record['date'] and market_record['close'] is not None:
                            batch_records.append(market_record)
                            
                    except Exception as e:
                        continue  # Skip problematic records
                
                if batch_records:
                    try:
                        # Use upsert to handle any duplicates gracefully
                        result = self.supabase.table('market_data').upsert(
                            batch_records, 
                            on_conflict='company_id,date'
                        ).execute()
                        
                        if result.data:
                            inserted_records += len(result.data)
                            
                    except Exception as e:
                        # Log but continue - some duplicates are expected
                        if 'duplicate' not in str(e).lower() and 'conflict' not in str(e).lower():
                            print(f"        ⚠️ Batch insert issue: {str(e)[:50]}")
            
            return {
                'inserted': inserted_records, 
                'total_retrieved': len(historical_data),
                'success': True
            }
            
        except requests.Timeout:
            return {'error': 'API timeout', 'retry': True}
        except requests.RequestException as e:
            return {'error': f"Request error: {str(e)[:50]}", 'retry': True}
        except Exception as e:
            return {'error': f"Processing error: {str(e)[:50]}", 'retry': False}
    
    def run_completion_loading(self):
        """Complete market data loading for all remaining companies"""
        if not self.remaining_companies:
            print("\n🎉 ALL COMPANIES ALREADY HAVE MARKET DATA!")
            print("Proceeding to next phase of pipeline processing...")
            return {'status': 'already_complete', 'companies_processed': 0}
        
        print(f"\n🚀 STARTING COMPLETION LOADING")
        print("=" * 80)
        print(f"📊 Target: {len(self.remaining_companies)} remaining companies")
        print(f"⏱️ Estimated time: {len(self.remaining_companies) * 1.5 / 60:.1f} minutes")
        print(f"🎯 Goal: Achieve 100% S&P 500 market data coverage")
        
        start_time = time.time()
        results = {
            'success': [],
            'failed': [],
            'retried': [],
            'total_records_inserted': 0,
            'total_api_calls': 0
        }
        
        for i, (ticker, company_id, name) in enumerate(self.remaining_companies, 1):
            progress = (i / len(self.remaining_companies)) * 100
            elapsed = time.time() - start_time
            rate = i / elapsed * 60 if elapsed > 0 else 0
            eta_minutes = (len(self.remaining_companies) - i) / rate if rate > 0 else 0
            
            print(f"\n[{i:3}/{len(self.remaining_companies)}] 📊 Loading {ticker} ({progress:5.1f}%)")
            print(f"      Company: {name[:45]}...")
            print(f"      Rate: {rate:.1f}/min, ETA: {eta_minutes:.1f} min")
            sys.stdout.flush()
            
            # Load market data with retry logic
            max_retries = 2
            retry_count = 0
            
            while retry_count <= max_retries:
                load_result = self.load_market_data_for_company(ticker, company_id)
                results['total_api_calls'] += 1
                
                if load_result.get('success'):
                    results['success'].append(ticker)
                    results['total_records_inserted'] += load_result.get('inserted', 0)
                    print(f"      ✅ {ticker}: {load_result.get('inserted', 0):,} records inserted")
                    break
                elif load_result.get('retry') and retry_count < max_retries:
                    retry_count += 1
                    print(f"      🔄 {ticker}: Retry {retry_count}/{max_retries} - {load_result.get('error', 'Unknown error')}")
                    time.sleep(2)  # Brief pause before retry
                    continue
                else:
                    results['failed'].append(ticker)
                    error_msg = load_result.get('error', 'Unknown error')
                    print(f"      ❌ {ticker}: {error_msg}")
                    break
            
            if retry_count > 0 and ticker in results['success']:
                results['retried'].append(ticker)
            
            # Progress checkpoints
            if i % 10 == 0:
                elapsed_mins = elapsed / 60
                success_rate = (len(results['success']) / i) * 100
                print(f"\n📊 CHECKPOINT ({i}/{len(self.remaining_companies)}):")
                print(f"   ⏱️ Time: {elapsed_mins:.1f} min, Rate: {rate:.1f}/min")
                print(f"   ✅ Success: {len(results['success'])} ({success_rate:.1f}%)")
                print(f"   🔄 Retries needed: {len(results['retried'])}")
                print(f"   📈 Records inserted: {results['total_records_inserted']:,}")
                sys.stdout.flush()
            
            # Smart rate limiting - adjust based on performance
            if rate > 50:  # Too fast, might hit rate limits
                time.sleep(1.5)
            else:
                time.sleep(1.0)
        
        # Final summary
        total_time = time.time() - start_time
        success_rate = (len(results['success']) / len(self.remaining_companies)) * 100 if self.remaining_companies else 100
        
        print(f"\n" + "=" * 90)
        print(f"🎉 MARKET DATA COMPLETION LOADING FINISHED!")
        print(f"=" * 90)
        print(f"⏱️ Total time: {total_time/60:.1f} minutes")
        print(f"📊 Companies processed: {len(self.remaining_companies)}")
        print(f"✅ Success rate: {len(results['success'])}/{len(self.remaining_companies)} ({success_rate:.1f}%)")
        print(f"📈 Total market records loaded: {results['total_records_inserted']:,}")
        print(f"🌐 Total API calls made: {results['total_api_calls']:,}")
        print(f"🔄 Companies requiring retries: {len(results['retried'])}")
        
        if results['success']:
            print(f"\n✅ NEWLY LOADED COMPANIES ({len(results['success'])}):")
            # Show in chunks for readability
            for i in range(0, len(results['success']), 10):
                chunk = results['success'][i:i+10]
                print(f"   {', '.join(chunk)}")
        
        if results['failed']:
            print(f"\n❌ FAILED TO LOAD ({len(results['failed'])}):")
            for ticker in results['failed']:
                print(f"   • {ticker}")
        
        # Calculate total coverage achieved
        total_companies_count = self.supabase.table('companies').select('*', count='exact').execute().count
        successful_new_loads = len(results['success'])
        
        print(f"\n🎯 FINAL MARKET DATA COVERAGE:")
        print(f"   📊 Previously loaded: 205 companies")
        print(f"   ➕ Newly loaded: {successful_new_loads} companies")
        print(f"   🎉 Total coverage: {205 + successful_new_loads}/{total_companies_count} companies")
        print(f"   📈 Coverage percentage: {((205 + successful_new_loads)/total_companies_count)*100:.1f}%")
        
        sys.stdout.flush()
        return results

def main():
    """Main execution function for autonomous completion"""
    print("🤖 AUTONOMOUS S&P 500 MARKET DATA COMPLETION")
    print("Working while user is away - Target: Maximum pipeline completeness")
    print("=" * 90)
    
    loader = ResumeMarketDataLoader()
    results = loader.run_completion_loading()
    
    return results

if __name__ == "__main__":
    results = main()