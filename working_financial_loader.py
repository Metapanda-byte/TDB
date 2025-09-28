#!/usr/bin/env python3
"""
Working Financial Loader - Uses annual data only (constraint allows this)
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
import uuid

class WorkingFinancialLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
    def load_annual_financials(self, batch_size=100):
        """Load annual financial statements only (constraint allows this)"""
        print("💰 WORKING FINANCIAL LOADER - ANNUAL DATA ONLY")
        print("=" * 80)
        
        # Get companies without financials
        companies = self.supabase.table('companies').select('id, ticker').execute()
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = set([r['company_id'] for r in fin_data.data])
        
        companies_to_load = [c for c in companies.data if c['id'] not in companies_with_fin]
        
        print(f"Total companies: {len(companies.data)}")
        print(f"Already have financials: {len(companies_with_fin)}")
        print(f"Loading first {min(batch_size, len(companies_to_load))} companies...")
        print()
        
        success_count = 0
        
        for i, company in enumerate(companies_to_load[:batch_size], 1):
            ticker = company['ticker']
            company_id = company['id']
            
            print(f"[{i:3}/{batch_size}] {ticker}: ", end="", flush=True)
            
            # Get ANNUAL income statements only
            url = f"{self.base_url}/income-statement/{ticker}"
            params = {
                'period': 'annual',
                'limit': 5,
                'apikey': self.fmp_api_key
            }
            
            try:
                response = requests.get(url, params=params, timeout=10)
                
                if response.ok:
                    data = response.json()
                    
                    if data and len(data) > 0:
                        # Insert only the most recent annual statement
                        stmt = data[0]
                        
                        record = {
                            'id': str(uuid.uuid4()),
                            'company_id': company_id,
                            'period_end': stmt.get('date'),
                            'period_type': 'annual',  # This is the only value allowed by constraint
                            'statement_type': 'income',
                            'data': stmt
                        }
                        
                        if record['period_end']:
                            try:
                                result = self.supabase.table('financial_statements').insert(record).execute()
                                if result.data:
                                    success_count += 1
                                    print("✅")
                                else:
                                    print("❌")
                            except Exception as e:
                                print(f"❌ ({str(e)[:30]})")
                        else:
                            print("⚠️ No date")
                    else:
                        print("⚠️ No data")
                else:
                    print(f"❌ HTTP {response.status_code}")
                    
            except Exception as e:
                print(f"❌ Error")
            
            # Rate limiting
            time.sleep(0.2)
        
        print(f"\n{'='*80}")
        print(f"BATCH COMPLETE: {success_count}/{batch_size} successful")
        
        # Check total coverage
        fin_check = self.supabase.table('financial_statements').select('company_id').execute()
        total_with_fin = len(set([r['company_id'] for r in fin_check.data]))
        print(f"Total companies with financials: {total_with_fin}/500 ({total_with_fin/5:.1f}%)")

def main():
    loader = WorkingFinancialLoader()
    
    # Run multiple batches
    for batch_num in range(1, 6):  # 5 batches of 100 = 500 companies
        print(f"\n🔄 BATCH {batch_num}")
        loader.load_annual_financials(batch_size=100)
        
        # Check if we have good coverage
        supabase = loader.supabase
        fin_data = supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = len(set([r['company_id'] for r in fin_data.data]))
        
        if companies_with_fin >= 400:  # Target 400+ companies
            print(f"\n✅ Reached excellent coverage: {companies_with_fin}/500 companies")
            break
        
        if batch_num < 5:
            print("\nWaiting 3 seconds before next batch...")
            time.sleep(3)

if __name__ == "__main__":
    main()