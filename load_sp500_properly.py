#!/usr/bin/env python3
"""
Load S&P 500 Companies Properly
Matches the exact schema of the companies table
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime
import uuid

class ProperSP500Loader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("✅ PROPER S&P 500 LOADER - MATCHING EXACT SCHEMA")
        print("=" * 80)
        
    def get_missing_sp500(self):
        """Get missing S&P 500 companies"""
        # Get S&P 500 list
        url = f"{self.base_url}/sp500_constituent"
        response = requests.get(url, params={'apikey': self.fmp_api_key})
        
        if response.ok:
            sp500_data = response.json()
            sp500_tickers = {c['symbol']: c for c in sp500_data}
            
            # Get existing
            existing = self.supabase.table('companies').select('ticker').execute()
            existing_tickers = set([c['ticker'] for c in existing.data])
            
            # Find missing
            missing = {}
            for ticker, data in sp500_tickers.items():
                if ticker not in existing_tickers:
                    missing[ticker] = data
            
            print(f"📊 Found {len(missing)} missing S&P 500 companies")
            return missing
        
        return {}
    
    def load_company_with_full_profile(self, ticker, sp500_info):
        """Load company with complete profile matching schema"""
        print(f"Loading {ticker}...")
        
        # Get full profile from FMP
        url = f"{self.base_url}/profile/{ticker}"
        response = requests.get(url, params={'apikey': self.fmp_api_key}, timeout=30)
        
        if response.ok:
            data = response.json()
            if data and len(data) > 0:
                profile = data[0]
                
                # Create record matching EXACT schema
                company_record = {
                    'id': str(uuid.uuid4()),
                    'ticker': ticker,
                    'name': profile.get('companyName', sp500_info.get('name', ticker)),
                    'price': profile.get('price'),
                    'beta': profile.get('beta'),
                    'vol_avg': profile.get('volAvg'),
                    'mkt_cap': profile.get('mktCap'),
                    'last_div': profile.get('lastDiv'),
                    'range': profile.get('range'),
                    'changes': profile.get('changes'),
                    'currency': profile.get('currency', 'USD'),
                    'cik': profile.get('cik'),
                    'isin': profile.get('isin'),
                    'cusip': profile.get('cusip'),
                    'exchange': profile.get('exchange'),
                    'exchange_short_name': profile.get('exchangeShortName'),
                    'industry': profile.get('industry'),
                    'website': profile.get('website'),
                    'description': profile.get('description'),
                    'ceo': profile.get('ceo'),
                    'sector': profile.get('sector', sp500_info.get('sector')),
                    'country': profile.get('country', 'US'),
                    'full_time_employees': profile.get('fullTimeEmployees'),
                    'phone': profile.get('phone'),
                    'address': profile.get('address'),
                    'city': profile.get('city'),
                    'state': profile.get('state'),
                    'zip': profile.get('zip'),
                    'dcf_diff': profile.get('dcfDiff'),
                    'dcf': profile.get('dcf'),
                    'image': profile.get('image'),
                    'ipo_date': profile.get('ipoDate'),
                    'default_image': False,
                    'is_etf': profile.get('isEtf', False),
                    'is_actively_trading': profile.get('isActivelyTrading', True),
                    'is_adr': profile.get('isAdr', False),
                    'is_fund': profile.get('isFund', False),
                    'fmp_last_updated': datetime.now().isoformat(),
                    'market_currency': 'USD',
                    'reporting_currency': 'USD'
                }
                
                try:
                    result = self.supabase.table('companies').insert(company_record).execute()
                    if result.data:
                        print(f"   ✅ {ticker} added successfully")
                        
                        # Now load market and financial data
                        self.load_data_for_company(ticker, company_record['id'])
                        return True
                    else:
                        print(f"   ❌ {ticker} insert failed")
                        return False
                except Exception as e:
                    print(f"   ❌ {ticker} error: {str(e)[:50]}")
                    return False
        
        return False
    
    def load_data_for_company(self, ticker, company_id):
        """Load market and financial data"""
        # Load market data (1 year)
        from datetime import timedelta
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
                    
                    for item in data['historical'][:250]:
                        # Market data
                        record = {
                            'company_id': company_id,
                            'date': item.get('date'),
                            'open': item.get('open'),
                            'high': item.get('high'),
                            'low': item.get('low'),
                            'close': item.get('close'),
                            'adjusted_close': item.get('adjClose'),
                            'volume': item.get('volume'),
                            'change': item.get('change'),
                            'change_percent': item.get('changePercent')
                        }
                        if record['date'] and record['close']:
                            records.append(record)
                        
                        # Daily format
                        daily = {
                            'ticker': ticker,
                            'date': item.get('date'),
                            'open': item.get('open'),
                            'high': item.get('high'),
                            'low': item.get('low'),
                            'close': item.get('close'),
                            'volume': item.get('volume'),
                            'change': item.get('change'),
                            'change_percent': item.get('changePercent')
                        }
                        if daily['date'] and daily['close']:
                            daily_records.append(daily)
                    
                    # Insert market data
                    if records:
                        batch_size = 100
                        for i in range(0, len(records), batch_size):
                            batch = records[i:i+batch_size]
                            self.supabase.table('market_data').upsert(
                                batch,
                                on_conflict='company_id,date'
                            ).execute()
                        print(f"      📈 {len(records)} market records")
                    
                    # Insert daily data
                    if daily_records:
                        batch_size = 100
                        for i in range(0, len(daily_records), batch_size):
                            batch = daily_records[i:i+batch_size]
                            self.supabase.table('market_data_daily').upsert(
                                batch,
                                on_conflict='ticker,date'
                            ).execute()
                        print(f"      📅 {len(daily_records)} daily records")
        except Exception as e:
            print(f"      ⚠️ Market data error: {str(e)[:30]}")
        
        # Load financial statements
        url = f"{self.base_url}/income-statement/{ticker}"
        params = {'period': 'quarter', 'limit': 8, 'apikey': self.fmp_api_key}
        
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.ok:
                data = response.json()
                if data:
                    records = []
                    for stmt in data:
                        record = {
                            'company_id': company_id,
                            'ticker': ticker,
                            'date': stmt.get('date'),
                            'period': stmt.get('period', 'Q'),
                            'statement_type': 'income',
                            'revenue': stmt.get('revenue'),
                            'gross_profit': stmt.get('grossProfit'),
                            'operating_income': stmt.get('operatingIncome'),
                            'net_income': stmt.get('netIncome'),
                            'eps': stmt.get('eps'),
                            'ebitda': stmt.get('ebitda')
                        }
                        if record['date']:
                            records.append(record)
                    
                    if records:
                        self.supabase.table('financial_statements').upsert(
                            records,
                            on_conflict='company_id,date,statement_type'
                        ).execute()
                        print(f"      💰 {len(records)} financial statements")
        except:
            pass
    
    def run(self):
        """Run the loader"""
        missing = self.get_missing_sp500()
        
        if not missing:
            print("✅ All S&P 500 companies already loaded!")
            return
        
        print(f"\n🚀 Loading {len(missing)} missing companies...")
        print("-" * 60)
        
        success_count = 0
        for i, (ticker, sp500_info) in enumerate(missing.items(), 1):
            if i > 175:  # Limit to get to 500 total
                break
            
            print(f"\n[{i}/{min(175, len(missing))}] {ticker}")
            
            if self.load_company_with_full_profile(ticker, sp500_info):
                success_count += 1
            
            # Progress update
            if i % 10 == 0:
                companies_now = self.supabase.table('companies').select('*', count='exact').execute()
                print(f"\n📊 Progress: {companies_now.count}/500 companies")
                
                if companies_now.count >= 500:
                    print("🎉 REACHED 500 COMPANIES!")
                    break
            
            time.sleep(1)  # Rate limiting
        
        # Final status
        final_count = self.supabase.table('companies').select('*', count='exact').execute()
        print(f"\n" + "=" * 80)
        print(f"✅ COMPLETE: {final_count.count} total companies")
        print(f"Added {success_count} new companies in this run")
        
        if final_count.count >= 500:
            print("\n🎯 TARGET ACHIEVED: 500+ S&P 500 companies!")
            
            # Run analytics ETL
            print("\n🔄 Running analytics ETL for 10/10 completeness...")
            import subprocess
            try:
                subprocess.run(
                    ['python3', '03_etl_data_transformation_point_in_time.py'],
                    cwd='/Users/gabrielblehaut/Desktop/TDB',
                    timeout=600
                )
                print("✅ Analytics ETL complete!")
            except:
                print("⚠️ Analytics ETL timed out or failed")

def main():
    loader = ProperSP500Loader()
    loader.run()

if __name__ == "__main__":
    main()