#!/usr/bin/env python3
"""
Complete Financial Loader - Load financials for ALL remaining companies
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
import uuid
from datetime import datetime

class CompleteFinancialLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
    def load_all_remaining_financials(self):
        """Load annual financial statements for all remaining companies"""
        print("💰 COMPLETE FINANCIAL LOADER - ALL REMAINING COMPANIES")
        print("=" * 80)
        
        # Get companies without financials
        companies = self.supabase.table('companies').select('id, ticker').execute()
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = set([r['company_id'] for r in fin_data.data])
        
        companies_to_load = []
        for company in companies.data:
            if company['id'] not in companies_with_fin:
                companies_to_load.append(company)
        
        print(f"Total companies: {len(companies.data)}")
        print(f"Already have financials: {len(companies_with_fin)}")
        print(f"Need financial loading: {len(companies_to_load)}")
        print()
        
        if len(companies_to_load) == 0:
            print("✅ All companies already have financials!")
            return len(companies_with_fin)
        
        success_count = 0
        no_data_count = 0
        error_count = 0
        
        # Process all remaining companies
        for i, company in enumerate(companies_to_load, 1):
            ticker = company['ticker']
            company_id = company['id']
            
            # Show progress
            if i % 25 == 1:
                print(f"\n[{i:3}-{min(i+24, len(companies_to_load)):3}/{len(companies_to_load)}]")
            
            print(f"{ticker}: ", end="", flush=True)
            
            # Load annual income statements
            url = f"{self.base_url}/income-statement/{ticker}"
            params = {
                'period': 'annual',
                'limit': 5,  # 5 years of annual data
                'apikey': self.fmp_api_key
            }
            
            try:
                response = requests.get(url, params=params, timeout=10)
                
                if response.status_code == 429:
                    print("R", end="", flush=True)  # Rate limited
                    time.sleep(5)
                    continue
                
                if response.ok:
                    data = response.json()
                    
                    if data and len(data) > 0:
                        # Insert annual statements
                        inserted = 0
                        for stmt in data[:3]:  # Most recent 3 years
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
                                try:
                                    result = self.supabase.table('financial_statements').insert(record).execute()
                                    if result.data:
                                        inserted += 1
                                except:
                                    pass  # Skip individual failures
                        
                        if inserted > 0:
                            print(f"✅({inserted})", end="", flush=True)
                            success_count += 1
                        else:
                            print("❌", end="", flush=True)
                            error_count += 1
                    else:
                        print("⚠️", end="", flush=True)
                        no_data_count += 1
                else:
                    print(f"E{response.status_code}", end="", flush=True)
                    error_count += 1
                    
            except Exception as e:
                print("X", end="", flush=True)
                error_count += 1
            
            # Rate limiting
            time.sleep(0.2)
            
            # Progress summary every 50 companies
            if i % 50 == 0:
                print(f"\n\n📊 Progress: {success_count}/{i} successful, {no_data_count} no data, {error_count} errors")
                
                # Check current financial coverage
                current_fin = self.supabase.table('financial_statements').select('company_id').execute()
                current_companies = len(set([r['company_id'] for r in current_fin.data]))
                print(f"   Total financial coverage: {current_companies}/500 companies")
        
        # Final summary
        print(f"\n\n{'='*80}")
        print(f"✅ FINANCIAL LOADING COMPLETE!")
        print(f"   Successfully loaded: {success_count}")
        print(f"   No data available: {no_data_count}")
        print(f"   Errors: {error_count}")
        
        # Final verification
        final_fin = self.supabase.table('financial_statements').select('company_id').execute()
        final_companies = len(set([r['company_id'] for r in final_fin.data]))
        print(f"   FINAL financial coverage: {final_companies}/500 companies ({final_companies/5:.1f}%)")
        
        return final_companies

def main():
    loader = CompleteFinancialLoader()
    result = loader.load_all_remaining_financials()
    
    print(f"\n🎯 Next: Analytics ETL...")

if __name__ == "__main__":
    main()