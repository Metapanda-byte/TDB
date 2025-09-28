#!/usr/bin/env python3
"""
Load Financial Data for Remaining S&P 500 Companies
Completes financial statement loading for companies that don't have it yet
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime
import json

class FinancialDataLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("💰 FINANCIAL DATA LOADER - COMPLETING S&P 500 COVERAGE")
        print("=" * 80)
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        self.remaining_companies = self.get_companies_needing_financials()
        
    def get_companies_needing_financials(self):
        """Identify companies that need financial data"""
        print("\n🔍 IDENTIFYING COMPANIES NEEDING FINANCIAL DATA")
        print("-" * 60)
        
        # Get all companies
        all_companies = self.supabase.table('companies').select('id, ticker, name').execute()
        
        # Get companies with financial data
        companies_with_financials = set()
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_financials = set([r['company_id'] for r in fin_data.data])
        
        # Find companies needing financials
        companies_needing = []
        for company in all_companies.data:
            if company['id'] not in companies_with_financials:
                companies_needing.append((company['ticker'], company['id'], company['name']))
        
        print(f"📊 Total companies: {len(all_companies.data)}")
        print(f"✅ Companies with financials: {len(companies_with_financials)}")
        print(f"⏳ Companies needing financials: {len(companies_needing)}")
        
        if companies_needing:
            print(f"\n📋 Sample companies to load:")
            for ticker, _, name in companies_needing[:10]:
                short_name = name[:40] + ".." if len(name) > 42 else name
                print(f"   • {ticker:<6} {short_name}")
            if len(companies_needing) > 10:
                print(f"   ... and {len(companies_needing) - 10} more")
        
        return companies_needing
    
    def load_financial_statements(self, ticker: str, company_id: str):
        """Load income statements, balance sheets, and cash flow statements"""
        
        results = {'income': 0, 'balance': 0, 'cashflow': 0}
        
        # Load last 5 years of quarterly data
        statement_types = [
            ('income-statement', 'income'),
            ('balance-sheet-statement', 'balance'),
            ('cash-flow-statement', 'cashflow')
        ]
        
        for endpoint, stmt_type in statement_types:
            url = f"{self.base_url}/{endpoint}/{ticker}"
            params = {
                'period': 'quarter',
                'limit': 20,  # Last 5 years of quarters
                'apikey': self.fmp_api_key
            }
            
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.ok:
                    data = response.json()
                    
                    if data and isinstance(data, list):
                        records_to_insert = []
                        
                        for statement in data:
                            # Map to our schema
                            record = {
                                'company_id': company_id,
                                'ticker': ticker,
                                'date': statement.get('date'),
                                'period': statement.get('period', 'Q'),
                                'statement_type': stmt_type,
                                'revenue': statement.get('revenue'),
                                'gross_profit': statement.get('grossProfit'),
                                'operating_income': statement.get('operatingIncome'),
                                'net_income': statement.get('netIncome'),
                                'eps': statement.get('eps'),
                                'ebitda': statement.get('ebitda'),
                                'total_assets': statement.get('totalAssets'),
                                'total_liabilities': statement.get('totalLiabilities'),
                                'total_equity': statement.get('totalStockholdersEquity'),
                                'operating_cash_flow': statement.get('operatingCashFlow'),
                                'free_cash_flow': statement.get('freeCashFlow'),
                                'revenue_growth': statement.get('revenueGrowth'),
                                'eps_growth': statement.get('epsGrowth')
                            }
                            
                            # Only add if we have a date and it's not all nulls
                            if record['date'] and any(v is not None for k, v in record.items() if k not in ['company_id', 'ticker', 'date', 'period', 'statement_type']):
                                records_to_insert.append(record)
                        
                        if records_to_insert:
                            # Insert in batches
                            batch_size = 50
                            for i in range(0, len(records_to_insert), batch_size):
                                batch = records_to_insert[i:i + batch_size]
                                try:
                                    result = self.supabase.table('financial_statements').upsert(
                                        batch,
                                        on_conflict='company_id,date,statement_type'
                                    ).execute()
                                    if result.data:
                                        results[stmt_type] += len(result.data)
                                except Exception as e:
                                    if 'duplicate' not in str(e).lower():
                                        print(f"        ⚠️ Insert error: {str(e)[:50]}")
                
            except Exception as e:
                print(f"        ⚠️ API error for {stmt_type}: {str(e)[:50]}")
        
        return results
    
    def run_financial_loading(self):
        """Load financial data for all remaining companies"""
        
        if not self.remaining_companies:
            print("\n🎉 ALL COMPANIES ALREADY HAVE FINANCIAL DATA!")
            return {'status': 'already_complete'}
        
        print(f"\n🚀 STARTING FINANCIAL DATA LOADING")
        print("=" * 80)
        print(f"📊 Target: {len(self.remaining_companies)} companies")
        print(f"⏱️ Estimated time: {len(self.remaining_companies) * 0.5 / 60:.1f} minutes")
        
        start_time = time.time()
        results = {
            'success': [],
            'failed': [],
            'total_statements': 0
        }
        
        for i, (ticker, company_id, name) in enumerate(self.remaining_companies, 1):
            progress = (i / len(self.remaining_companies)) * 100
            elapsed = time.time() - start_time
            rate = i / elapsed * 60 if elapsed > 0 else 0
            eta_minutes = (len(self.remaining_companies) - i) / rate if rate > 0 else 0
            
            print(f"\n[{i:3}/{len(self.remaining_companies)}] 💰 Loading {ticker} ({progress:5.1f}%)")
            print(f"      Company: {name[:45]}...")
            print(f"      Rate: {rate:.1f}/min, ETA: {eta_minutes:.1f} min")
            sys.stdout.flush()
            
            # Load financial statements
            load_result = self.load_financial_statements(ticker, company_id)
            
            total_loaded = sum(load_result.values())
            if total_loaded > 0:
                results['success'].append(ticker)
                results['total_statements'] += total_loaded
                print(f"      ✅ {ticker}: {total_loaded} statements loaded")
                print(f"         Income: {load_result['income']}, Balance: {load_result['balance']}, Cash: {load_result['cashflow']}")
            else:
                results['failed'].append(ticker)
                print(f"      ❌ {ticker}: No financial data available")
            
            # Progress checkpoint
            if i % 10 == 0:
                print(f"\n📊 CHECKPOINT ({i}/{len(self.remaining_companies)}):")
                print(f"   ⏱️ Time: {elapsed/60:.1f} min")
                print(f"   ✅ Success: {len(results['success'])}")
                print(f"   📈 Statements loaded: {results['total_statements']}")
            
            # Rate limiting
            time.sleep(0.5)
        
        # Final summary
        total_time = time.time() - start_time
        print(f"\n" + "=" * 90)
        print(f"🎉 FINANCIAL DATA LOADING COMPLETE!")
        print(f"=" * 90)
        print(f"⏱️ Total time: {total_time/60:.1f} minutes")
        print(f"✅ Companies with financials: {len(results['success'])}/{len(self.remaining_companies)}")
        print(f"📈 Total statements loaded: {results['total_statements']}")
        
        return results

def main():
    loader = FinancialDataLoader()
    return loader.run_financial_loading()

if __name__ == "__main__":
    results = main()