#!/usr/bin/env python3
"""
Market Data Processor - Transform market_data to market_data_daily
Processes raw company_id based market data to ticker-based daily market data
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime
import time
from typing import Dict

class MarketDataProcessor:
    def __init__(self):
        self.supabase = get_supabase()
        print("🔄 MARKET DATA PROCESSOR - RAW TO DAILY TRANSFORMATION")
        print("=" * 80)
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    def get_companies_needing_processing(self):
        """Find companies with market_data but no market_data_daily"""
        print("\n🔍 IDENTIFYING COMPANIES NEEDING MARKET PROCESSING")
        print("-" * 60)
        
        # Get all companies
        all_companies = self.supabase.table('companies').select('id, ticker, name').execute()
        id_to_ticker = {c['id']: c['ticker'] for c in all_companies.data}
        ticker_to_id = {c['ticker']: c['id'] for c in all_companies.data}
        
        # Get companies with raw market data
        raw_market_companies = set()
        offset = 0
        batch_size = 1000
        
        while True:
            batch = self.supabase.table('market_data').select('company_id').range(offset, offset + batch_size - 1).execute()
            if not batch.data:
                break
                
            batch_ids = set([r['company_id'] for r in batch.data])
            raw_market_companies.update(batch_ids)
            
            if len(batch.data) < batch_size:
                break
            offset += batch_size
        
        # Get companies with processed market data
        processed_tickers = set()
        processed_data = self.supabase.table('market_data_daily').select('ticker').execute()
        processed_tickers = set([r['ticker'] for r in processed_data.data])
        
        # Find companies needing processing
        companies_needing_processing = []
        for company_id in raw_market_companies:
            ticker = id_to_ticker.get(company_id)
            if ticker and ticker not in processed_tickers:
                name = next((c['name'] for c in all_companies.data if c['id'] == company_id), 'Unknown')
                companies_needing_processing.append((ticker, company_id, name))
        
        print(f"📊 Companies with raw market data: {len(raw_market_companies)}")
        print(f"📊 Companies with processed market data: {len(processed_tickers)}")
        print(f"⏳ Companies needing processing: {len(companies_needing_processing)}")
        
        return companies_needing_processing, id_to_ticker
    
    def process_company_market_data(self, ticker: str, company_id: str) -> Dict[str, int]:
        """Process market data for a single company"""
        
        # Get all raw market data for this company
        raw_data = self.supabase.table('market_data').select('*').eq('company_id', company_id).execute()
        
        if not raw_data.data:
            return {'error': 'No raw market data found'}
        
        # Transform to daily format
        processed_records = []
        for record in raw_data.data:
            try:
                daily_record = {
                    'ticker': ticker,
                    'date': record.get('date'),
                    'open': record.get('open'),
                    'high': record.get('high'),
                    'low': record.get('low'),
                    'close': record.get('close'),
                    # 'adjusted_close': record.get('adjusted_close'),  # Column not in table yet
                    'volume': record.get('volume'),
                    'unadjusted_volume': record.get('unadjusted_volume'),
                    'change': record.get('change'),
                    'change_percent': record.get('change_percent'),
                    'vwap': record.get('vwap'),
                    'label': record.get('label'),
                    'change_over_time': record.get('change_over_time')
                }
                
                # Only add records with valid date and close price
                if daily_record['date'] and daily_record['close'] is not None:
                    processed_records.append(daily_record)
                    
            except Exception as e:
                continue
        
        if not processed_records:
            return {'error': 'No valid records to process'}
        
        # Insert processed data in batches
        inserted_count = 0
        batch_size = 100
        
        for i in range(0, len(processed_records), batch_size):
            batch = processed_records[i:i + batch_size]
            
            try:
                result = self.supabase.table('market_data_daily').upsert(
                    batch, 
                    on_conflict='ticker,date'
                ).execute()
                
                if result.data:
                    inserted_count += len(result.data)
                    
            except Exception as e:
                if 'duplicate' not in str(e).lower() and 'conflict' not in str(e).lower():
                    print(f"        ⚠️ Batch insert error: {str(e)[:50]}")
        
        return {
            'inserted': inserted_count,
            'processed': len(processed_records),
            'success': True
        }
    
    def run_market_processing(self):
        """Process all companies needing market data transformation"""
        companies_to_process, id_to_ticker = self.get_companies_needing_processing()
        
        if not companies_to_process:
            print("\n🎉 ALL COMPANIES ALREADY HAVE PROCESSED MARKET DATA!")
            return {'status': 'already_complete'}
        
        print(f"\n🚀 STARTING MARKET DATA PROCESSING")
        print("=" * 80)
        print(f"📊 Target: {len(companies_to_process)} companies")
        print(f"⏱️ Estimated time: {len(companies_to_process) * 0.5 / 60:.1f} minutes")
        
        start_time = time.time()
        results = {
            'success': [],
            'failed': [],
            'total_records_processed': 0
        }
        
        for i, (ticker, company_id, name) in enumerate(companies_to_process, 1):
            progress = (i / len(companies_to_process)) * 100
            elapsed = time.time() - start_time
            rate = i / elapsed * 60 if elapsed > 0 else 0
            eta_minutes = (len(companies_to_process) - i) / rate if rate > 0 else 0
            
            print(f"\n[{i:3}/{len(companies_to_process)}] 🔄 Processing {ticker} ({progress:5.1f}%)")
            print(f"      Company: {name[:45]}...")
            print(f"      Rate: {rate:.1f}/min, ETA: {eta_minutes:.1f} min")
            sys.stdout.flush()
            
            # Process market data
            process_result = self.process_company_market_data(ticker, company_id)
            
            if process_result.get('success'):
                results['success'].append(ticker)
                results['total_records_processed'] += process_result.get('inserted', 0)
                print(f"      ✅ {ticker}: {process_result.get('inserted', 0):,} daily records created")
            else:
                results['failed'].append(ticker)
                error_msg = process_result.get('error', 'Unknown error')
                print(f"      ❌ {ticker}: {error_msg}")
            
            # Progress checkpoints
            if i % 20 == 0:
                elapsed_mins = elapsed / 60
                success_rate = (len(results['success']) / i) * 100
                print(f"\n📊 CHECKPOINT ({i}/{len(companies_to_process)}):")
                print(f"   ⏱️ Time: {elapsed_mins:.1f} min, Rate: {rate:.1f}/min")
                print(f"   ✅ Success: {len(results['success'])} ({success_rate:.1f}%)")
                print(f"   📈 Records processed: {results['total_records_processed']:,}")
                sys.stdout.flush()
        
        # Final summary
        total_time = time.time() - start_time
        success_rate = (len(results['success']) / len(companies_to_process)) * 100
        
        print(f"\n" + "=" * 90)
        print(f"🎉 MARKET DATA PROCESSING COMPLETE!")
        print(f"=" * 90)
        print(f"⏱️ Total time: {total_time/60:.1f} minutes")
        print(f"✅ Success rate: {len(results['success'])}/{len(companies_to_process)} ({success_rate:.1f}%)")
        print(f"📈 Total daily records created: {results['total_records_processed']:,}")
        
        if results['success']:
            print(f"\n✅ SUCCESSFULLY PROCESSED ({len(results['success'])}):")
            for i in range(0, len(results['success']), 10):
                chunk = results['success'][i:i+10]
                print(f"   {', '.join(chunk)}")
        
        if results['failed']:
            print(f"\n❌ PROCESSING FAILURES ({len(results['failed'])}):")
            for ticker in results['failed']:
                print(f"   • {ticker}")
        
        return results

def main():
    """Main execution for market data processing"""
    processor = MarketDataProcessor()
    return processor.run_market_processing()

if __name__ == "__main__":
    results = main()