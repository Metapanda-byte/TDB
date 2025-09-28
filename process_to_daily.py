#!/usr/bin/env python3
"""
Process Market Data to Daily Format
Converts market_data records to market_data_daily using CORRECT schema
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime

class MarketDataProcessor:
    def __init__(self):
        self.supabase = get_supabase()
        
    def process_market_to_daily(self):
        """Process market_data records into market_data_daily format"""
        print("🔄 PROCESSING MARKET DATA TO DAILY FORMAT")
        print("=" * 80)
        
        # Get companies that need daily processing
        all_companies = self.supabase.table('companies').select('id, ticker').execute()
        daily_tickers = self.supabase.table('market_data_daily').select('ticker').execute()
        daily_set = set([r['ticker'] for r in daily_tickers.data])
        
        companies_needing_daily = []
        for company in all_companies.data:
            if company['ticker'] not in daily_set:
                companies_needing_daily.append(company)
        
        print(f"Companies needing daily processing: {len(companies_needing_daily)}")
        
        processed_count = 0
        
        # Process all companies that need daily data
        for i, company in enumerate(companies_needing_daily, 1):
            ticker = company['ticker']
            company_id = company['id']
            
            print(f"[{i}/{len(companies_needing_daily)}] Processing {ticker}...")
            
            # Get market data for this company
            market_data = self.supabase.table('market_data').select('*').eq('company_id', company_id).execute()
            
            if market_data.data:
                # Convert to daily format using CORRECT schema
                daily_records = []
                
                for record in market_data.data:
                    # Use the correct market_data_daily schema with *_usd columns
                    daily_record = {
                        'ticker': ticker,
                        'date': record.get('date'),
                        'open_usd': record.get('open'),
                        'high_usd': record.get('high'),
                        'low_usd': record.get('low'),
                        'close_usd': record.get('close'),
                        'volume': record.get('volume'),
                        # Optional fields from market_data that we can include
                        'market_cap_usd': None,  # Will need to be calculated separately
                        'shares_outstanding': None  # Will need to be fetched separately
                    }
                    
                    # Only include records with essential data
                    if daily_record['date'] and daily_record['close_usd']:
                        daily_records.append(daily_record)
                
                if daily_records:
                    # Insert in batches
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
                            print(f"     Warning: {str(e)[:50]}")
                    
                    print(f"     ✅ {ticker}: {total_inserted:,} daily records created")
                    if total_inserted > 0:
                        processed_count += 1
                else:
                    print(f"     ⚠️ {ticker}: No valid data to process")
            else:
                print(f"     ⚠️ {ticker}: No market data found")
        
        print(f"\n✅ PROCESSING COMPLETE:")
        print(f"   Successfully processed: {processed_count}/100 companies")
        print(f"   Remaining to process: {max(0, len(companies_needing_daily) - 100)}")
        
        # Get updated status
        updated_daily = self.supabase.table('market_data_daily').select('ticker').execute()
        updated_count = len(set([r['ticker'] for r in updated_daily.data]))
        
        print(f"   Total companies with daily data: {updated_count}/500")
        
        return processed_count

def main():
    processor = MarketDataProcessor()
    processor.process_market_to_daily()

if __name__ == "__main__":
    main()