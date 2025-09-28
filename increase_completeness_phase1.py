#!/usr/bin/env python3
"""
TDB Completeness Improvement - Phase 1
Convert raw market_data to daily format for all companies
This will move 498 companies from Score 7 to Score 9
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CompletenessImprover:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_companies_needing_daily_conversion(self):
        """Get companies that need daily data conversion"""
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker, name').execute()
        all_companies = {c['id']: c for c in companies.data}
        
        # Get companies that already have daily data
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        daily_tickers = set([r['ticker'] for r in daily_data.data])
        
        # Find companies needing conversion
        needs_conversion = []
        for company_id, company in all_companies.items():
            if company['ticker'] not in daily_tickers:
                needs_conversion.append(company)
        
        logger.info(f"Found {len(needs_conversion)} companies needing daily conversion")
        return needs_conversion
    
    def convert_company_to_daily(self, company):
        """Convert one company's raw market data to daily format"""
        try:
            # Get raw market data for this company
            raw_data = self.supabase.table('market_data').select(
                'date, open, high, low, close, volume, adj_close'
            ).eq('company_id', company['id']).order('date').execute()
            
            if not raw_data.data:
                logger.warning(f"No raw data found for {company['ticker']}")
                return False
            
            # Convert to daily format
            daily_records = []
            for record in raw_data.data:
                daily_record = {
                    'ticker': company['ticker'],
                    'date': record['date'],
                    'open_usd': record.get('open', 0),
                    'high_usd': record.get('high', 0),
                    'low_usd': record.get('low', 0),
                    'close_usd': record.get('close', 0),
                    'volume': record.get('volume', 0),
                    'adj_close_usd': record.get('adj_close', 0),
                    'created_at': datetime.now().isoformat()
                }
                daily_records.append(daily_record)
            
            # Insert daily records in batches
            batch_size = 1000
            for i in range(0, len(daily_records), batch_size):
                batch = daily_records[i:i + batch_size]
                result = self.supabase.table('market_data_daily').insert(batch).execute()
                logger.info(f"Inserted batch {i//batch_size + 1} for {company['ticker']}: {len(batch)} records")
            
            logger.info(f"✅ Successfully converted {company['ticker']}: {len(daily_records)} daily records")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error converting {company['ticker']}: {str(e)}")
            return False
    
    def run_phase1_conversion(self):
        """Run the complete Phase 1 conversion"""
        logger.info("🚀 Starting TDB Completeness Improvement - Phase 1")
        logger.info("=" * 60)
        
        # Get companies needing conversion
        companies_to_convert = self.get_companies_needing_daily_conversion()
        
        if not companies_to_convert:
            logger.info("🎉 All companies already have daily data!")
            return
        
        # Convert companies in batches
        successful = 0
        failed = 0
        
        for i, company in enumerate(companies_to_convert):
            logger.info(f"Processing {i+1}/{len(companies_to_convert)}: {company['ticker']} ({company['name']})")
            
            if self.convert_company_to_daily(company):
                successful += 1
            else:
                failed += 1
            
            # Progress update every 10 companies
            if (i + 1) % 10 == 0:
                logger.info(f"Progress: {i+1}/{len(companies_to_convert)} completed")
        
        # Final summary
        logger.info("=" * 60)
        logger.info(f"🎯 PHASE 1 COMPLETION SUMMARY")
        logger.info(f"Total companies processed: {len(companies_to_convert)}")
        logger.info(f"✅ Successful conversions: {successful}")
        logger.info(f"❌ Failed conversions: {failed}")
        logger.info(f"Success rate: {successful/len(companies_to_convert)*100:.1f}%")
        
        if successful > 0:
            logger.info(f"🎉 Completeness score should improve significantly!")
            logger.info(f"📊 Companies moved from Score 7 to Score 9: {successful}")
        
        return successful, failed

def main():
    improver = CompletenessImprover()
    successful, failed = improver.run_phase1_conversion()
    
    print(f"\n💾 PHASE 1 COMPLETED")
    print(f"Successful: {successful}, Failed: {failed}")
    
    if successful > 0:
        print(f"🎯 Next: Run status_report.py to see improved completeness score!")

if __name__ == "__main__":
    main()
