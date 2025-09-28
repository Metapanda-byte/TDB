#!/usr/bin/env python3
"""
Load Remaining 175 S&P 500 Companies
Completes the full S&P 500 universe by adding missing companies
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime
import pandas as pd

class SP500CompanyLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("🏢 S&P 500 COMPANY LOADER - COMPLETING UNIVERSE")
        print("=" * 80)
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    def get_missing_sp500_companies(self):
        """Get list of S&P 500 companies not yet in database"""
        print("\n🔍 IDENTIFYING MISSING S&P 500 COMPANIES")
        print("-" * 60)
        
        # Get current S&P 500 list from API
        url = f"{self.base_url}/sp500_constituent"
        params = {'apikey': self.fmp_api_key}
        
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.ok:
                sp500_list = response.json()
                sp500_tickers = set([c['symbol'] for c in sp500_list])
                
                # Get existing companies
                existing = self.supabase.table('companies').select('ticker').execute()
                existing_tickers = set([c['ticker'] for c in existing.data])
                
                # Find missing companies
                missing_tickers = sp500_tickers - existing_tickers
                
                # Get company details for missing tickers
                missing_companies = []
                for company in sp500_list:
                    if company['symbol'] in missing_tickers:
                        missing_companies.append({
                            'ticker': company['symbol'],
                            'name': company['name'],
                            'sector': company.get('sector', 'Unknown'),
                            'industry': company.get('subSector', 'Unknown')
                        })
                
                print(f"📊 Total S&P 500 companies: {len(sp500_tickers)}")
                print(f"✅ Already in database: {len(existing_tickers)}")
                print(f"⏳ Missing companies: {len(missing_companies)}")
                
                if missing_companies:
                    print(f"\n📋 Sample missing companies:")
                    for company in missing_companies[:10]:
                        print(f"   • {company['ticker']:<6} {company['name'][:40]}")
                    if len(missing_companies) > 10:
                        print(f"   ... and {len(missing_companies) - 10} more")
                
                return missing_companies
            else:
                print(f"❌ Failed to get S&P 500 list: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error getting S&P 500 list: {str(e)}")
            return []
    
    def load_company_with_all_data(self, company_info):
        """Load company with profile, market data, and financial data"""
        ticker = company_info['ticker']
        
        print(f"\n📊 Loading {ticker}: {company_info['name'][:40]}...")
        
        # 1. Get company profile for more details
        profile_url = f"{self.base_url}/profile/{ticker}"
        params = {'apikey': self.fmp_api_key}
        
        try:
            response = requests.get(profile_url, params=params, timeout=30)
            if response.ok:
                profile = response.json()
                if profile and len(profile) > 0:
                    profile = profile[0]
                    
                    # Create company record
                    import uuid
                    company_id = str(uuid.uuid4())
                    
                    company_record = {
                        'id': company_id,
                        'ticker': ticker,
                        'name': profile.get('companyName', company_info['name']),
                        'sector': profile.get('sector', company_info.get('sector', 'Unknown')),
                        'industry': profile.get('industry', company_info.get('industry', 'Unknown')),
                        'market_cap': profile.get('mktCap'),
                        'country': profile.get('country', 'US'),
                        'exchange': profile.get('exchangeShortName', 'NYSE'),
                        'ipo_date': profile.get('ipoDate'),
                        'website': profile.get('website'),
                        'description': profile.get('description'),
                        'ceo': profile.get('ceo'),
                        'employees': profile.get('fullTimeEmployees'),
                        'headquarters': profile.get('city'),
                        'state': profile.get('state')
                    }
                    
                    # Insert company
                    result = self.supabase.table('companies').insert(company_record).execute()
                    
                    if result.data:
                        print(f"   ✅ Company profile loaded")
                        
                        # 2. Load market data (5 years)
                        self.load_market_data(ticker, company_id)
                        
                        # 3. Load financial data
                        self.load_financial_data(ticker, company_id)
                        
                        return {'success': True, 'company_id': company_id}
                    else:
                        print(f"   ❌ Failed to insert company")
                        return {'success': False, 'error': 'Insert failed'}
                else:
                    print(f"   ⚠️ No profile data for {ticker}")
                    return {'success': False, 'error': 'No profile data'}
            else:
                print(f"   ❌ API error: {response.status_code}")
                return {'success': False, 'error': f'API {response.status_code}'}
                
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:50]}")
            return {'success': False, 'error': str(e)[:50]}
    
    def load_market_data(self, ticker, company_id):
        """Load 5 years of market data"""
        from datetime import timedelta
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=5*365)
        
        url = f"{self.base_url}/historical-price-full/{ticker}"
        params = {
            'from': start_date.strftime('%Y-%m-%d'),
            'to': end_date.strftime('%Y-%m-%d'),
            'apikey': self.fmp_api_key
        }
        
        try:
            response = requests.get(url, params=params, timeout=45)
            if response.ok:
                data = response.json()
                
                if data and 'historical' in data:
                    historical = data['historical']
                    
                    # Process in batches
                    batch_size = 100
                    total_inserted = 0
                    
                    for i in range(0, len(historical), batch_size):
                        batch = historical[i:i+batch_size]
                        records = []
                        
                        for record in batch:
                            market_record = {
                                'company_id': company_id,
                                'date': record.get('date'),
                                'open': record.get('open'),
                                'high': record.get('high'),
                                'low': record.get('low'),
                                'close': record.get('close'),
                                'adjusted_close': record.get('adjClose'),
                                'volume': record.get('volume'),
                                'change': record.get('change'),
                                'change_percent': record.get('changePercent'),
                                'vwap': record.get('vwap')
                            }
                            
                            if market_record['date'] and market_record['close']:
                                records.append(market_record)
                        
                        if records:
                            try:
                                result = self.supabase.table('market_data').upsert(
                                    records,
                                    on_conflict='company_id,date'
                                ).execute()
                                if result.data:
                                    total_inserted += len(result.data)
                            except:
                                pass
                    
                    if total_inserted > 0:
                        print(f"   📈 Market data: {total_inserted} records")
                        
                        # Also create daily records
                        self.create_daily_market_data(ticker, company_id)
                        
        except Exception as e:
            print(f"   ⚠️ Market data error: {str(e)[:30]}")
    
    def create_daily_market_data(self, ticker, company_id):
        """Create market_data_daily records"""
        # Get raw market data
        raw_data = self.supabase.table('market_data').select('*').eq('company_id', company_id).execute()
        
        if raw_data.data:
            daily_records = []
            for record in raw_data.data:
                daily_record = {
                    'ticker': ticker,
                    'date': record.get('date'),
                    'open': record.get('open'),
                    'high': record.get('high'),
                    'low': record.get('low'),
                    'close': record.get('close'),
                    'volume': record.get('volume'),
                    'change': record.get('change'),
                    'change_percent': record.get('change_percent'),
                    'vwap': record.get('vwap')
                }
                
                if daily_record['date'] and daily_record['close']:
                    daily_records.append(daily_record)
            
            # Insert in batches
            if daily_records:
                batch_size = 100
                for i in range(0, len(daily_records), batch_size):
                    batch = daily_records[i:i+batch_size]
                    try:
                        self.supabase.table('market_data_daily').upsert(
                            batch,
                            on_conflict='ticker,date'
                        ).execute()
                    except:
                        pass
    
    def load_financial_data(self, ticker, company_id):
        """Load financial statements"""
        statement_types = [
            ('income-statement', 'income'),
            ('balance-sheet-statement', 'balance'),
            ('cash-flow-statement', 'cashflow')
        ]
        
        total_statements = 0
        
        for endpoint, stmt_type in statement_types:
            url = f"{self.base_url}/{endpoint}/{ticker}"
            params = {
                'period': 'quarter',
                'limit': 20,
                'apikey': self.fmp_api_key
            }
            
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.ok:
                    data = response.json()
                    
                    if data and isinstance(data, list):
                        records = []
                        
                        for statement in data:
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
                                'total_equity': statement.get('totalStockholdersEquity')
                            }
                            
                            if record['date']:
                                records.append(record)
                        
                        if records:
                            try:
                                result = self.supabase.table('financial_statements').upsert(
                                    records,
                                    on_conflict='company_id,date,statement_type'
                                ).execute()
                                if result.data:
                                    total_statements += len(result.data)
                            except:
                                pass
                                
            except:
                pass
        
        if total_statements > 0:
            print(f"   💰 Financial data: {total_statements} statements")
    
    def run_loading(self):
        """Load all missing S&P 500 companies"""
        missing_companies = self.get_missing_sp500_companies()
        
        if not missing_companies:
            print("\n✅ All S&P 500 companies already loaded!")
            return {'status': 'complete'}
        
        print(f"\n🚀 STARTING FULL S&P 500 LOADING")
        print("=" * 80)
        print(f"📊 Loading {len(missing_companies)} missing companies with all data")
        print(f"⏱️ Estimated time: {len(missing_companies) * 0.3:.1f} minutes")
        
        start_time = time.time()
        results = {
            'success': [],
            'failed': []
        }
        
        for i, company in enumerate(missing_companies, 1):
            progress = (i / len(missing_companies)) * 100
            elapsed = time.time() - start_time
            rate = i / elapsed * 60 if elapsed > 0 else 0
            eta = (len(missing_companies) - i) / rate if rate > 0 else 0
            
            print(f"\n[{i:3}/{len(missing_companies)}] ({progress:5.1f}%) Rate: {rate:.1f}/min, ETA: {eta:.1f} min")
            
            result = self.load_company_with_all_data(company)
            
            if result['success']:
                results['success'].append(company['ticker'])
            else:
                results['failed'].append(company['ticker'])
            
            # Progress checkpoint
            if i % 10 == 0:
                print(f"\n📊 CHECKPOINT: {i}/{len(missing_companies)}")
                print(f"   ✅ Success: {len(results['success'])}")
                print(f"   ❌ Failed: {len(results['failed'])}")
            
            # Rate limiting
            time.sleep(2)  # Be conservative with API
        
        # Final summary
        total_time = time.time() - start_time
        print(f"\n" + "=" * 90)
        print(f"🎉 S&P 500 LOADING COMPLETE!")
        print(f"=" * 90)
        print(f"⏱️ Total time: {total_time/60:.1f} minutes")
        print(f"✅ Successfully loaded: {len(results['success'])}/{len(missing_companies)}")
        
        return results

def main():
    loader = SP500CompanyLoader()
    return loader.run_loading()

if __name__ == "__main__":
    results = main()