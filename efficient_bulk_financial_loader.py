#!/usr/bin/env python3
"""
Efficient Bulk Financial Loader - Optimized for speed and reliability
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
import uuid
from datetime import datetime

class EfficientBulkFinancialLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
    def get_companies_needing_financials(self):
        """Get only companies that don't have financials yet"""
        print("🔍 Identifying companies needing financials...")
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker').execute()
        
        # Get companies with financials (with pagination)
        fin_companies = set()
        offset = 0
        while True:
            batch = self.supabase.table('financial_statements').select('company_id').range(offset, offset + 999).execute()
            if not batch.data:
                break
            for record in batch.data:
                fin_companies.add(record['company_id'])
            if len(batch.data) < 1000:
                break
            offset += 1000
        
        # Filter to only companies needing financials
        companies_to_load = []
        for company in companies.data:
            if company['id'] not in fin_companies:
                companies_to_load.append(company)
        
        print(f"Companies needing financials: {len(companies_to_load)}")
        return companies_to_load
    
    def load_financials_batch(self, companies_batch):
        """Load financials for a batch of companies efficiently"""
        results = []
        
        for company in companies_batch:
            ticker = company['ticker']
            company_id = company['id']
            
            # Single API call for annual data
            url = f"{self.base_url}/income-statement/{ticker}"
            params = {
                'period': 'annual',
                'limit': 3,  # Only 3 most recent years for speed
                'apikey': self.fmp_api_key
            }
            
            try:
                response = requests.get(url, params=params, timeout=5)
                
                if response.ok:
                    data = response.json()
                    
                    if data and len(data) > 0:
                        # Create records for database
                        for stmt in data:
                            record = {
                                'id': str(uuid.uuid4()),
                                'company_id': company_id,
                                'period_end': stmt.get('date'),
                                'period_type': 'annual',
                                'statement_type': 'income',
                                'data': stmt,
                                'calendar_year': int(stmt.get('calendarYear')) if stmt.get('calendarYear') else None,
                                'reported_currency': stmt.get('reportedCurrency', 'USD'),
                                'cik': stmt.get('cik'),
                                'filing_date': stmt.get('fillingDate'),
                                'link': stmt.get('link'),
                                'final_link': stmt.get('finalLink')
                            }
                            
                            if record['period_end'] and stmt.get('revenue'):
                                results.append((ticker, record, 'success'))
                    else:
                        results.append((ticker, None, 'no_data'))
                else:
                    results.append((ticker, None, f'http_{response.status_code}'))
                    
            except Exception as e:
                results.append((ticker, None, 'error'))
            
            # Small delay to respect API limits
            time.sleep(0.1)
        
        return results
    
    def bulk_insert_financials(self, records):
        """Bulk insert financial records"""
        if not records:
            return 0
        
        # Insert in batches of 50 to avoid timeouts
        batch_size = 50
        total_inserted = 0
        
        for i in range(0, len(records), batch_size):
            batch = records[i:i + batch_size]
            try:
                result = self.supabase.table('financial_statements').insert(batch).execute()
                if result.data:
                    total_inserted += len(result.data)
            except Exception as e:
                print(f"Batch insert error: {str(e)[:50]}")
                # Try individual inserts if batch fails
                for record in batch:
                    try:
                        individual_result = self.supabase.table('financial_statements').insert(record).execute()
                        if individual_result.data:
                            total_inserted += 1
                    except:
                        pass
        
        return total_inserted
    
    def efficient_load_all(self):
        """Load all missing financials efficiently"""
        print("⚡ EFFICIENT BULK FINANCIAL LOADER")
        print("=" * 80)
        
        # Get companies that need financials
        companies_to_load = self.get_companies_needing_financials()
        
        if len(companies_to_load) == 0:
            print("✅ All companies already have financials!")
            return
        
        print(f"Loading financials for {len(companies_to_load)} companies...")
        print("Using optimized batch processing...")
        print()
        
        # Process in batches of 25 for optimal API usage
        batch_size = 25
        success_count = 0
        total_records = []
        
        for i in range(0, len(companies_to_load), batch_size):
            batch = companies_to_load[i:i + batch_size]
            batch_num = i // batch_size + 1
            total_batches = (len(companies_to_load) + batch_size - 1) // batch_size
            
            print(f"Processing batch {batch_num}/{total_batches} ({len(batch)} companies)...")
            
            # Load batch
            batch_results = self.load_financials_batch(batch)
            
            # Collect successful records
            batch_records = []
            batch_success = 0
            
            for ticker, record, status in batch_results:
                if status == 'success' and record:
                    batch_records.append(record)
                    batch_success += 1
                elif status == 'success':
                    batch_success += 1
            
            # Bulk insert this batch
            if batch_records:
                inserted = self.bulk_insert_financials(batch_records)
                print(f"  ✅ Batch {batch_num}: {batch_success} companies processed, {inserted} records inserted")
                success_count += batch_success
                total_records.extend(batch_records)
            else:
                print(f"  ⚠️ Batch {batch_num}: No successful records to insert")
            
            # Rate limiting between batches
            if i + batch_size < len(companies_to_load):
                time.sleep(2)
        
        print(f"\n{'='*80}")
        print(f"✅ EFFICIENT LOADING COMPLETE!")
        print(f"   Successfully processed: {success_count} companies")
        print(f"   Total records created: {len(total_records)}")
        
        # Final verification
        final_companies = self.get_companies_needing_financials()
        final_coverage = 500 - len(final_companies)
        print(f"   FINAL financial coverage: {final_coverage}/500 companies ({final_coverage/5:.1f}%)")

def main():
    loader = EfficientBulkFinancialLoader()
    loader.efficient_load_all()

if __name__ == "__main__":
    main()