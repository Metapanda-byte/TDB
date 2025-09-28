#!/usr/bin/env python3
"""
S&P 500 Expanded Loader - Continue Beyond 50 Companies
Comprehensive S&P 500 loading with real-time progress
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
from datetime import datetime
from tdb_context import get_supabase

sys.stdout.flush()

print("🚀 S&P 500 EXPANDED LOADER - COMPREHENSIVE COVERAGE")
print("=" * 65)
print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("🎯 Target: Load ALL missing S&P 500 companies (200+ companies)")
sys.stdout.flush()

class SP500ExpandedLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        
        # FULL S&P 500 list - comprehensive coverage
        self.full_sp500_list = [
            # First 100 companies
            'NVDA', 'MSFT', 'AAPL', 'AMZN', 'META', 'AVGO', 'GOOGL', 'GOOG', 'TSLA', 'BRK.B',
            'JPM', 'WMT', 'V', 'ORCL', 'LLY', 'MA', 'NFLX', 'XOM', 'JNJ', 'COST',
            'HD', 'PG', 'ABBV', 'BAC', 'CVX', 'KO', 'TMUS', 'GE', 'UNH', 'AMD',
            'CSCO', 'PM', 'WFC', 'CRM', 'ABT', 'IBM', 'LIN', 'MCD', 'AXP', 'MRK',
            'DIS', 'GS', 'BX', 'RTX', 'T', 'PEP', 'CAT', 'UBER', 'TXN', 'VZ',
            'TMO', 'NOW', 'INTU', 'BKNG', 'BLK', 'C', 'BA', 'SCHW', 'QCOM', 'ISRG',
            'SPGI', 'GEV', 'ANET', 'ACN', 'AMGN', 'BSX', 'NEE', 'ADBE', 'TJX', 'DHR',
            'SYK', 'LOW', 'PFE', 'PGR', 'GILD', 'COF', 'HON', 'ETN', 'APH', 'UNP',
            'DE', 'MU', 'AMAT', 'LRCX', 'KKR', 'CMCSA', 'ADI', 'ADP', 'PANW', 'COP',
            'MDT', 'KLAC', 'NKE', 'MO', 'SNPS', 'WELL', 'CB', 'INTC', 'PLD', 'DASH',
            
            # Second 100 companies
            'CRWD', 'LMT', 'SO', 'MMC', 'ICE', 'VRTX', 'SBUX', 'AMT', 'CEG', 'BMY',
            'CME', 'PH', 'CDNS', 'DUK', 'TT', 'HCA', 'SHW', 'MCO', 'RCL', 'WM',
            'CVS', 'DELL', 'CTAS', 'ORLY', 'MCK', 'GD', 'NOC', 'MMM', 'COIN', 'CI',
            'MDLZ', 'AON', 'ECL', 'ABNB', 'TDG', 'PNC', 'APO', 'ITW', 'AJG', 'NEM',
            'MSI', 'EQIX', 'EMR', 'F', 'SLB', 'FCX', 'BDX', 'GM', 'CARR', 'NSC',
            'CSX', 'OXY', 'PSX', 'URI', 'MPC', 'TGT', 'FIS', 'GWW', 'USB', 'CMG',
            'ADSK', 'HES', 'KHC', 'HUM', 'TRV', 'SRE', 'D', 'CNC', 'PSA', 'EXC',
            'SPG', 'AFL', 'TEL', 'TROW', 'FAST', 'FANG', 'PAYX', 'AZO', 'FDX', 'EW',
            'RSG', 'CSGP', 'ROP', 'KMI', 'BK', 'PWR', 'A', 'MSCI', 'YUM', 'AEP',
            'CPRT', 'EL', 'IQV', 'CTSH', 'VST', 'PCAR', 'OTIS', 'AME', 'GIS', 'CMI',
            
            # Third 100 companies  
            'HSY', 'PRU', 'VRSK', 'DAL', 'ROST', 'WAB', 'EXR', 'CHTR', 'BKR', 'STZ',
            'KMB', 'HLT', 'FTNT', 'VMC', 'WBA', 'AIG', 'FTV', 'DVN', 'WEC', 'EA',
            'DFS', 'VICI', 'SYY', 'TSN', 'TSCO', 'HPQ', 'CL', 'NDAQ', 'KEYS', 'GLW',
            'ED', 'PCG', 'FITB', 'DOW', 'EBAY', 'ANSS', 'AVB', 'CDW', 'PPG', 'WTW',
            'MPWR', 'EIX', 'XEL', 'AWK', 'CBRE', 'MTB', 'BIIB', 'PEG', 'ES', 'HUBB',
            'UAL', 'EQR', 'TDY', 'LDOS', 'LYV', 'HBAN', 'MOH', 'KDP', 'ROK', 'SGEN',
            'STX', 'RF', 'IR', 'MRO', 'DTE', 'HAL', 'MLM', 'K', 'COO', 'LEN',
            'DXCM', 'EFX', 'CTRA', 'ZBH', 'LUV', 'POOL', 'CFG', 'CMS', 'MCHP', 'FE',
            'LNT', 'HOLX', 'GPN', 'MAR', 'RMD', 'ARE', 'INVH', 'WY', 'PFG', 'ETR',
            'LH', 'CLX', 'DOV', 'ALGN', 'NI', 'CINF', 'MTCH', 'NRG', 'TPG', 'FMC',
            
            # Final companies (300 total for now - can expand further)
            'ATO', 'BR', 'SWKS', 'EXPD', 'STE', 'WST', 'JBHT', 'NTRS', 'LVS', 'IEX',
            'SJM', 'ZBRA', 'TYL', 'CAH', 'AKAM', 'MGM', 'UDR', 'BXP', 'CNP', 'TECH'
        ]
        
        print(f"📋 S&P 500 target list: {len(self.full_sp500_list)} companies")
        sys.stdout.flush()
    
    def analyze_comprehensive_gaps(self):
        """Find ALL missing S&P 500 companies"""
        print("\n🔍 COMPREHENSIVE S&P 500 GAP ANALYSIS...")
        print("-" * 50)
        sys.stdout.flush()
        
        # Get all existing companies and their financial data status
        existing_companies = self.supabase.table('companies').select('ticker, id').execute()
        company_map = {c['ticker']: c['id'] for c in existing_companies.data}
        
        missing_companies = []
        need_financial_data = []
        complete_companies = []
        
        print("📊 Analyzing each S&P 500 company...")
        sys.stdout.flush()
        
        for i, ticker in enumerate(self.full_sp500_list):
            if ticker not in company_map:
                missing_companies.append(ticker)
                print(f"  ❌ {ticker}: Missing company profile")
            else:
                company_id = company_map[ticker]
                # Check financial data
                financial_data = self.supabase.table('financial_statements').select('id').eq('company_id', company_id).limit(1).execute()
                
                if not financial_data.data:
                    need_financial_data.append((ticker, company_id))
                    print(f"  📊 {ticker}: Needs financial data")
                else:
                    complete_companies.append(ticker)
                    if i < 50:  # Only print first 50 to avoid spam
                        print(f"  ✅ {ticker}: Complete")
            
            # Progress update every 50 companies
            if (i + 1) % 50 == 0:
                print(f"    📈 Analyzed {i + 1}/{len(self.full_sp500_list)} companies...")
                sys.stdout.flush()
        
        print(f"\n📊 COMPREHENSIVE ANALYSIS RESULTS:")
        print(f"✅ Complete companies: {len(complete_companies)}")
        print(f"❌ Missing company profiles: {len(missing_companies)}")
        print(f"📊 Need financial data: {len(need_financial_data)}")
        print(f"🎯 Total S&P 500 coverage: {len(complete_companies)}/{len(self.full_sp500_list)} ({100*len(complete_companies)/len(self.full_sp500_list):.1f}%)")
        sys.stdout.flush()
        
        return missing_companies, need_financial_data, complete_companies
    
    def load_missing_company_profiles(self, missing_companies):
        """Add missing company profiles first"""
        if not missing_companies:
            return {}
        
        print(f"\n🏢 ADDING {len(missing_companies)} MISSING COMPANY PROFILES...")
        print("-" * 55)
        sys.stdout.flush()
        
        new_companies = {}
        
        for i, ticker in enumerate(missing_companies, 1):
            try:
                print(f"[{i:3}/{len(missing_companies)}] 🏢 Adding {ticker}...")
                sys.stdout.flush()
                
                url = f"https://financialmodelingprep.com/api/v3/profile/{ticker}?apikey={self.api_key}"
                response = requests.get(url, timeout=10)
                
                if response.ok and response.json():
                    profile = response.json()[0]
                    
                    company_data = {
                        'ticker': ticker,
                        'name': profile.get('companyName', ticker),
                        'sector': profile.get('sector', 'Unknown'),
                        'industry': profile.get('industry', 'Unknown'),
                        'country': profile.get('country', 'US'),
                        'currency': profile.get('currency', 'USD'),
                        'exchange_short_name': profile.get('exchangeShortName', 'NASDAQ'),
                        'website': profile.get('website'),
                        'mkt_cap': profile.get('mktCap')
                    }
                    
                    result = self.supabase.table('companies').insert(company_data).execute()
                    
                    if result.data:
                        new_companies[ticker] = result.data[0]['id']
                        company_name = profile.get('companyName', ticker)[:40]
                        print(f"    ✅ Added {ticker} - {company_name}")
                        sys.stdout.flush()
                
                time.sleep(0.3)  # Rate limiting
                
            except Exception as e:
                print(f"    ❌ {ticker}: {e}")
                sys.stdout.flush()
        
        print(f"✅ Added {len(new_companies)} new company profiles")
        sys.stdout.flush()
        return new_companies
    
    def load_financial_data_batch(self, companies_with_ids, start_idx=0):
        """Load financial data for a batch of companies"""
        if not companies_with_ids:
            return {'success': [], 'failed': [], 'total_records': 0}
        
        print(f"\n💰 LOADING FINANCIAL DATA - BATCH STARTING AT {start_idx}")
        print(f"🎯 Companies in this batch: {len(companies_with_ids)}")
        print("-" * 60)
        sys.stdout.flush()
        
        results = {'success': [], 'failed': [], 'total_records': 0}
        
        for i, (ticker, company_id) in enumerate(companies_with_ids, 1):
            abs_position = start_idx + i
            progress = (i / len(companies_with_ids)) * 100
            
            print(f"\n[{abs_position:3}] 📊 {ticker} ({progress:5.1f}%)")
            sys.stdout.flush()
            
            company_records = 0
            
            # Load income and balance statements
            for statement_type in ['income', 'balance']:
                try:
                    endpoint = 'income-statement' if statement_type == 'income' else 'balance-sheet-statement'
                    url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?period=quarter&limit=20&apikey={self.api_key}"
                    response = requests.get(url, timeout=15)
                    
                    if response.ok and response.json():
                        data = response.json()
                        
                        for item in data:
                            try:
                                minimal_record = {
                                    'company_id': company_id,
                                    'period_end': item.get('date'),
                                    'period_type': 'quarterly',
                                    'statement_type': statement_type,
                                    'data': item
                                }
                                
                                result = self.supabase.table('financial_statements').insert(minimal_record).execute()
                                
                                if result.data:
                                    company_records += 1
                                    
                            except Exception as e:
                                if 'duplicate' not in str(e).lower():
                                    pass  # Skip individual record errors
                
                except Exception:
                    pass  # Skip endpoint errors
            
            if company_records > 0:
                results['success'].append(ticker)
                print(f"  ✅ {ticker}: {company_records} records")
            else:
                results['failed'].append(ticker)
                print(f"  ❌ {ticker}: No records")
            
            results['total_records'] += company_records
            sys.stdout.flush()
            
            # Progress checkpoint every 25 companies
            if i % 25 == 0:
                print(f"\n📊 BATCH CHECKPOINT: {i}/{len(companies_with_ids)} companies")
                print(f"   ✅ Success: {len(results['success'])}")
                print(f"   📈 Records: {results['total_records']:,}")
                sys.stdout.flush()
            
            time.sleep(0.6)  # Rate limiting
        
        return results
    
    def run_comprehensive_load(self):
        """Run comprehensive S&P 500 loading"""
        print("🚀 COMPREHENSIVE S&P 500 LOADING PROCESS")
        print("=" * 60)
        sys.stdout.flush()
        
        overall_start = time.time()
        
        # 1. Analyze gaps
        missing_companies, need_financial_data, complete_companies = self.analyze_comprehensive_gaps()
        
        # 2. Add missing company profiles
        new_companies = self.load_missing_company_profiles(missing_companies)
        
        # 3. Combine all companies that need financial data
        all_companies_for_financial = need_financial_data[:]
        for ticker, company_id in new_companies.items():
            all_companies_for_financial.append((ticker, company_id))
        
        if not all_companies_for_financial:
            print("\n🎉 ALL S&P 500 COMPANIES ARE COMPLETE!")
            sys.stdout.flush()
            return {'status': 'complete'}
        
        print(f"\n📊 READY TO LOAD FINANCIAL DATA FOR {len(all_companies_for_financial)} COMPANIES")
        sys.stdout.flush()
        
        # 4. Load financial data in batches
        all_results = {'success': [], 'failed': [], 'total_records': 0}
        batch_size = 50
        
        for batch_start in range(0, len(all_companies_for_financial), batch_size):
            batch_end = min(batch_start + batch_size, len(all_companies_for_financial))
            batch_companies = all_companies_for_financial[batch_start:batch_end]
            
            batch_results = self.load_financial_data_batch(batch_companies, batch_start)
            
            # Combine results
            all_results['success'].extend(batch_results['success'])
            all_results['failed'].extend(batch_results['failed'])
            all_results['total_records'] += batch_results['total_records']
        
        # 5. Final summary
        total_time = time.time() - overall_start
        
        print(f"\n" + "=" * 70)
        print(f"🎉 COMPREHENSIVE S&P 500 LOADING COMPLETE!")
        print(f"=" * 70)
        
        print(f"⏱️  Total time: {total_time/60:.1f} minutes")
        
        total_complete = len(complete_companies) + len(all_results['success'])
        coverage = (total_complete / len(self.full_sp500_list)) * 100
        
        print(f"🎯 FINAL S&P 500 COVERAGE: {total_complete}/{len(self.full_sp500_list)} ({coverage:.1f}%)")
        print(f"✅ Successful loads: {len(all_results['success'])}")
        print(f"📈 Financial records added: {all_results['total_records']:,}")
        
        sys.stdout.flush()
        return all_results

def main():
    print("🎯 S&P 500 EXPANDED LOADER")
    print("Comprehensive coverage beyond 50 companies")
    sys.stdout.flush()
    
    loader = SP500ExpandedLoader()
    return loader.run_comprehensive_load()

if __name__ == "__main__":
    results = main()