#!/usr/bin/env python3
"""
Load Financial Statements for ALL S&P 500 Companies
Comprehensive financial data loading with proper error handling
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime
import json

class ComprehensiveFinancialLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
    def load_all_company_financials(self):
        """Load financial statements for all companies"""
        print("💰 COMPREHENSIVE FINANCIAL STATEMENTS LOADER")
        print("=" * 80)
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker').execute()
        
        # Check which already have financials
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = set([r['company_id'] for r in fin_data.data])
        
        companies_needing_fin = []
        for company in companies.data:
            if company['id'] not in companies_with_fin:
                companies_needing_fin.append(company)
        
        print(f"Total companies: {len(companies.data)}")
        print(f"Already have financials: {len(companies_with_fin)}")
        print(f"Need financials: {len(companies_needing_fin)}")
        print()
        
        success_count = 0
        error_count = 0
        no_data_count = 0
        
        for i, company in enumerate(companies_needing_fin, 1):
            ticker = company['ticker']
            company_id = company['id']
            
            print(f"[{i}/{len(companies_needing_fin)}] Loading {ticker}...", end="")
            
            result = self.load_company_financials(ticker, company_id)
            
            if result == 'success':
                success_count += 1
                print(" ✅")
            elif result == 'no_data':
                no_data_count += 1
                print(" ⚠️ No data")
            else:
                error_count += 1
                print(f" ❌ {result}")
            
            # Progress update every 25 companies
            if i % 25 == 0:
                print(f"\nProgress: {success_count} loaded, {no_data_count} no data, {error_count} errors")
                
                # Check current total
                current_fin = self.supabase.table('financial_statements').select('company_id').execute()
                current_companies_with_fin = len(set([r['company_id'] for r in current_fin.data]))
                print(f"Total companies with financials: {current_companies_with_fin}/500\n")
            
            # Rate limiting
            time.sleep(0.5)  # Be gentle with the API
        
        print(f"\n{'='*80}")
        print(f"FINAL RESULTS:")
        print(f"  Successfully loaded: {success_count}")
        print(f"  No data available: {no_data_count}")
        print(f"  Errors: {error_count}")
        
        # Final check
        final_fin = self.supabase.table('financial_statements').select('company_id').execute()
        final_companies_with_fin = len(set([r['company_id'] for r in final_fin.data]))
        print(f"  TOTAL companies with financials: {final_companies_with_fin}/500")
        
    def load_company_financials(self, ticker, company_id):
        """Load financials for a single company"""
        
        # Try quarterly statements first
        url = f"{self.base_url}/income-statement/{ticker}"
        params = {
            'period': 'quarter',
            'limit': 40,  # Get 10 years of quarterly data
            'apikey': self.fmp_api_key
        }
        
        try:
            response = requests.get(url, params=params, timeout=10)
            
            if response.status_code == 429:
                return "rate_limited"
            
            if response.ok:
                data = response.json()
                
                if not data or len(data) == 0:
                    # Try annual statements if quarterly not available
                    params['period'] = 'annual'
                    params['limit'] = 10
                    response = requests.get(url, params=params, timeout=10)
                    
                    if response.ok:
                        data = response.json()
                    
                if data and len(data) > 0:
                    records = []
                    
                    for stmt in data[:20]:  # Limit to 20 most recent
                        # Create comprehensive record
                        record = {
                            'company_id': company_id,
                            'period_end': stmt.get('date'),
                            'period_type': 'Q' if params['period'] == 'quarter' else 'A',
                            'statement_type': 'income',
                            'revenue': stmt.get('revenue'),
                            'net_income': stmt.get('netIncome'),
                            'eps': stmt.get('eps'),
                            'ebitda': stmt.get('ebitda'),
                            'reported_currency': stmt.get('reportedCurrency', 'USD'),
                            'revenue_usd': stmt.get('revenue'),
                            'net_income_usd': stmt.get('netIncome'),
                            'ebitda_usd': stmt.get('ebitda'),
                            'usd_conversion_rate': 1.0,
                            'calendar_year': stmt.get('calendarYear'),
                            'filing_date': stmt.get('fillingDate'),
                            'cik': stmt.get('cik'),
                            'data': stmt  # Store full data as JSON
                        }
                        
                        if record['period_end'] and record['revenue']:
                            records.append(record)
                    
                    if records:
                        # Insert in batches
                        batch_size = 5
                        inserted = 0
                        
                        for j in range(0, len(records), batch_size):
                            batch = records[j:j+batch_size]
                            try:
                                result = self.supabase.table('financial_statements').upsert(
                                    batch,
                                    on_conflict='company_id,period_end,statement_type'
                                ).execute()
                                if result.data:
                                    inserted += len(result.data)
                            except Exception as e:
                                # Continue even if some batches fail
                                pass
                        
                        if inserted > 0:
                            return 'success'
                        else:
                            return 'insert_failed'
                    else:
                        return 'no_data'
                else:
                    return 'no_data'
            else:
                return f"http_{response.status_code}"
                
        except requests.exceptions.Timeout:
            return 'timeout'
        except Exception as e:
            return f"error_{str(e)[:20]}"

def main():
    loader = ComprehensiveFinancialLoader()
    loader.load_all_company_financials()

if __name__ == "__main__":
    main()