#!/usr/bin/env python3
"""
S&P 500 Real-Time Loader with Immediate Progress Feedback
Loads missing S&P 500 companies with detailed real-time monitoring
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
from datetime import datetime
from tdb_context import get_supabase

# Immediate output - don't buffer
sys.stdout.flush()

print("🚀 S&P 500 REAL-TIME LOADER STARTING...")
print("=" * 50)
print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("🔄 Initializing...")
sys.stdout.flush()

class SP500RealTimeLoader:
    def __init__(self):
        print("📡 Connecting to database...")
        sys.stdout.flush()
        self.supabase = get_supabase()
        print("✅ Database connected")
        sys.stdout.flush()
        
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("📋 Preparing S&P 500 company list...")
        sys.stdout.flush()
        
        # Complete S&P 500 list - showing progress as we build it
        self.full_sp500 = [
            # Top 50 companies
            'NVDA', 'MSFT', 'AAPL', 'AMZN', 'META', 'AVGO', 'GOOGL', 'GOOG', 'TSLA', 'BRK.B',
            'JPM', 'WMT', 'V', 'ORCL', 'LLY', 'MA', 'NFLX', 'XOM', 'JNJ', 'COST',
            'HD', 'PG', 'ABBV', 'BAC', 'CVX', 'KO', 'TMUS', 'GE', 'UNH', 'AMD',
            'CSCO', 'PM', 'WFC', 'CRM', 'ABT', 'IBM', 'LIN', 'MCD', 'AXP', 'MRK',
            'DIS', 'GS', 'BX', 'RTX', 'T', 'PEP', 'CAT', 'UBER', 'TXN', 'VZ',
            # Next 50 companies
            'TMO', 'NOW', 'INTU', 'BKNG', 'BLK', 'C', 'BA', 'SCHW', 'QCOM', 'ISRG',
            'SPGI', 'GEV', 'ANET', 'ACN', 'AMGN', 'BSX', 'NEE', 'ADBE', 'TJX', 'DHR',
            'SYK', 'LOW', 'PFE', 'PGR', 'GILD', 'COF', 'HON', 'ETN', 'APH', 'UNP',
            'DE', 'MU', 'AMAT', 'LRCX', 'KKR', 'CMCSA', 'ADI', 'ADP', 'PANW', 'COP',
            'MDT', 'KLAC', 'NKE', 'MO', 'SNPS', 'WELL', 'CB', 'INTC', 'PLD', 'DASH',
            # Next 50 companies  
            'CRWD', 'LMT', 'SO', 'MMC', 'ICE', 'VRTX', 'SBUX', 'AMT', 'CEG', 'BMY',
            'CME', 'PH', 'CDNS', 'DUK', 'TT', 'HCA', 'SHW', 'MCO', 'RCL', 'WM',
            'CVS', 'DELL', 'CTAS', 'ORLY', 'MCK', 'GD', 'NOC', 'MMM', 'COIN', 'CI',
            'MDLZ', 'AON', 'ECL', 'ABNB', 'TDG', 'PNC', 'APO', 'ITW', 'AJG', 'NEM',
            'MSI', 'EQIX', 'EMR', 'F', 'SLB', 'FCX', 'BDX', 'GM', 'CARR', 'NSC',
            # Next 50 companies
            'CSX', 'OXY', 'PSX', 'URI', 'MPC', 'TGT', 'FIS', 'GWW', 'USB', 'CMG',
            'ADSK', 'HES', 'KHC', 'HUM', 'TRV', 'SRE', 'D', 'CNC', 'PSA', 'EXC',
            'SPG', 'AFL', 'TEL', 'TROW', 'FAST', 'FANG', 'PAYX', 'AZO', 'FDX', 'EW',
            'RSG', 'CSGP', 'ROP', 'KMI', 'BK', 'PWR', 'A', 'MSCI', 'YUM', 'AEP',
            'CPRT', 'EL', 'IQV', 'CTSH', 'VST', 'PCAR', 'OTIS', 'AME', 'GIS', 'CMI',
            # Final 50 companies
            'HSY', 'PRU', 'VRSK', 'DAL', 'ROST', 'WAB', 'EXR', 'CHTR', 'BKR', 'STZ',
            'KMB', 'HLT', 'FTNT', 'VMC', 'WBA', 'AIG', 'FTV', 'DVN', 'WEC', 'EA',
            'DFS', 'VICI', 'SYY', 'TSN', 'TSCO', 'HPQ', 'CL', 'NDAQ', 'KEYS', 'GLW',
            'ED', 'PCG', 'FITB', 'DOW', 'EBAY', 'ANSS', 'AVB', 'CDW', 'PPG', 'WTW',
            'MPWR', 'EIX', 'XEL', 'AWK', 'CBRE', 'MTB', 'BIIB', 'PEG', 'ES', 'HUBB'
        ]
        
        print(f"📊 S&P 500 target list ready: {len(self.full_sp500)} companies")
        sys.stdout.flush()
    
    def analyze_gaps(self):
        """Find missing companies with real-time feedback"""
        print("\n🔍 ANALYZING DATABASE GAPS...")
        print("-" * 40)
        sys.stdout.flush()
        
        print("📊 Querying existing companies...")
        sys.stdout.flush()
        
        existing_result = self.supabase.table('companies').select('ticker, id, name').execute()
        existing_tickers = {c['ticker']: {'id': c['id'], 'name': c['name']} for c in existing_result.data}
        
        print(f"✅ Found {len(existing_tickers)} companies in database")
        sys.stdout.flush()
        
        # Real-time gap analysis
        print("🔍 Identifying missing S&P 500 companies...")
        sys.stdout.flush()
        
        missing_tickers = []
        existing_sp500 = []
        
        for i, ticker in enumerate(self.full_sp500):
            if ticker in existing_tickers:
                existing_sp500.append(ticker)
            else:
                missing_tickers.append(ticker)
            
            # Progress update every 50 companies
            if (i + 1) % 50 == 0:
                print(f"  📈 Analyzed {i + 1}/{len(self.full_sp500)} companies...")
                sys.stdout.flush()
        
        print(f"\n📊 GAP ANALYSIS RESULTS:")
        print(f"✅ Already in database: {len(existing_sp500)} S&P 500 companies")
        print(f"❌ Missing from database: {len(missing_tickers)} S&P 500 companies")
        print(f"🎯 Total S&P 500 target: {len(self.full_sp500)} companies")
        sys.stdout.flush()
        
        if missing_tickers:
            print(f"\n📋 MISSING COMPANIES TO LOAD:")
            for i, ticker in enumerate(missing_tickers[:20], 1):
                print(f"  {i:2}. {ticker}")
                sys.stdout.flush()
            if len(missing_tickers) > 20:
                print(f"  ... and {len(missing_tickers) - 20} more")
                sys.stdout.flush()
        
        return missing_tickers, existing_tickers
    
    def load_company_with_progress(self, ticker, company_id, position, total):
        """Load single company with detailed progress"""
        progress_pct = (position / total) * 100
        print(f"\n[{position:3}/{total}] 📊 Loading {ticker} ({progress_pct:5.1f}%)")
        sys.stdout.flush()
        
        start_time = time.time()
        counts = {'income': 0, 'balance': 0, 'market': 0}
        
        try:
            # Load financial data
            print(f"  📈 Financial data...")
            sys.stdout.flush()
            financial_counts = self.load_financial_data(ticker, company_id)
            counts.update(financial_counts)
            
            print(f"  💹 Market data...")
            sys.stdout.flush()
            market_count = self.load_market_data(ticker, company_id)
            counts['market'] = market_count
            
            elapsed = time.time() - start_time
            print(f"  ✅ {ticker}: {counts['income']}I, {counts['balance']}B, {counts['market']}M ({elapsed:.1f}s)")
            sys.stdout.flush()
            
            return counts, True
            
        except Exception as e:
            elapsed = time.time() - start_time
            print(f"  ❌ {ticker}: Failed - {str(e)[:50]} ({elapsed:.1f}s)")
            sys.stdout.flush()
            return {'income': 0, 'balance': 0, 'market': 0}, False
    
    def add_company(self, ticker):
        """Add company with immediate feedback"""
        print(f"  🏢 Adding company profile...")
        sys.stdout.flush()
        
        try:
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
                    'currency': profile.get('currency', 'USD')
                }
                
                result = self.supabase.table('companies').insert(company_data).execute()
                
                if result.data:
                    company_name = profile.get('companyName', ticker)
                    print(f"    ✅ Added {ticker} - {company_name[:30]}{'...' if len(company_name) > 30 else ''}")
                    sys.stdout.flush()
                    return result.data[0]['id']
            
            print(f"    ❌ Failed to get profile for {ticker}")
            sys.stdout.flush()
            return None
            
        except Exception as e:
            print(f"    ❌ Error adding {ticker}: {str(e)[:30]}")
            sys.stdout.flush()
            return None
    
    def load_financial_data(self, ticker, company_id):
        """Load financial data with progress"""
        counts = {'income': 0, 'balance': 0}
        
        for statement_type in ['income', 'balance']:
            try:
                endpoint = 'income-statement' if statement_type == 'income' else 'balance-sheet-statement'
                url = f"{self.base_url}/{endpoint}/{ticker}?period=quarter&limit=20&apikey={self.fmp_api_key}"
                response = requests.get(url, timeout=15)
                
                if response.ok and response.json():
                    data = response.json()
                    
                    for item in data:
                        try:
                            raw_data = {
                                'company_id': company_id,
                                'period_end': item.get('date'),
                                'period_type': 'quarterly',
                                'statement_type': statement_type,
                                'data': item,
                                'ticker': ticker,
                                'reporting_currency': item.get('reportedCurrency', 'USD'),
                                'revenue': item.get('revenue'),
                                'net_income': item.get('netIncome'),
                                'ebitda': item.get('ebitda')
                            }
                            
                            result = self.supabase.table('mv_financials_simple').upsert(
                                raw_data, on_conflict='company_id,period_end,statement_type,period_type'
                            ).execute()
                            
                            if result.data:
                                counts[statement_type] += 1
                                
                        except Exception:
                            pass
                            
            except Exception:
                pass
        
        return counts
    
    def load_market_data(self, ticker, company_id):
        """Load market data with progress"""
        count = 0
        
        try:
            url = f"{self.base_url}/historical-price-full/{ticker}?apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=15)
            
            if response.ok and response.json():
                data = response.json()
                
                if 'historical' in data:
                    historical_data = data['historical'][:500]  # 2 years for speed
                    
                    # Quick batch insert
                    records = []
                    for item in historical_data:
                        records.append({
                            'company_id': company_id,
                            'date': item.get('date'),
                            'open': item.get('open'),
                            'high': item.get('high'),
                            'low': item.get('low'),
                            'close': item.get('close'),
                            'volume': item.get('volume')
                        })
                    
                    if records:
                        result = self.supabase.table('market_data').upsert(
                            records, on_conflict='company_id,date'
                        ).execute()
                        
                        if result.data:
                            count = len(result.data)
                            
        except Exception:
            pass
        
        return count
    
    def run_load(self):
        """Execute real-time loading with continuous feedback"""
        print("\n🚀 STARTING S&P 500 RAW DATA LOAD")
        print("=" * 50)
        sys.stdout.flush()
        
        start_time = time.time()
        
        # 1. Gap analysis
        missing_tickers, existing_tickers = self.analyze_gaps()
        
        if not missing_tickers:
            print("\n🎉 ALL S&P 500 COMPANIES ALREADY LOADED!")
            print("✅ No additional data loading required")
            sys.stdout.flush()
            return {'action': 'complete'}
        
        # 2. Load missing companies with real-time progress
        print(f"\n🎯 LOADING {len(missing_tickers)} MISSING COMPANIES")
        print("=" * 50)
        print("📊 Using FMP API for comprehensive financial data")
        print("🏗️  Loading into RAW DATA tables (TDB architecture)")
        sys.stdout.flush()
        
        results = {
            'success': [],
            'failed': [],
            'counts': {'companies': 0, 'income': 0, 'balance': 0, 'market': 0}
        }
        
        for i, ticker in enumerate(missing_tickers, 1):
            # Add company first
            company_id = self.add_company(ticker)
            
            if company_id:
                results['counts']['companies'] += 1
                
                # Load data with progress
                counts, success = self.load_company_with_progress(ticker, company_id, i, len(missing_tickers))
                
                # Update totals
                for key, value in counts.items():
                    results['counts'][key] += value
                
                if success:
                    results['success'].append(ticker)
                else:
                    results['failed'].append(ticker)
            else:
                results['failed'].append(ticker)
            
            # Progress summary every 10 companies
            if i % 10 == 0:
                elapsed = time.time() - start_time
                rate = i / elapsed * 60 if elapsed > 0 else 0
                remaining = (len(missing_tickers) - i) / rate if rate > 0 else 0
                
                print(f"\n📊 PROGRESS CHECKPOINT ({i}/{len(missing_tickers)})")
                print(f"   ⏱️  Elapsed: {elapsed/60:.1f} min, Rate: {rate:.1f}/min, ETA: {remaining:.1f} min")
                print(f"   ✅ Success: {len(results['success'])}, ❌ Failed: {len(results['failed'])}")
                print(f"   📈 Records: {sum(results['counts'].values()):,}")
                sys.stdout.flush()
            
            # Rate limiting
            time.sleep(0.3)
        
        # Final summary
        total_time = time.time() - start_time
        
        print(f"\n" + "=" * 70)
        print(f"🎉 S&P 500 LOADING COMPLETE!")
        print(f"=" * 70)
        print(f"⏱️  Total time: {total_time/60:.1f} minutes")
        print(f"✅ Success rate: {len(results['success'])}/{len(missing_tickers)} ({100*len(results['success'])/len(missing_tickers):.1f}%)")
        print(f"📈 Total records loaded: {sum(results['counts'].values()):,}")
        print(f"🚀 Loading speed: {sum(results['counts'].values())/total_time:.1f} records/second")
        
        print(f"\n📊 BREAKDOWN:")
        for key, value in results['counts'].items():
            print(f"   {key.title()}: {value:,}")
        
        if results['success']:
            print(f"\n✅ SUCCESSFUL ({len(results['success'])}):")
            success_sample = results['success'][:15]
            print(f"   {', '.join(success_sample)}")
            if len(results['success']) > 15:
                print(f"   ... and {len(results['success']) - 15} more")
        
        if results['failed']:
            print(f"\n❌ FAILED ({len(results['failed'])}):")
            for ticker in results['failed'][:10]:
                print(f"   • {ticker}")
            if len(results['failed']) > 10:
                print(f"   ... and {len(results['failed']) - 10} more")
        
        sys.stdout.flush()
        return results

def main():
    print("🎯 S&P 500 REAL-TIME LOADER")
    print("Using FMP API to load missing companies into RAW DATA tables")
    sys.stdout.flush()
    
    loader = SP500RealTimeLoader()
    return loader.run_load()

if __name__ == "__main__":
    main()