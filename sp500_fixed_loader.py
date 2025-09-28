#!/usr/bin/env python3
"""
S&P 500 FIXED Real-Time Loader
Uses CORRECT raw data tables: financial_statements (not mv_financials_simple)
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
from datetime import datetime
from tdb_context import get_supabase

# Immediate output
sys.stdout.flush()

print("🔧 S&P 500 FIXED LOADER - USING CORRECT RAW TABLES")
print("=" * 60)
print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("🏗️  FIXED: financial_statements (not mv_financials_simple)")
print("🏗️  FIXED: market_data (working correctly)")
sys.stdout.flush()

class SP500FixedLoader:
    def __init__(self):
        print("📡 Connecting to database...")
        sys.stdout.flush()
        self.supabase = get_supabase()
        print("✅ Database connected")
        sys.stdout.flush()
        
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("📋 Preparing remaining S&P 500 companies to load...")
        sys.stdout.flush()
        
        # Get companies we still need to load (skip the 23 already loaded)
        self.get_remaining_companies()
    
    def get_remaining_companies(self):
        """Find companies we still need to load financial data for"""
        print("🔍 Finding companies with missing financial data...")
        sys.stdout.flush()
        
        # All S&P 500 companies we want
        all_sp500 = [
            'BX', 'RTX', 'T', 'PEP', 'UBER', 'TXN', 'VZ', 'TMO', 'NOW', 'INTU',
            'BKNG', 'BLK', 'C', 'SCHW', 'QCOM', 'ISRG', 'SPGI', 'ANET', 'ACN', 'AMGN',
            'BSX', 'NEE', 'ADBE', 'TJX', 'DHR', 'SYK', 'LOW', 'PFE', 'PGR', 'GILD',
            'COF', 'HON', 'ETN', 'APH', 'UNP', 'DE', 'MU', 'AMAT', 'LRCX', 'KKR',
            'CMCSA', 'ADI', 'ADP', 'PANW', 'COP', 'MDT', 'KLAC', 'NKE', 'MO', 'SNPS'
        ]
        
        # Get companies that exist but have no financial data
        existing_companies = self.supabase.table('companies').select('ticker, id').execute()
        company_map = {c['ticker']: c['id'] for c in existing_companies.data}
        
        # Check which companies have financial data
        self.companies_to_load = []
        for ticker in all_sp500:
            if ticker in company_map:
                company_id = company_map[ticker]
                # Check if they have financial statements
                financial_data = self.supabase.table('financial_statements').select('id').eq('company_id', company_id).limit(1).execute()
                
                if not financial_data.data:  # No financial data
                    self.companies_to_load.append((ticker, company_id))
                    print(f"  📊 {ticker}: Needs financial data")
                    sys.stdout.flush()
                else:
                    print(f"  ✅ {ticker}: Already has financial data")
                    sys.stdout.flush()
        
        print(f"\n🎯 Found {len(self.companies_to_load)} companies needing financial data")
        sys.stdout.flush()
    
    def load_financial_data(self, ticker, company_id):
        """Load financial data into CORRECT financial_statements table"""
        counts = {'income': 0, 'balance': 0}
        
        for statement_type in ['income', 'balance']:
            try:
                endpoint = 'income-statement' if statement_type == 'income' else 'balance-sheet-statement'
                url = f"{self.base_url}/{endpoint}/{ticker}?period=quarter&limit=20&apikey={self.fmp_api_key}"
                response = requests.get(url, timeout=15)
                
                if response.ok and response.json():
                    data = response.json()
                    print(f"    📊 {statement_type}: Got {len(data)} records from API")
                    sys.stdout.flush()
                    
                    for item in data:
                        try:
                            # Use CORRECT financial_statements table
                            raw_data = {
                                'company_id': company_id,
                                'period_end': item.get('date'),
                                'period_type': 'quarterly',
                                'statement_type': statement_type,
                                'data': item,  # Store full JSON
                                'reported_currency': item.get('reportedCurrency', 'USD'),
                                'revenue': item.get('revenue'),
                                'net_income': item.get('netIncome'),
                                'ebitda': item.get('ebitda'),
                                'total_assets': item.get('totalAssets'),
                                'total_liabilities': item.get('totalLiabilities'),
                                'free_cash_flow': item.get('freeCashFlow'),
                                'calendar_year': int(item.get('calendarYear', 0)) if item.get('calendarYear') else None
                            }
                            
                            # Insert into CORRECT table
                            result = self.supabase.table('financial_statements').upsert(
                                raw_data, on_conflict='company_id,period_end,statement_type,period_type'
                            ).execute()
                            
                            if result.data:
                                counts[statement_type] += 1
                                
                        except Exception as e:
                            if 'duplicate' not in str(e).lower() and 'conflict' not in str(e).lower():
                                print(f"      ⚠️  Record error: {str(e)[:50]}")
                                sys.stdout.flush()
                else:
                    print(f"    ❌ {statement_type}: API call failed")
                    sys.stdout.flush()
                            
            except Exception as e:
                print(f"    ❌ {statement_type}: {str(e)[:50]}")
                sys.stdout.flush()
        
        return counts
    
    def load_company_complete(self, ticker, company_id, position, total):
        """Load complete data for one company"""
        progress_pct = (position / total) * 100
        print(f"\n[{position:3}/{total}] 📊 Loading {ticker} ({progress_pct:5.1f}%) - FIXED VERSION")
        sys.stdout.flush()
        
        start_time = time.time()
        
        # Load financial data into CORRECT table
        print(f"  📈 Loading financial data into financial_statements table...")
        sys.stdout.flush()
        
        financial_counts = self.load_financial_data(ticker, company_id)
        
        elapsed = time.time() - start_time
        print(f"  ✅ {ticker}: {financial_counts['income']}I, {financial_counts['balance']}B ({elapsed:.1f}s)")
        sys.stdout.flush()
        
        return financial_counts
    
    def run_fixed_load(self):
        """Run the fixed loader"""
        print(f"\n🚀 STARTING FIXED S&P 500 FINANCIAL DATA LOAD")
        print("=" * 60)
        print("🔧 USING CORRECT TABLES:")
        print("   📊 financial_statements (for financial data) ✅")
        print("   💹 market_data (for market data) ✅")
        sys.stdout.flush()
        
        if not self.companies_to_load:
            print("\n🎉 ALL COMPANIES ALREADY HAVE FINANCIAL DATA!")
            sys.stdout.flush()
            return {'status': 'complete'}
        
        start_time = time.time()
        results = {
            'success': [],
            'failed': [],
            'counts': {'income': 0, 'balance': 0}
        }
        
        print(f"\n🎯 Loading financial data for {len(self.companies_to_load)} companies")
        sys.stdout.flush()
        
        for i, (ticker, company_id) in enumerate(self.companies_to_load, 1):
            try:
                financial_counts = self.load_company_complete(ticker, company_id, i, len(self.companies_to_load))
                
                # Update totals
                results['counts']['income'] += financial_counts['income']
                results['counts']['balance'] += financial_counts['balance']
                
                if financial_counts['income'] > 0 or financial_counts['balance'] > 0:
                    results['success'].append(ticker)
                else:
                    results['failed'].append(ticker)
                
                # Progress checkpoint every 10 companies
                if i % 10 == 0:
                    elapsed = time.time() - start_time
                    rate = i / elapsed * 60 if elapsed > 0 else 0
                    remaining = (len(self.companies_to_load) - i) / rate if rate > 0 else 0
                    
                    print(f"\n📊 CHECKPOINT ({i}/{len(self.companies_to_load)})")
                    print(f"   ⏱️  Rate: {rate:.1f}/min, ETA: {remaining:.1f} min")
                    print(f"   ✅ Success: {len(results['success'])}, ❌ Failed: {len(results['failed'])}")
                    print(f"   📈 Financial records: {sum(results['counts'].values()):,}")
                    sys.stdout.flush()
                
                # Rate limiting
                time.sleep(0.5)
                
            except Exception as e:
                results['failed'].append(ticker)
                print(f"  ❌ {ticker}: Complete failure - {e}")
                sys.stdout.flush()
        
        # Final summary
        total_time = time.time() - start_time
        
        print(f"\n" + "=" * 70)
        print(f"🎉 FIXED S&P 500 FINANCIAL DATA LOADING COMPLETE!")
        print(f"=" * 70)
        print(f"⏱️  Total time: {total_time/60:.1f} minutes")
        print(f"✅ Success rate: {len(results['success'])}/{len(self.companies_to_load)} ({100*len(results['success'])/len(self.companies_to_load):.1f}%)")
        print(f"📈 Financial records loaded: {sum(results['counts'].values()):,}")
        
        print(f"\n📊 BREAKDOWN:")
        for key, value in results['counts'].items():
            print(f"   {key.title()}: {value:,}")
        
        if results['success']:
            print(f"\n✅ SUCCESSFUL ({len(results['success'])}):")
            print(f"   {', '.join(results['success'][:15])}")
            if len(results['success']) > 15:
                print(f"   ... and {len(results['success']) - 15} more")
        
        if results['failed']:
            print(f"\n❌ FAILED ({len(results['failed'])}):")
            for ticker in results['failed'][:10]:
                print(f"   • {ticker}")
        
        sys.stdout.flush()
        return results

def main():
    print("🔧 S&P 500 FIXED LOADER")
    print("Using CORRECT financial_statements table (not mv_financials_simple)")
    sys.stdout.flush()
    
    loader = SP500FixedLoader()
    return loader.run_fixed_load()

if __name__ == "__main__":
    main()