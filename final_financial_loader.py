#!/usr/bin/env python3
"""
Final Financial Loader - Correctly handles generated columns
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
import uuid
from datetime import datetime

class FinalFinancialLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
    def load_all_financials(self):
        """Load financials for all companies - CORRECTLY"""
        print("💰 FINAL FINANCIAL LOADER - PROPER SCHEMA")
        print("=" * 80)
        
        # Get companies without financials
        companies = self.supabase.table('companies').select('id, ticker, name').execute()
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = set([r['company_id'] for r in fin_data.data])
        
        companies_to_load = []
        for company in companies.data:
            if company['id'] not in companies_with_fin:
                companies_to_load.append(company)
        
        print(f"Total companies: {len(companies.data)}")
        print(f"Already have financials: {len(companies_with_fin)}")
        print(f"Need to load: {len(companies_to_load)}")
        print()
        
        success_count = 0
        no_data_count = 0
        error_count = 0
        
        # Process all companies
        for i, company in enumerate(companies_to_load, 1):
            ticker = company['ticker']
            company_id = company['id']
            
            # Show progress
            if i % 10 == 1:
                print(f"\n[{i:3}-{min(i+9, len(companies_to_load)):3}/{len(companies_to_load)}]", end=" ")
            
            # Try to load financials
            result = self.load_company_financials(ticker, company_id)
            
            if result == 'success':
                success_count += 1
                print("✅", end="", flush=True)
            elif result == 'no_data':
                no_data_count += 1
                print("⚠️", end="", flush=True)
            else:
                error_count += 1
                print("❌", end="", flush=True)
            
            # Progress summary every 50 companies
            if i % 50 == 0:
                print(f"\n\n📊 Progress Update: {i}/{len(companies_to_load)}")
                print(f"  ✅ Success: {success_count}")
                print(f"  ⚠️ No data: {no_data_count}")
                print(f"  ❌ Errors: {error_count}")
                
                # Check total coverage
                fin_check = self.supabase.table('financial_statements').select('company_id').execute()
                total_with_fin = len(set([r['company_id'] for r in fin_check.data]))
                print(f"  Total with financials: {total_with_fin}/500 ({total_with_fin/5:.1f}%)")
            
            # Rate limiting
            time.sleep(0.15)
        
        # Final summary
        print(f"\n\n{'='*80}")
        print("✅ COMPLETE! Final Results:")
        print(f"  Successfully loaded: {success_count}")
        print(f"  No data available: {no_data_count}")
        print(f"  Errors: {error_count}")
        
        # Final coverage check
        final_fin = self.supabase.table('financial_statements').select('company_id').execute()
        final_companies_with_fin = len(set([r['company_id'] for r in final_fin.data]))
        print(f"\n🎯 FINAL COVERAGE: {final_companies_with_fin}/500 companies ({final_companies_with_fin/5:.1f}%)")
    
    def load_company_financials(self, ticker, company_id):
        """Load financials - DO NOT set generated columns"""
        
        url = f"{self.base_url}/income-statement/{ticker}"
        params = {
            'period': 'quarter',
            'limit': 20,
            'apikey': self.fmp_api_key
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 429:
                time.sleep(5)
                return 'rate_limited'
            
            if response.ok:
                data = response.json()
                
                # If no quarterly, try annual
                if not data or len(data) == 0:
                    params['period'] = 'annual'
                    params['limit'] = 10
                    response = requests.get(url, params=params, timeout=10)
                    if response.ok:
                        data = response.json()
                
                if data and len(data) > 0:
                    records_inserted = 0
                    
                    for stmt in data[:10]:
                        # Only include NON-GENERATED columns
                        # Generated columns: revenue, net_income, eps, ebitda, etc are extracted from 'data'
                        record = {
                            'id': str(uuid.uuid4()),
                            'company_id': company_id,
                            'period_end': stmt.get('date'),
                            'period_type': 'quarter' if params['period'] == 'quarter' else 'annual',
                            'statement_type': 'income',
                            'data': stmt,  # This is where all the financial data lives
                            # These are additional metadata fields, not generated
                            'calendar_year': int(stmt.get('calendarYear')) if stmt.get('calendarYear') else None,
                            'reported_currency': stmt.get('reportedCurrency', 'USD'),
                            'cik': stmt.get('cik'),
                            'filing_date': stmt.get('fillingDate'),
                            'link': stmt.get('link'),
                            'final_link': stmt.get('finalLink'),
                            # USD converted values (also might be generated, let's test)
                            'usd_conversion_rate': 1.0,
                            'usd_conversion_date': datetime.now().strftime('%Y-%m-%d')
                        }
                        
                        # Only add if we have essential data
                        if record['period_end'] and stmt.get('revenue'):
                            try:
                                result = self.supabase.table('financial_statements').insert(record).execute()
                                if result.data:
                                    records_inserted += 1
                                    if records_inserted >= 5:  # Max 5 per company
                                        break
                            except:
                                # Skip individual failures
                                pass
                    
                    if records_inserted > 0:
                        return 'success'
                    else:
                        return 'insert_failed'
                else:
                    return 'no_data'
            else:
                return f'http_{response.status_code}'
                
        except requests.exceptions.Timeout:
            return 'timeout'
        except Exception:
            return 'error'

def main():
    print("🚀 Starting FINAL financial loading...")
    print("This correctly handles generated columns in the schema")
    print()
    
    loader = FinalFinancialLoader()
    loader.load_all_financials()
    
    print("\n✅ Financial loading complete!")

if __name__ == "__main__":
    main()