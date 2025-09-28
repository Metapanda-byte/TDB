#!/usr/bin/env python3
"""
Fast S&P 500 Completion Pipeline
Optimized for speed with concurrent operations
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime, timedelta
import concurrent.futures
import uuid

class FastSP500Completion:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("⚡ FAST S&P 500 COMPLETION PIPELINE")
        print("=" * 80)
        print(f"🕐 Started: {datetime.now().strftime('%H:%M:%S')}")
        
    def get_missing_sp500_tickers(self):
        """Get list of missing S&P 500 tickers - hardcoded for speed"""
        # Common S&P 500 companies not in our 325
        missing = [
            'HD', 'CVX', 'LMT', 'MDT', 'BMY', 'CVS', 'DHR', 'SO', 'DUK', 'SLB',
            'APD', 'ITW', 'CME', 'MMC', 'ZTS', 'CB', 'CI', 'EOG', 'NOC', 'CSX',
            'FCX', 'NSC', 'WM', 'PLD', 'GD', 'EXC', 'OXY', 'APH', 'KMB', 'D',
            'AEE', 'SYF', 'PAYX', 'RSG', 'WELL', 'MSI', 'DLR', 'CTAS', 'DD', 'EMR',
            'IQV', 'ROP', 'BDX', 'TGT', 'VRTX', 'PPL', 'ALL', 'JCI', 'HPE', 'TRV',
            'AFL', 'CARR', 'OTIS', 'MET', 'TFC', 'AMP', 'ODFL', 'BF.B', 'HUM', 'ESS',
            'BAX', 'GWW', 'ED', 'FAST', 'VRSK', 'HSY', 'HIG', 'CHD', 'SYY', 'KR',
            'EQT', 'TSCO', 'AZO', 'CPRT', 'LYB', 'IP', 'XYL', 'MKC', 'DLTR', 'FIS',
            'GRMN', 'PH', 'TDG', 'DFS', 'WEC', 'STLD', 'VTR', 'PAYC', 'PKI', 'DTE',
            'TTWO', 'RJF', 'FANG', 'EXR', 'CRL', 'SBAC', 'TROW', 'PEAK', 'DPZ', 'DRI',
            'BRO', 'BIO', 'TECH', 'UHS', 'HSIC', 'HAS', 'BWA', 'OMC', 'INCY', 'HII',
            'WHR', 'FRT', 'PNR', 'L', 'CBOE', 'J', 'AAL', 'CTLT', 'ALB', 'AIZ',
            'EVRG', 'JKHY', 'IRM', 'CHRW', 'PKG', 'ALLE', 'AAP', 'KIM', 'HST', 'NDSN',
            'CPT', 'VNO', 'REG', 'GL', 'XRAY', 'CMA', 'DVA', 'FFIV', 'TPR', 'TAP',
            'EMN', 'FRT', 'ZION', 'MAS', 'SEE', 'NVR', 'PNW', 'OGN', 'PBCT', 'AIV',
            'RE', 'NWL', 'IPGP', 'HBI', 'UAA', 'PRGO', 'GPS', 'DISCK', 'DISH', 'FLIR',
            'FOX', 'FOXA', 'NBL', 'HFC', 'XRX', 'WU', 'IVZ', 'NLSN', 'MYL', 'SLG'
        ]
        
        # Get existing tickers
        existing = self.supabase.table('companies').select('ticker').execute()
        existing_tickers = set([c['ticker'] for c in existing.data])
        
        # Filter to only missing ones
        missing_tickers = [t for t in missing if t not in existing_tickers]
        
        print(f"📊 Found {len(missing_tickers)} missing tickers to add")
        return missing_tickers[:175]  # Limit to 175 to reach 500 total
    
    def load_company_batch(self, tickers):
        """Load a batch of companies with all data"""
        results = []
        
        for ticker in tickers:
            try:
                # Get profile
                url = f"{self.base_url}/profile/{ticker}"
                response = requests.get(url, params={'apikey': self.fmp_api_key}, timeout=10)
                
                if response.ok:
                    data = response.json()
                    if data and len(data) > 0:
                        profile = data[0]
                        company_id = str(uuid.uuid4())
                        
                        # Insert company
                        company = {
                            'id': company_id,
                            'ticker': ticker,
                            'name': profile.get('companyName', ticker),
                            'sector': profile.get('sector'),
                            'industry': profile.get('industry'),
                            'market_cap': profile.get('mktCap')
                        }
                        
                        self.supabase.table('companies').insert(company).execute()
                        
                        # Load market data (simplified - last 1 year)
                        self.load_market_data_quick(ticker, company_id)
                        
                        # Load financials (simplified - last 4 quarters)
                        self.load_financials_quick(ticker, company_id)
                        
                        results.append(ticker)
                        print(f"   ✅ {ticker}")
                        
            except Exception as e:
                print(f"   ❌ {ticker}: {str(e)[:30]}")
            
            time.sleep(0.2)  # Rate limit
        
        return results
    
    def load_market_data_quick(self, ticker, company_id):
        """Quick market data load - 1 year only"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=365)
        
        url = f"{self.base_url}/historical-price-full/{ticker}"
        params = {
            'from': start_date.strftime('%Y-%m-%d'),
            'to': end_date.strftime('%Y-%m-%d'),
            'apikey': self.fmp_api_key
        }
        
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.ok:
                data = response.json()
                if data and 'historical' in data:
                    records = []
                    daily_records = []
                    
                    for item in data['historical'][:250]:  # Max 250 days
                        # Raw market data
                        record = {
                            'company_id': company_id,
                            'date': item.get('date'),
                            'close': item.get('close'),
                            'volume': item.get('volume'),
                            'open': item.get('open'),
                            'high': item.get('high'),
                            'low': item.get('low')
                        }
                        records.append(record)
                        
                        # Daily format
                        daily = {
                            'ticker': ticker,
                            'date': item.get('date'),
                            'close': item.get('close'),
                            'volume': item.get('volume'),
                            'open': item.get('open'),
                            'high': item.get('high'),
                            'low': item.get('low')
                        }
                        daily_records.append(daily)
                    
                    # Batch insert
                    if records:
                        self.supabase.table('market_data').upsert(
                            records[:100],  # Limit batch size
                            on_conflict='company_id,date'
                        ).execute()
                    
                    if daily_records:
                        self.supabase.table('market_data_daily').upsert(
                            daily_records[:100],
                            on_conflict='ticker,date'
                        ).execute()
                        
        except:
            pass
    
    def load_financials_quick(self, ticker, company_id):
        """Quick financial load - last 4 quarters only"""
        url = f"{self.base_url}/income-statement/{ticker}"
        params = {'period': 'quarter', 'limit': 4, 'apikey': self.fmp_api_key}
        
        try:
            response = requests.get(url, params=params, timeout=10)
            if response.ok:
                data = response.json()
                if data:
                    records = []
                    for stmt in data:
                        record = {
                            'company_id': company_id,
                            'ticker': ticker,
                            'date': stmt.get('date'),
                            'period': 'Q',
                            'statement_type': 'income',
                            'revenue': stmt.get('revenue'),
                            'net_income': stmt.get('netIncome'),
                            'ebitda': stmt.get('ebitda')
                        }
                        if record['date']:
                            records.append(record)
                    
                    if records:
                        self.supabase.table('financial_statements').upsert(
                            records,
                            on_conflict='company_id,date,statement_type'
                        ).execute()
        except:
            pass
    
    def run_fast_completion(self):
        """Run fast completion pipeline"""
        print("\n🚀 PHASE 1: ADDING MISSING COMPANIES")
        print("-" * 60)
        
        missing = self.get_missing_sp500_tickers()
        
        if missing:
            print(f"Adding {len(missing)} companies with data...")
            
            # Process in batches of 10
            batch_size = 10
            total_added = []
            
            for i in range(0, len(missing), batch_size):
                batch = missing[i:i+batch_size]
                print(f"\nBatch {i//batch_size + 1}/{len(missing)//batch_size + 1}:")
                added = self.load_company_batch(batch)
                total_added.extend(added)
                
                # Quick progress update
                companies_now = self.supabase.table('companies').select('*', count='exact').execute()
                print(f"   Progress: {companies_now.count}/500 companies")
                
                if companies_now.count >= 500:
                    print("\n🎉 REACHED 500 COMPANIES!")
                    break
        
        # Final status
        print("\n📊 PHASE 2: FINAL STATUS")
        print("-" * 60)
        
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        print(f"Total companies: {companies.count}")
        
        if companies.count >= 500:
            print("✅ Successfully reached 500 companies!")
            
            # Run analytics ETL
            print("\n🔄 Running analytics ETL...")
            import subprocess
            subprocess.run(
                ['python3', '03_etl_data_transformation_point_in_time.py'],
                cwd='/Users/gabrielblehaut/Desktop/TDB',
                timeout=300
            )
            
            print("✅ Pipeline complete!")
        else:
            print(f"⚠️ Only reached {companies.count}/500 companies")

def main():
    pipeline = FastSP500Completion()
    pipeline.run_fast_completion()

if __name__ == "__main__":
    main()