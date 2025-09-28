#!/usr/bin/env python3
"""
Batch Financial Loader - Load financials for all S&P 500 companies efficiently
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime

class BatchFinancialLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
    def load_batch(self, batch_size=50):
        """Load financials in batches"""
        print("💰 BATCH FINANCIAL LOADER")
        print("=" * 80)
        
        # Get companies without financials
        companies = self.supabase.table('companies').select('id, ticker').execute()
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = set([r['company_id'] for r in fin_data.data])
        
        companies_to_load = []
        for company in companies.data:
            if company['id'] not in companies_with_fin:
                companies_to_load.append(company)
        
        print(f"Companies needing financials: {len(companies_to_load)}")
        print(f"Processing first {batch_size} companies...")
        print()
        
        success = 0
        failed = 0
        
        # Process batch
        for i, company in enumerate(companies_to_load[:batch_size], 1):
            ticker = company['ticker']
            company_id = company['id']
            
            print(f"[{i}/{batch_size}] {ticker}: ", end="", flush=True)
            
            # Load income statement
            url = f"{self.base_url}/income-statement/{ticker}"
            params = {'period': 'quarter', 'limit': 20, 'apikey': self.fmp_api_key}
            
            try:
                response = requests.get(url, params=params, timeout=10)
                
                if response.ok:
                    data = response.json()
                    
                    # If no quarterly, try annual
                    if not data or len(data) == 0:
                        params['period'] = 'annual'
                        params['limit'] = 5
                        response = requests.get(url, params=params, timeout=10)
                        data = response.json() if response.ok else []
                    
                    if data and len(data) > 0:
                        # Prepare records
                        records = []
                        for stmt in data[:10]:  # Max 10 records per company
                            record = {
                                'company_id': company_id,
                                'period_end': stmt.get('date'),
                                'period_type': 'Q' if params['period'] == 'quarter' else 'A',
                                'statement_type': 'income',
                                'data': stmt,  # Store full statement as JSON
                                'revenue': stmt.get('revenue'),
                                'net_income': stmt.get('netIncome'),
                                'eps': stmt.get('eps'),
                                'ebitda': stmt.get('ebitda'),
                                'calendar_year': stmt.get('calendarYear'),
                                'reported_currency': stmt.get('reportedCurrency', 'USD'),
                                'cik': stmt.get('cik'),
                                'filing_date': stmt.get('fillingDate'),
                                'link': stmt.get('link'),
                                'final_link': stmt.get('finalLink'),
                                'revenue_usd': stmt.get('revenue'),
                                'net_income_usd': stmt.get('netIncome'),
                                'ebitda_usd': stmt.get('ebitda'),
                                'usd_conversion_rate': 1.0,
                                'usd_conversion_date': datetime.now().strftime('%Y-%m-%d')
                            }
                            
                            if record['period_end'] and record['revenue']:
                                records.append(record)
                        
                        if records:
                            # Insert records
                            result = self.supabase.table('financial_statements').upsert(
                                records[:5],  # Insert up to 5 at a time
                                on_conflict='company_id,period_end,statement_type'
                            ).execute()
                            
                            if result.data:
                                print(f"✅ {len(result.data)} statements")
                                success += 1
                            else:
                                print("❌ Insert failed")
                                failed += 1
                        else:
                            print("⚠️ No valid data")
                            failed += 1
                    else:
                        print("⚠️ No data available")
                        failed += 1
                else:
                    print(f"❌ HTTP {response.status_code}")
                    failed += 1
                    
            except Exception as e:
                print(f"❌ Error: {str(e)[:30]}")
                failed += 1
            
            # Rate limiting
            time.sleep(0.3)
            
            # Progress update
            if i % 10 == 0:
                print(f"\n  Progress: {success} loaded, {failed} failed\n")
        
        # Final summary
        print(f"\n{'='*80}")
        print(f"BATCH COMPLETE:")
        print(f"  Successfully loaded: {success}/{batch_size}")
        print(f"  Failed: {failed}/{batch_size}")
        
        # Check total coverage
        fin_check = self.supabase.table('financial_statements').select('company_id').execute()
        total_with_fin = len(set([r['company_id'] for r in fin_check.data]))
        print(f"  Total companies with financials: {total_with_fin}/500")
        
        remaining = len(companies_to_load) - batch_size
        if remaining > 0:
            print(f"\n  Remaining to process: {remaining} companies")
            print(f"  Run again to continue loading next batch")

def main():
    loader = BatchFinancialLoader()
    
    # Load multiple batches
    for batch_num in range(1, 11):  # Load up to 10 batches of 50
        print(f"\n\n🔄 BATCH {batch_num}")
        loader.load_batch(batch_size=50)
        
        # Check if we have enough
        supabase = loader.supabase
        fin_data = supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = len(set([r['company_id'] for r in fin_data.data]))
        
        if companies_with_fin >= 450:  # Target 90% coverage
            print(f"\n✅ Reached target coverage: {companies_with_fin}/500 companies")
            break
        
        print("\nWaiting 5 seconds before next batch...")
        time.sleep(5)

if __name__ == "__main__":
    main()