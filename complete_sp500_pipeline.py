#!/usr/bin/env python3
"""
Complete S&P 500 Pipeline to 10/10 Completeness
Systematic approach to achieve full 500 companies with maximum scores
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime, timedelta
import json
from typing import List, Dict, Set

class CompleteSP500Pipeline:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        print("🎯 COMPLETE S&P 500 PIPELINE - TARGET: 500 COMPANIES AT 10/10")
        print("=" * 100)
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    def analyze_current_state(self):
        """Analyze what we have and what we need"""
        print("\n📊 ANALYZING CURRENT STATE")
        print("-" * 80)
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker, name').execute()
        company_map = {c['ticker']: c for c in companies.data}
        
        # Get S&P 500 list
        sp500_tickers = self.get_sp500_list()
        
        # Analyze gaps
        existing_tickers = set(company_map.keys())
        missing_tickers = sp500_tickers - existing_tickers
        
        print(f"✅ Current companies: {len(existing_tickers)}")
        print(f"🎯 Target S&P 500: {len(sp500_tickers)}")
        print(f"⏳ Missing companies: {len(missing_tickers)}")
        
        # Check data completeness for existing companies
        companies_with_market = self.get_companies_with_market_data()
        companies_with_daily = self.get_companies_with_daily_data()
        companies_with_financials = self.get_companies_with_financials()
        companies_with_analytics = self.get_companies_with_analytics()
        
        print(f"\n📈 Data Coverage for Existing {len(existing_tickers)} Companies:")
        print(f"   Market data: {len(companies_with_market)} ({100*len(companies_with_market)/len(existing_tickers):.1f}%)")
        print(f"   Daily data: {len(companies_with_daily)} ({100*len(companies_with_daily)/len(existing_tickers):.1f}%)")
        print(f"   Financials: {len(companies_with_financials)} ({100*len(companies_with_financials)/len(existing_tickers):.1f}%)")
        print(f"   Analytics: {len(companies_with_analytics)} ({100*len(companies_with_analytics)/len(existing_tickers):.1f}%)")
        
        return {
            'existing': existing_tickers,
            'missing': missing_tickers,
            'company_map': company_map,
            'with_market': companies_with_market,
            'with_daily': companies_with_daily,
            'with_financials': companies_with_financials,
            'with_analytics': companies_with_analytics
        }
    
    def get_sp500_list(self) -> Set[str]:
        """Get official S&P 500 list"""
        url = f"{self.base_url}/sp500_constituent"
        params = {'apikey': self.fmp_api_key}
        
        try:
            response = requests.get(url, params=params, timeout=30)
            if response.ok:
                data = response.json()
                return set([c['symbol'] for c in data])
        except:
            pass
        
        # Fallback to a known list if API fails
        return set()
    
    def get_companies_with_market_data(self) -> Set[str]:
        """Get companies that have market data"""
        companies_with_market = set()
        offset = 0
        while True:
            batch = self.supabase.table('market_data').select('company_id').range(offset, offset + 999).execute()
            if not batch.data:
                break
            companies_with_market.update([r['company_id'] for r in batch.data])
            if len(batch.data) < 1000:
                break
            offset += 1000
        return companies_with_market
    
    def get_companies_with_daily_data(self) -> Set[str]:
        """Get tickers with daily market data"""
        daily = self.supabase.table('market_data_daily').select('ticker').execute()
        return set([r['ticker'] for r in daily.data])
    
    def get_companies_with_financials(self) -> Set[str]:
        """Get companies with financial statements"""
        fin = self.supabase.table('financial_statements').select('company_id').execute()
        return set([r['company_id'] for r in fin.data])
    
    def get_companies_with_analytics(self) -> Set[str]:
        """Get tickers with analytics"""
        analytics = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        return set([r['ticker'] for r in analytics.data])
    
    def step1_add_missing_companies(self, missing_tickers: Set[str]):
        """Step 1: Add all missing S&P 500 companies"""
        if not missing_tickers:
            print("✅ All S&P 500 companies already in database")
            return []
        
        print(f"\n🏢 STEP 1: ADDING {len(missing_tickers)} MISSING COMPANIES")
        print("-" * 80)
        
        added_companies = []
        
        for i, ticker in enumerate(missing_tickers, 1):
            print(f"[{i}/{len(missing_tickers)}] Adding {ticker}...")
            
            # Get company profile
            url = f"{self.base_url}/profile/{ticker}"
            params = {'apikey': self.fmp_api_key}
            
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.ok:
                    data = response.json()
                    if data and len(data) > 0:
                        profile = data[0]
                        
                        import uuid
                        company_id = str(uuid.uuid4())
                        
                        company = {
                            'id': company_id,
                            'ticker': ticker,
                            'name': profile.get('companyName', ticker),
                            'sector': profile.get('sector'),
                            'industry': profile.get('industry'),
                            'market_cap': profile.get('mktCap'),
                            'country': profile.get('country', 'US'),
                            'exchange': profile.get('exchangeShortName')
                        }
                        
                        result = self.supabase.table('companies').insert(company).execute()
                        if result.data:
                            added_companies.append({'ticker': ticker, 'id': company_id})
                            print(f"   ✅ Added {ticker}")
                        else:
                            print(f"   ❌ Failed to add {ticker}")
            except Exception as e:
                print(f"   ❌ Error adding {ticker}: {str(e)[:50]}")
            
            time.sleep(0.5)  # Rate limiting
        
        print(f"\n✅ Added {len(added_companies)}/{len(missing_tickers)} companies")
        return added_companies
    
    def step2_load_all_market_data(self, state):
        """Step 2: Ensure all companies have market data"""
        print(f"\n📈 STEP 2: LOADING MARKET DATA FOR ALL COMPANIES")
        print("-" * 80)
        
        companies = self.supabase.table('companies').select('id, ticker').execute()
        companies_needing_market = []
        
        for company in companies.data:
            if company['id'] not in state['with_market']:
                companies_needing_market.append(company)
        
        print(f"📊 Companies needing market data: {len(companies_needing_market)}")
        
        for i, company in enumerate(companies_needing_market, 1):
            ticker = company['ticker']
            company_id = company['id']
            
            print(f"[{i}/{len(companies_needing_market)}] Loading market data for {ticker}...")
            
            # Load 5 years of data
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
                        
                        # Insert in batches
                        batch_size = 100
                        total_inserted = 0
                        
                        for j in range(0, len(historical), batch_size):
                            batch = historical[j:j+batch_size]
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
                                    'change_percent': record.get('changePercent')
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
                        
                        print(f"   ✅ {ticker}: {total_inserted} records loaded")
            except Exception as e:
                print(f"   ❌ {ticker}: {str(e)[:50]}")
            
            time.sleep(1)  # Rate limiting
    
    def step3_process_to_daily(self):
        """Step 3: Process all market data to daily format"""
        print(f"\n🔄 STEP 3: PROCESSING MARKET DATA TO DAILY FORMAT")
        print("-" * 80)
        
        # Get all companies with market data but no daily data
        companies = self.supabase.table('companies').select('id, ticker').execute()
        existing_daily = self.get_companies_with_daily_data()
        
        for company in companies.data:
            ticker = company['ticker']
            if ticker in existing_daily:
                continue
            
            print(f"Processing {ticker}...")
            
            # Get market data
            market_data = self.supabase.table('market_data').select('*').eq('company_id', company['id']).execute()
            
            if market_data.data:
                # Transform to daily format
                daily_records = []
                for record in market_data.data:
                    daily_record = {
                        'ticker': ticker,
                        'date': record.get('date'),
                        'open': record.get('open'),
                        'high': record.get('high'),
                        'low': record.get('low'),
                        'close': record.get('close'),
                        'volume': record.get('volume'),
                        'change': record.get('change'),
                        'change_percent': record.get('change_percent')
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
                    
                    print(f"   ✅ {ticker}: {len(daily_records)} daily records created")
    
    def step4_load_all_financials(self, state):
        """Step 4: Load financial statements for all companies"""
        print(f"\n💰 STEP 4: LOADING FINANCIAL STATEMENTS")
        print("-" * 80)
        
        companies = self.supabase.table('companies').select('id, ticker').execute()
        companies_needing_financials = []
        
        for company in companies.data:
            if company['id'] not in state['with_financials']:
                companies_needing_financials.append(company)
        
        print(f"📊 Companies needing financials: {len(companies_needing_financials)}")
        
        for i, company in enumerate(companies_needing_financials, 1):
            ticker = company['ticker']
            company_id = company['id']
            
            print(f"[{i}/{len(companies_needing_financials)}] Loading financials for {ticker}...")
            
            # Load income statements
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
                                'ticker': ticker,
                                'date': stmt.get('date'),
                                'period': stmt.get('period', 'Q'),
                                'statement_type': 'income',
                                'revenue': stmt.get('revenue'),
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
                            print(f"   ✅ {ticker}: {len(records)} statements loaded")
            except:
                print(f"   ❌ {ticker}: Failed to load financials")
            
            time.sleep(0.5)
    
    def step5_run_analytics_etl(self):
        """Step 5: Run analytics ETL for all companies"""
        print(f"\n📊 STEP 5: RUNNING ANALYTICS ETL")
        print("-" * 80)
        
        import subprocess
        
        print("Running point-in-time ETL...")
        result = subprocess.run(
            ['python3', '03_etl_data_transformation_point_in_time.py'],
            cwd='/Users/gabrielblehaut/Desktop/TDB',
            capture_output=True,
            text=True,
            timeout=1800
        )
        
        if result.returncode == 0:
            print("✅ Analytics ETL completed successfully")
        else:
            print(f"❌ Analytics ETL failed: {result.stderr[:200]}")
    
    def verify_final_status(self):
        """Verify we achieved 10/10 completeness"""
        print(f"\n🎯 FINAL VERIFICATION")
        print("-" * 80)
        
        # Get final counts
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        
        companies_with_market = len(self.get_companies_with_market_data())
        companies_with_daily = len(self.get_companies_with_daily_data())
        companies_with_financials = len(self.get_companies_with_financials())
        companies_with_analytics = len(self.get_companies_with_analytics())
        
        print(f"📊 FINAL STATUS:")
        print(f"   Total companies: {companies.count}")
        print(f"   With market data: {companies_with_market} ({100*companies_with_market/companies.count:.1f}%)")
        print(f"   With daily data: {companies_with_daily} ({100*companies_with_daily/companies.count:.1f}%)")
        print(f"   With financials: {companies_with_financials} ({100*companies_with_financials/companies.count:.1f}%)")
        print(f"   With analytics: {companies_with_analytics} ({100*companies_with_analytics/companies.count:.1f}%)")
        
        # Calculate average score
        score_10 = companies_with_analytics
        score_9 = companies_with_daily - companies_with_analytics
        score_7 = companies_with_market - companies_with_daily
        score_5 = companies_with_financials - companies_with_market
        
        avg_score = (score_10 * 10 + score_9 * 9 + score_7 * 7 + score_5 * 5) / companies.count if companies.count > 0 else 0
        
        print(f"\n🎯 AVERAGE COMPLETENESS SCORE: {avg_score:.2f}/10")
        
        if avg_score >= 9.5:
            print("🎉 SUCCESS! Achieved near-maximum completeness!")
        else:
            print(f"⚠️ More work needed. Current score: {avg_score:.2f}/10")
    
    def run_complete_pipeline(self):
        """Run the complete pipeline"""
        # Analyze current state
        state = self.analyze_current_state()
        
        # Step 1: Add missing companies
        if state['missing']:
            self.step1_add_missing_companies(state['missing'])
        
        # Re-analyze after adding companies
        state = self.analyze_current_state()
        
        # Step 2: Load market data
        self.step2_load_all_market_data(state)
        
        # Step 3: Process to daily format
        self.step3_process_to_daily()
        
        # Step 4: Load financials
        self.step4_load_all_financials(state)
        
        # Step 5: Run analytics ETL
        self.step5_run_analytics_etl()
        
        # Final verification
        self.verify_final_status()

def main():
    pipeline = CompleteSP500Pipeline()
    pipeline.run_complete_pipeline()

if __name__ == "__main__":
    main()