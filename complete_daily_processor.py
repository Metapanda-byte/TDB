#!/usr/bin/env python3
"""
Complete Daily Processor - Process ALL companies raw→daily
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import time

class CompleteDailyProcessor:
    def __init__(self):
        self.supabase = get_supabase()
        
    def process_all_to_daily(self):
        """Process ALL companies from raw market_data to market_data_daily"""
        print("🔄 COMPLETE DAILY PROCESSOR - ALL 499 COMPANIES")
        print("=" * 80)
        
        # Get all companies with market data
        companies = self.supabase.table('companies').select('id, ticker').execute()
        
        # Check which already have daily data
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        daily_tickers = set([r['ticker'] for r in daily_data.data])
        
        # Get companies that need daily processing
        companies_to_process = []
        for company in companies.data:
            if company['ticker'] not in daily_tickers:
                companies_to_process.append(company)
        
        print(f"Total companies: {len(companies.data)}")
        print(f"Already have daily data: {len(daily_tickers)}")
        print(f"Need daily processing: {len(companies_to_process)}")
        print()
        
        if len(companies_to_process) == 0:
            print("✅ All companies already have daily data!")
            return
        
        processed_count = 0
        error_count = 0
        
        # Process all companies
        for i, company in enumerate(companies_to_process, 1):
            ticker = company['ticker']
            company_id = company['id']
            
            # Show progress
            if i % 25 == 1:
                print(f"\n[{i:3}-{min(i+24, len(companies_to_process)):3}/{len(companies_to_process)}]")
            
            print(f"{ticker}: ", end="", flush=True)
            
            # Get raw market data for this company
            market_data = self.supabase.table('market_data').select('*').eq('company_id', company_id).execute()
            
            if market_data.data:
                # Convert to daily format using correct schema
                daily_records = []
                
                for record in market_data.data:
                    daily_record = {
                        'ticker': ticker,
                        'date': record.get('date'),
                        'open_usd': record.get('open'),
                        'high_usd': record.get('high'),
                        'low_usd': record.get('low'),
                        'close_usd': record.get('close'),
                        'volume': record.get('volume'),
                        'market_cap_usd': None,  # Will be populated later
                        'shares_outstanding': None
                    }
                    
                    # Only include records with essential data
                    if daily_record['date'] and daily_record['close_usd']:
                        daily_records.append(daily_record)
                
                if daily_records:
                    # Insert in batches of 500
                    batch_size = 500
                    total_inserted = 0
                    
                    for j in range(0, len(daily_records), batch_size):
                        batch = daily_records[j:j+batch_size]
                        try:
                            result = self.supabase.table('market_data_daily').upsert(
                                batch,
                                on_conflict='ticker,date'
                            ).execute()
                            if result.data:
                                total_inserted += len(result.data)
                        except Exception as e:
                            print(f"E", end="", flush=True)
                    
                    if total_inserted > 0:
                        print(f"✅({total_inserted})", end="", flush=True)
                        processed_count += 1
                    else:
                        print("❌", end="", flush=True)
                        error_count += 1
                else:
                    print("⚠️", end="", flush=True)
            else:
                print("0", end="", flush=True)
            
            # Progress summary every 50 companies
            if i % 50 == 0:
                print(f"\n\n📊 Progress: {processed_count}/{i} successful, {error_count} errors")
                
                # Check current daily coverage
                current_daily = self.supabase.table('market_data_daily').select('ticker').execute()
                current_tickers = len(set([r['ticker'] for r in current_daily.data]))
                print(f"   Total daily coverage: {current_tickers}/500 companies")
        
        # Final summary
        print(f"\n\n{'='*80}")
        print(f"✅ DAILY PROCESSING COMPLETE!")
        print(f"   Successfully processed: {processed_count}")
        print(f"   Errors: {error_count}")
        
        # Final verification
        final_daily = self.supabase.table('market_data_daily').select('ticker').execute()
        final_tickers = len(set([r['ticker'] for r in final_daily.data]))
        print(f"   FINAL daily coverage: {final_tickers}/500 companies ({final_tickers/5:.1f}%)")
        
        return final_tickers

def main():
    processor = CompleteDailyProcessor()
    result = processor.process_all_to_daily()
    
    print(f"\n🎯 Next: Financial statements loading...")

if __name__ == "__main__":
    main()