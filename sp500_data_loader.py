#!/usr/bin/env python3
"""
S&P 500 Complete Data Loader
Loads comprehensive financial and market data for all S&P 500 companies
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
import json
from datetime import datetime, timedelta
import concurrent.futures
from tdb_context import get_supabase
from typing import List, Dict, Any, Tuple

class SP500DataLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        # S&P 500 companies list (current as of 2025)
        self.sp500_tickers = [
            'NVDA', 'MSFT', 'AAPL', 'AMZN', 'META', 'AVGO', 'GOOGL', 'GOOG', 'TSLA', 
            'BRK.B', 'JPM', 'WMT', 'V', 'ORCL', 'LLY', 'MA', 'NFLX', 'XOM', 'JNJ', 
            'COST', 'HD', 'PLTR', 'PG', 'ABBV', 'BAC', 'CVX', 'KO', 'TMUS', 'GE', 
            'UNH', 'AMD', 'CSCO', 'PM', 'WFC', 'MS', 'CRM', 'ABT', 'IBM', 'LIN', 
            'GS', 'MCD', 'AXP', 'MRK', 'DIS', 'RTX', 'T', 'PEP', 'CAT', 'UBER', 
            'TXN', 'VZ', 'TMO', 'NOW', 'INTU', 'BKNG', 'BLK', 'C', 'BA', 'SCHW', 
            'QCOM', 'ISRG', 'SPGI', 'GEV', 'ANET', 'ACN', 'AMGN', 'BSX', 'NEE', 
            'ADBE', 'TJX', 'DHR', 'SYK', 'LOW', 'PFE', 'PGR', 'GILD', 'COF', 'HON', 
            'ETN', 'APH', 'UNP', 'DE', 'MU', 'BX', 'AMAT', 'LRCX', 'KKR', 'CMCSA',
            'ADI', 'ADP', 'PANW', 'COP', 'MDT', 'KLAC', 'NKE', 'MO', 'SNPS', 'WELL',
            'CB', 'INTC', 'PLD', 'DASH', 'CRWD', 'LMT', 'SO', 'MMC', 'ICE', 'VRTX',
            'SBUX', 'AMT', 'CEG', 'BMY', 'CME', 'PH', 'CDNS', 'DUK', 'TT', 'HCA',
            'SHW', 'MCO', 'RCL', 'WM', 'CVS', 'DELL', 'CTAS', 'ORLY', 'MCK', 'GD',
            'NOC', 'MMM', 'COIN', 'CI', 'MDLZ', 'AON', 'ECL', 'ABNB', 'TDG', 'PNC',
            'APO', 'ITW', 'AJG', 'NEM', 'MSI', 'EQIX', 'EMR', 'F', 'SLB', 'FCX',
            'BDX', 'GM', 'CARR', 'NSC', 'CSX', 'OXY', 'PSX', 'URI', 'MPC', 'TGT',
            'FIS', 'GWW', 'USB', 'CMG', 'ADSK', 'HES', 'KHC', 'HUM', 'TRV', 'SRE',
            'D', 'CNC', 'PSA', 'EXC', 'SPG', 'AFL', 'TEL', 'TROW', 'FAST', 'FANG',
            'PAYX', 'AZO', 'FDX', 'EW', 'RSG', 'CSGP', 'ROP', 'KMI', 'BK', 'PWR',
            'A', 'MSCI', 'YUM', 'AEP', 'CPRT', 'EL', 'IQV', 'CTSH', 'VST', 'PCAR',
            'OTIS', 'AME', 'GIS', 'CMI', 'HSY', 'PRU', 'VRSK', 'DAL', 'ROST', 'WAB',
            'EXR', 'CHTR', 'BKR', 'STZ', 'KMB', 'HLT', 'FTNT', 'VMC', 'WBA', 'AIG',
            'FTV', 'DVN', 'WEC', 'EA', 'DFS', 'VICI', 'SYY', 'TSN', 'TSCO', 'HPQ',
            'CL', 'NDAQ', 'KEYS', 'GLW', 'ED', 'PCG', 'FITB', 'DOW', 'EBAY', 'ANSS',
            'AVB', 'CDW', 'PPG', 'WTW', 'MPWR', 'EIX', 'XEL', 'AWK', 'CBRE', 'MTB',
            'BIIB', 'PEG', 'ES', 'HUBB', 'UAL', 'EQR', 'TDY', 'LDOS', 'LYV', 'HBAN',
            'MOH', 'KDP', 'ROK', 'SGEN', 'STX', 'RF', 'IR', 'MRO', 'DTE', 'HAL',
            'MLM', 'K', 'COO', 'LEN', 'DXCM', 'EFX', 'CTRA', 'ZBH', 'LUV', 'POOL',
            'CFG', 'CMS', 'MCHP', 'FE', 'LNT', 'HOLX', 'GPN', 'MAR', 'RMD', 'ARE',
            'INVH', 'WY', 'PFG', 'ETR', 'LH', 'CLX', 'DOV', 'ALGN', 'NI', 'CINF',
            'MTCH', 'NRG', 'TPG', 'FMC', 'ATO', 'BR', 'SWKS', 'EXPD', 'STE', 'WST',
            'JBHT', 'NTRS', 'LVS', 'IEX', 'SJM', 'ZBRA', 'TYL', 'CAH', 'AKAM', 'MGM',
            'UDR', 'BXP', 'CNP', 'TECH', 'WRB', 'WAT', 'ILMN', 'JKHY', 'NDSN', 'TTWO',
            'SMCI', 'KEY', 'AVY', 'INCY', 'TRMB', 'MOS', 'CBOE', 'CF', 'PKI', 'STT',
            'REG', 'ENPH', 'VRSN', 'CHRW', 'ALB', 'GPC', 'PODD', 'AES', 'TFX', 'WDC',
            'IPG', 'EPAM', 'AMCR', 'HST', 'OMC', 'MKC', 'MAA', 'BALL', 'FFIV', 'J',
            'XRAY', 'ESS', 'SWK', 'TAP', 'LW', 'PAYC', 'KIM', 'MRNA', 'DRI', 'CPT',
            'FRT', 'BEN', 'CTVA', 'SEDG', 'AIZ', 'CCL', 'NCLH', 'CPB', 'JBL', 'WHR',
            'CZR', 'TPX', 'PNW', 'HII', 'HAS', 'BG', 'APA', 'ZION', 'RL', 'IVZ',
            'BWA', 'MHK', 'AIR'
        ]
        
        # Track progress
        self.progress = {
            'total_companies': len(self.sp500_tickers),
            'completed': 0,
            'failed': [],
            'start_time': None
        }
        
    def check_existing_companies(self) -> Dict[str, str]:
        """Check which companies already exist in the database"""
        print("🔍 Checking existing companies...")
        
        existing_result = self.supabase.table('companies').select('ticker, id').execute()
        existing_companies = {c['ticker']: c['id'] for c in existing_result.data}
        
        print(f"✅ Found {len(existing_companies)} existing companies")
        print(f"📊 Need to add {len(self.sp500_tickers) - len(existing_companies)} new companies")
        
        return existing_companies
    
    def add_missing_companies(self, existing_companies: Dict[str, str]) -> Dict[str, str]:
        """Add missing companies to the companies table"""
        print("➕ Adding missing companies to database...")
        
        missing_tickers = [ticker for ticker in self.sp500_tickers if ticker not in existing_companies]
        
        if not missing_tickers:
            print("✅ All S&P 500 companies already exist")
            return existing_companies
        
        print(f"📝 Adding {len(missing_tickers)} new companies...")
        
        # Get company profiles from FMP
        added_count = 0
        for ticker in missing_tickers:
            try:
                # Get company profile
                url = f"{self.base_url}/profile/{ticker}?apikey={self.fmp_api_key}"
                response = requests.get(url, timeout=10)
                
                if response.ok and response.json():
                    profile = response.json()[0]
                    
                    company_data = {
                        'ticker': ticker,
                        'name': profile.get('companyName', ticker),
                        'sector': profile.get('sector', 'Unknown'),
                        'industry': profile.get('industry', 'Unknown'),
                        'country': profile.get('country', 'US'),
                        'exchange_short_name': profile.get('exchangeShortName', 'NASDAQ'),
                        'mkt_cap': profile.get('mktCap'),
                        'website': profile.get('website'),
                        'description': profile.get('description'),
                        'ceo': profile.get('ceo'),
                        'full_time_employees': profile.get('fullTimeEmployees'),
                        'currency': profile.get('currency', 'USD'),
                        'image': profile.get('image'),
                        'ipo_date': profile.get('ipoDate'),
                        'is_actively_trading': profile.get('isActivelyTrading', True)
                    }
                    
                    result = self.supabase.table('companies').insert(company_data).execute()
                    
                    if result.data:
                        existing_companies[ticker] = result.data[0]['id']
                        added_count += 1
                        print(f"  ✅ Added {ticker} - {profile.get('companyName', 'N/A')}")
                    
                time.sleep(0.1)  # Rate limiting
                    
            except Exception as e:
                print(f"  ❌ Failed to add {ticker}: {e}")
                self.progress['failed'].append(f"{ticker} (profile): {str(e)}")
        
        print(f"✅ Added {added_count} new companies")
        return existing_companies
    
    def fetch_financial_data(self, ticker: str, data_type: str, period: str = 'quarter', limit: int = 20) -> List[Dict]:
        """Fetch financial data from FMP API"""
        try:
            if data_type == 'income':
                endpoint = 'income-statement'
            elif data_type == 'balance':
                endpoint = 'balance-sheet-statement'
            elif data_type == 'cashflow':
                endpoint = 'cash-flow-statement'
            elif data_type == 'market':
                endpoint = 'historical-price-full'
            else:
                raise ValueError(f"Unknown data type: {data_type}")
            
            if data_type == 'market':
                url = f"{self.base_url}/{endpoint}/{ticker}?apikey={self.fmp_api_key}"
            else:
                url = f"{self.base_url}/{endpoint}/{ticker}?period={period}&limit={limit}&apikey={self.fmp_api_key}"
            
            response = requests.get(url, timeout=30)
            
            if response.ok:
                data = response.json()
                if data_type == 'market' and 'historical' in data:
                    return data['historical'][:limit * 4]  # Get ~5 years of daily data
                elif isinstance(data, list):
                    return data
            
            return []
            
        except Exception as e:
            print(f"❌ Error fetching {data_type} data for {ticker}: {e}")
            return []
    
    def load_company_data(self, ticker: str, company_id: str) -> Dict[str, int]:
        """Load all data for a single company"""
        print(f"\n📊 Loading data for {ticker}...")
        
        loaded_counts = {
            'income': 0,
            'balance': 0,
            'cashflow': 0,
            'market': 0
        }
        
        # Load financial statements (5 years = 20 quarters)
        for statement_type in ['income', 'balance', 'cashflow']:
            data = self.fetch_financial_data(ticker, statement_type, 'quarter', 20)
            
            if data:
                for item in data:
                    try:
                        result = self.supabase.table('financial_statements').upsert({
                            'company_id': company_id,
                            'period_end': item.get('date') or item.get('calendarDate'),
                            'period_type': 'quarterly',
                            'statement_type': statement_type,
                            'data': item,
                            'reported_currency': item.get('reportedCurrency', 'USD'),
                        }, on_conflict='company_id,period_end,statement_type,period_type').execute()
                        
                        if result.data:
                            loaded_counts[statement_type] += 1
                            
                    except Exception as e:
                        print(f"  ❌ Error loading {statement_type} statement: {e}")
        
        # Load market data (5 years of daily data)
        market_data = self.fetch_financial_data(ticker, 'market', limit=1000)
        
        if market_data:
            # Batch load market data (100 records at a time for efficiency)
            batch_size = 100
            for i in range(0, len(market_data), batch_size):
                batch = market_data[i:i + batch_size]
                market_records = []
                
                for item in batch:
                    market_records.append({
                        'ticker': ticker,
                        'date': item.get('date'),
                        'open': item.get('open'),
                        'high': item.get('high'),
                        'low': item.get('low'),
                        'close': item.get('close'),
                        'volume': item.get('volume'),
                        'adjusted_close': item.get('adjClose'),
                        'price_usd': item.get('close'),  # Assuming USD for S&P 500
                        'data_source': 'fmp'
                    })
                
                try:
                    result = self.supabase.table('market_data_daily').upsert(
                        market_records,
                        on_conflict='ticker,date'
                    ).execute()
                    
                    if result.data:
                        loaded_counts['market'] += len(result.data)
                        
                except Exception as e:
                    print(f"  ❌ Error loading market data batch: {e}")
        
        return loaded_counts
    
    def load_batch(self, ticker_batch: List[str], companies: Dict[str, str]) -> Dict[str, Any]:
        """Load data for a batch of companies"""
        batch_results = {
            'success': [],
            'failed': [],
            'counts': {'income': 0, 'balance': 0, 'cashflow': 0, 'market': 0}
        }
        
        for ticker in ticker_batch:
            if ticker in companies:
                try:
                    counts = self.load_company_data(ticker, companies[ticker])
                    
                    # Update totals
                    for key, value in counts.items():
                        batch_results['counts'][key] += value
                    
                    batch_results['success'].append(ticker)
                    print(f"  ✅ {ticker}: {counts['income']}I, {counts['balance']}B, {counts['cashflow']}C, {counts['market']}M")
                    
                except Exception as e:
                    error_msg = f"{ticker}: {str(e)}"
                    batch_results['failed'].append(error_msg)
                    print(f"  ❌ {ticker} failed: {e}")
            else:
                batch_results['failed'].append(f"{ticker}: Company not found in database")
        
        return batch_results
    
    def load_sp500_data(self, batch_size: int = 10, max_workers: int = 3) -> Dict[str, Any]:
        """Load data for all S&P 500 companies"""
        print("🚀 S&P 500 COMPREHENSIVE DATA LOADER")
        print("=" * 60)
        
        self.progress['start_time'] = time.time()
        
        # 1. Setup companies
        existing_companies = self.check_existing_companies()
        companies = self.add_missing_companies(existing_companies)
        
        print(f"\n📋 Ready to load data for {len(companies)} companies")
        print(f"🎯 Target: {len(self.sp500_tickers)} S&P 500 companies")
        
        # 2. Create batches
        ticker_batches = []
        for i in range(0, len(self.sp500_tickers), batch_size):
            batch = self.sp500_tickers[i:i + batch_size]
            ticker_batches.append(batch)
        
        print(f"📦 Created {len(ticker_batches)} batches of {batch_size} companies each")
        
        # 3. Load data with parallel processing
        all_results = {
            'success': [],
            'failed': [],
            'total_counts': {'income': 0, 'balance': 0, 'cashflow': 0, 'market': 0}
        }
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            print(f"\n⚡ Processing {len(ticker_batches)} batches with {max_workers} workers...")
            
            future_to_batch = {
                executor.submit(self.load_batch, batch, companies): i
                for i, batch in enumerate(ticker_batches)
            }
            
            for future in concurrent.futures.as_completed(future_to_batch):
                batch_num = future_to_batch[future]
                
                try:
                    batch_results = future.result()
                    
                    # Update overall results
                    all_results['success'].extend(batch_results['success'])
                    all_results['failed'].extend(batch_results['failed'])
                    
                    for key, value in batch_results['counts'].items():
                        all_results['total_counts'][key] += value
                    
                    self.progress['completed'] += len(batch_results['success'])
                    
                    # Progress update
                    elapsed = time.time() - self.progress['start_time']
                    progress_pct = (self.progress['completed'] / len(self.sp500_tickers)) * 100
                    
                    print(f"📦 Batch {batch_num + 1}/{len(ticker_batches)} complete")
                    print(f"   Progress: {progress_pct:.1f}% ({self.progress['completed']}/{len(self.sp500_tickers)} companies)")
                    print(f"   Elapsed: {elapsed:.1f}s")
                    
                except Exception as e:
                    print(f"❌ Batch {batch_num + 1} failed: {e}")
                    all_results['failed'].append(f"Batch {batch_num + 1}: {str(e)}")
        
        return all_results
    
    def generate_summary_report(self, results: Dict[str, Any]) -> None:
        """Generate comprehensive summary report"""
        elapsed_time = time.time() - self.progress['start_time']
        
        print("\n" + "=" * 70)
        print("📊 S&P 500 DATA LOADING SUMMARY REPORT")
        print("=" * 70)
        
        print(f"\n⏱️  PERFORMANCE METRICS:")
        print(f"• Total time: {elapsed_time:.1f} seconds ({elapsed_time/60:.1f} minutes)")
        print(f"• Companies processed: {len(results['success'])}/{len(self.sp500_tickers)}")
        print(f"• Success rate: {(len(results['success'])/len(self.sp500_tickers))*100:.1f}%")
        print(f"• Average time per company: {elapsed_time/len(self.sp500_tickers):.1f}s")
        
        print(f"\n📈 DATA LOADED:")
        for data_type, count in results['total_counts'].items():
            print(f"• {data_type.title()} statements: {count:,}")
        
        total_records = sum(results['total_counts'].values())
        print(f"• Total records: {total_records:,}")
        print(f"• Records per second: {total_records/elapsed_time:.1f}")
        
        if results['failed']:
            print(f"\n❌ FAILED COMPANIES ({len(results['failed'])}):")
            for failure in results['failed'][:10]:  # Show first 10 failures
                print(f"  • {failure}")
            if len(results['failed']) > 10:
                print(f"  ... and {len(results['failed']) - 10} more failures")
        
        print(f"\n✅ SUCCESSFUL COMPANIES ({len(results['success'])}):")
        success_sample = results['success'][:20] if len(results['success']) > 20 else results['success']
        print(f"  Sample: {', '.join(success_sample)}")
        if len(results['success']) > 20:
            print(f"  ... and {len(results['success']) - 20} more")
        
        print(f"\n🎯 NEXT STEPS:")
        print(f"• Run ETL pipeline to generate analytics tables")
        print(f"• Refresh materialized views to include new companies")
        print(f"• Verify data quality and completeness")
        print(f"• Update smart query router if needed")
        
        print("\n" + "=" * 70)

def main():
    """Run the S&P 500 data loading process"""
    loader = SP500DataLoader()
    
    print(f"🎯 Starting S&P 500 data load for {len(loader.sp500_tickers)} companies")
    print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Load all data
    results = loader.load_sp500_data(
        batch_size=10,  # Process 10 companies at a time
        max_workers=3   # 3 parallel threads
    )
    
    # Generate report
    loader.generate_summary_report(results)
    
    return results

if __name__ == "__main__":
    results = main()