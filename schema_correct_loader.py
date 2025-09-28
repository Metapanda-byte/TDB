#!/usr/bin/env python3
"""
Schema-Corrected TRUE 10/10 Loader
Uses the ACTUAL table schemas, not assumptions
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime
import uuid

class SchemaCorrectLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("✅ SCHEMA-CORRECTED TRUE 10/10 LOADER")
        print("=" * 80)
        print("🎯 Uses ACTUAL table schemas, not assumptions")
        
    def continue_loading_remaining_companies(self):
        """Continue loading the remaining S&P 500 companies"""
        
        # Get current status
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        current_count = companies.count
        
        print(f"📊 Current companies: {current_count}")
        print(f"📊 Target: 500 companies")
        
        if current_count >= 500:
            print("✅ Already at 500+ companies!")
            return
        
        # Get S&P 500 list and missing companies
        missing = self.get_missing_sp500_companies()
        need_to_add = min(len(missing), 500 - current_count)
        
        if need_to_add <= 0:
            print("✅ No more companies needed!")
            return
            
        print(f"🚀 Loading {need_to_add} more companies with PROPER schema handling")
        
        success_count = 0
        
        for i, (ticker, sp500_info) in enumerate(list(missing.items())[:need_to_add], 1):
            print(f"\n[{i:3}/{need_to_add}] === {ticker} ===")
            
            if self.load_company_with_correct_schema(ticker, sp500_info):
                success_count += 1
            
            # Progress check
            if i % 10 == 0:
                current = self.supabase.table('companies').select('*', count='exact').execute()
                print(f"\n📊 PROGRESS: {current.count}/500 companies")
                
                if current.count >= 500:
                    print("🎉 REACHED 500 COMPANIES!")
                    break
            
            time.sleep(2)  # Rate limiting
        
        print(f"\n✅ Added {success_count} companies successfully")
    
    def get_missing_sp500_companies(self):
        """Get missing S&P 500 companies"""
        url = f"{self.base_url}/sp500_constituent"
        response = requests.get(url, params={'apikey': self.fmp_api_key})
        
        if response.ok:
            sp500_data = response.json()
            sp500_companies = {c['symbol']: c for c in sp500_data}
            
            # Get existing
            existing = self.supabase.table('companies').select('ticker').execute()
            existing_tickers = set([c['ticker'] for c in existing.data])
            
            # Find missing
            missing = {}
            for ticker, data in sp500_companies.items():
                if ticker not in existing_tickers:
                    missing[ticker] = data
            
            return missing
        
        return {}
    
    def load_company_with_correct_schema(self, ticker, sp500_info):
        """Load company using CORRECT schemas"""
        
        # 1. Company profile
        company_id = self.add_company_profile(ticker, sp500_info)
        if not company_id:
            return False
        
        # 2. Market data (use correct market_data schema)
        market_success = self.load_market_data_correct(ticker, company_id)
        
        # 3. Market data daily (use correct market_data_daily schema)
        daily_success = self.load_daily_data_correct(ticker)
        
        # 4. Financial data (simplified, working version)
        financial_success = self.load_financials_simple(ticker, company_id)
        
        print(f"      📊 Results: Market={market_success}, Daily={daily_success}, Fin={financial_success}")
        return True
    
    def add_company_profile(self, ticker, sp500_info):
        """Add company profile"""
        url = f"{self.base_url}/profile/{ticker}"
        try:
            response = requests.get(url, params={'apikey': self.fmp_api_key}, timeout=30)
            if response.ok:
                data = response.json()
                if data and len(data) > 0:
                    profile = data[0]
                    
                    company_id = str(uuid.uuid4())
                    company_record = {
                        'id': company_id,
                        'ticker': ticker,
                        'name': profile.get('companyName', ticker),
                        'sector': profile.get('sector'),
                        'industry': profile.get('industry'),
                        'market_currency': 'USD',
                        'reporting_currency': 'USD',
                        'country': 'US'
                    }
                    
                    result = self.supabase.table('companies').insert(company_record).execute()
                    if result.data:
                        print(f"      ✅ Company profile added")
                        return company_id
        except Exception as e:
            print(f"      ❌ Profile error: {str(e)[:30]}")
        
        return None
    
    def load_market_data_correct(self, ticker, company_id):
        """Load market data using CORRECT schema"""
        print(f"      📈 Loading market data (since 2000)...")
        
        # Load from 2000
        start_date = datetime(2000, 1, 1)
        end_date = datetime.now()
        
        url = f"{self.base_url}/historical-price-full/{ticker}"
        params = {
            'from': start_date.strftime('%Y-%m-%d'),
            'to': end_date.strftime('%Y-%m-%d'),
            'apikey': self.fmp_api_key
        }
        
        try:
            response = requests.get(url, params=params, timeout=60)
            if response.ok:
                data = response.json()
                if data and 'historical' in data:
                    historical = data['historical']
                    print(f"         Retrieved {len(historical):,} records")
                    
                    # Use ACTUAL market_data schema
                    records = []
                    for item in historical:
                        record = {
                            'company_id': company_id,
                            'date': item.get('date'),
                            'open': item.get('open'),
                            'high': item.get('high'),
                            'low': item.get('low'),
                            'close': item.get('close'),
                            'adjusted_close': item.get('adjClose'),
                            'volume': item.get('volume'),
                            'unadjusted_volume': item.get('unadjustedVolume'),
                            'change': item.get('change'),
                            'change_percent': item.get('changePercent'),
                            'vwap': item.get('vwap'),
                            'label': item.get('label'),
                            'change_over_time': item.get('changeOverTime')
                        }
                        
                        if record['date'] and record['close']:
                            records.append(record)
                    
                    # Insert in batches
                    if records:
                        batch_size = 500
                        total_inserted = 0
                        
                        for i in range(0, len(records), batch_size):
                            batch = records[i:i+batch_size]
                            try:
                                result = self.supabase.table('market_data').upsert(
                                    batch,
                                    on_conflict='company_id,date'
                                ).execute()
                                if result.data:
                                    total_inserted += len(result.data)
                            except Exception as e:
                                print(f"         Warning: {str(e)[:30]}")
                        
                        print(f"         ✅ {total_inserted:,} market records")
                        return total_inserted > 0
        
        except Exception as e:
            print(f"         ❌ Market error: {str(e)[:50]}")
        
        return False
    
    def load_daily_data_correct(self, ticker):
        """Load daily data using CORRECT market_data_daily schema"""
        print(f"      📅 Loading daily data...")
        
        # Get current market cap and shares from profile
        url = f"{self.base_url}/profile/{ticker}"
        try:
            response = requests.get(url, params={'apikey': self.fmp_api_key}, timeout=30)
            if response.ok:
                data = response.json()
                if data and len(data) > 0:
                    profile = data[0]
                    mkt_cap = profile.get('mktCap', 0)
                    shares = profile.get('sharesOutstanding', 0)
                    
                    # Get recent market data
                    url2 = f"{self.base_url}/historical-price-full/{ticker}"
                    params = {'limit': 252, 'apikey': self.fmp_api_key}  # 1 year
                    
                    response2 = requests.get(url2, params=params, timeout=30)
                    if response2.ok:
                        data2 = response2.json()
                        if data2 and 'historical' in data2:
                            historical = data2['historical']
                            
                            # Use ACTUAL market_data_daily schema
                            daily_records = []
                            for item in historical:
                                record = {
                                    'ticker': ticker,
                                    'date': item.get('date'),
                                    'open_usd': item.get('open'),
                                    'high_usd': item.get('high'),
                                    'low_usd': item.get('low'),
                                    'close_usd': item.get('close'),
                                    'volume': item.get('volume'),
                                    'market_cap_usd': mkt_cap,
                                    'shares_outstanding': shares
                                }
                                
                                if record['date'] and record['close_usd']:
                                    daily_records.append(record)
                            
                            if daily_records:
                                try:
                                    result = self.supabase.table('market_data_daily').upsert(
                                        daily_records,
                                        on_conflict='ticker,date'
                                    ).execute()
                                    if result.data:
                                        print(f"         ✅ {len(result.data)} daily records")
                                        return True
                                except Exception as e:
                                    print(f"         Warning: {str(e)[:30]}")
        
        except Exception as e:
            print(f"         ❌ Daily error: {str(e)[:30]}")
        
        return False
    
    def load_financials_simple(self, ticker, company_id):
        """Load financials with minimal, working schema"""
        print(f"      💰 Loading financials...")
        
        url = f"{self.base_url}/income-statement/{ticker}"
        params = {'period': 'quarter', 'limit': 20, 'apikey': self.fmp_api_key}
        
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.ok:
                data = response.json()
                if data:
                    records = []
                    
                    for stmt in data:
                        record = {
                            'company_id': company_id,
                            'period_end': stmt.get('date'),
                            'period_type': 'Q',
                            'statement_type': 'income',
                            'revenue': stmt.get('revenue'),
                            'net_income': stmt.get('netIncome'),
                            'ebitda': stmt.get('ebitda'),
                            'reported_currency': 'USD',
                            'revenue_usd': stmt.get('revenue'),
                            'net_income_usd': stmt.get('netIncome'),
                            'ebitda_usd': stmt.get('ebitda'),
                            'usd_conversion_rate': 1.0
                        }
                        
                        if record['period_end']:
                            records.append(record)
                    
                    if records:
                        try:
                            result = self.supabase.table('financial_statements').upsert(
                                records[:10],  # Limit to 10 most recent
                                on_conflict='company_id,period_end,statement_type'
                            ).execute()
                            if result.data:
                                print(f"         ✅ {len(result.data)} financial records")
                                return True
                        except Exception as e:
                            print(f"         Warning: {str(e)[:30]}")
        
        except Exception as e:
            print(f"         ❌ Financial error: {str(e)[:30]}")
        
        return False

def main():
    loader = SchemaCorrectLoader()
    loader.continue_loading_remaining_companies()

if __name__ == "__main__":
    main()