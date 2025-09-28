#!/usr/bin/env python3
"""
Fix and Continue TRUE 10/10 Loader
Fixes the financial and daily processing issues
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
import time
from datetime import datetime, timedelta
import uuid

class FixedTrueLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
    def fix_existing_companies_data(self):
        """Fix daily processing for companies that only got market data"""
        print("🔧 FIXING EXISTING COMPANIES - PROCESSING TO DAILY FORMAT")
        print("=" * 80)
        
        # Get companies added recently (above company ID 397)
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        print(f"Total companies: {companies.count}")
        
        if companies.count > 397:
            # Get companies that need daily processing
            recent_companies = self.supabase.table('companies').select('id, ticker').execute()
            daily_tickers = self.supabase.table('market_data_daily').select('ticker').execute()
            daily_set = set([r['ticker'] for r in daily_tickers.data])
            
            companies_needing_daily = []
            for company in recent_companies.data:
                if company['ticker'] not in daily_set:
                    companies_needing_daily.append(company)
            
            print(f"Companies needing daily processing: {len(companies_needing_daily)}")
            
            for i, company in enumerate(companies_needing_daily[:50], 1):  # Process first 50
                ticker = company['ticker']
                company_id = company['id']
                
                print(f"[{i}/50] Processing {ticker} to daily format...")
                
                # Get market data for this company  
                market_data = self.supabase.table('market_data').select('*').eq('company_id', company_id).execute()
                
                if market_data.data:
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
                            'change_percent': record.get('change_percent'),
                            'vwap': record.get('vwap'),
                            'label': record.get('label')
                        }
                        
                        if daily_record['date'] and daily_record['close']:
                            daily_records.append(daily_record)
                    
                    if daily_records:
                        # Insert in smaller batches to avoid issues
                        batch_size = 100
                        total_inserted = 0
                        
                        for j in range(0, len(daily_records), batch_size):
                            batch = daily_records[j:j+batch_size]
                            try:
                                result = self.supabase.table('market_data_daily').upsert(
                                    batch,
                                    on_conflict='ticker,date'
                                ).execute()
                                if result.data:
                                    total_inserted += len(result.data)
                            except Exception as e:
                                print(f"     Warning: {str(e)[:50]}")
                        
                        print(f"     ✅ {ticker}: {total_inserted:,} daily records created")
                else:
                    print(f"     ⚠️ {ticker}: No market data found")
    
    def fix_financial_loading(self):
        """Fix financial statements with proper schema"""
        print("\n💰 FIXING FINANCIAL STATEMENTS LOADING")
        print("=" * 80)
        
        # Get companies that don't have financial data
        all_companies = self.supabase.table('companies').select('id, ticker').execute()
        
        # Check which don't have financials
        companies_with_fin = set()
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_fin = set([r['company_id'] for r in fin_data.data])
        
        companies_needing_fin = []
        for company in all_companies.data:
            if company['id'] not in companies_with_fin:
                companies_needing_fin.append(company)
        
        print(f"Companies needing financials: {len(companies_needing_fin)}")
        
        # Process first 20 to test
        for i, company in enumerate(companies_needing_fin[:20], 1):
            ticker = company['ticker']
            company_id = company['id']
            
            print(f"[{i}/20] Loading financials for {ticker}...")
            
            # Load income statements only for now (simpler)
            url = f"{self.base_url}/income-statement/{ticker}"
            params = {
                'period': 'quarter',
                'limit': 40,  # Fewer records to start
                'apikey': self.fmp_api_key
            }
            
            try:
                response = requests.get(url, params=params, timeout=30)
                if response.ok:
                    data = response.json()
                    if data:
                        records = []
                        
                        for stmt in data:
                            # Simplified record to match schema better
                            record = {
                                'company_id': company_id,
                                'period_end': stmt.get('date'),
                                'period_type': 'Q',
                                'statement_type': 'income',
                                'revenue': stmt.get('revenue'),
                                'net_income': stmt.get('netIncome'),
                                'eps': stmt.get('eps'),
                                'ebitda': stmt.get('ebitda'),
                                'reported_currency': 'USD',
                                'revenue_usd': stmt.get('revenue'),
                                'net_income_usd': stmt.get('netIncome'),
                                'ebitda_usd': stmt.get('ebitda'),
                                'usd_conversion_rate': 1.0
                            }
                            
                            if record['period_end'] and record['revenue']:
                                records.append(record)
                        
                        if records:
                            try:
                                # Try with smaller batches
                                batch_size = 5
                                total_inserted = 0
                                
                                for j in range(0, len(records), batch_size):
                                    batch = records[j:j+batch_size]
                                    result = self.supabase.table('financial_statements').upsert(
                                        batch,
                                        on_conflict='company_id,period_end,statement_type'
                                    ).execute()
                                    if result.data:
                                        total_inserted += len(result.data)
                                
                                print(f"     ✅ {ticker}: {total_inserted} financial statements")
                            except Exception as e:
                                print(f"     ❌ {ticker}: {str(e)[:50]}")
                        else:
                            print(f"     ⚠️ {ticker}: No valid financial data")
            except Exception as e:
                print(f"     ❌ {ticker} API error: {str(e)[:50]}")
            
            time.sleep(1)  # Rate limiting
    
    def run_analytics_etl_test(self):
        """Test analytics ETL on current dataset"""
        print("\n🎯 TESTING ANALYTICS ETL")
        print("=" * 80)
        
        import subprocess
        try:
            print("Running analytics ETL...")
            result = subprocess.run(
                ['python3', '03_etl_data_transformation_point_in_time.py'],
                cwd='/Users/gabrielblehaut/Desktop/TDB',
                capture_output=True,
                text=True,
                timeout=600
            )
            
            if result.returncode == 0:
                print("✅ Analytics ETL completed successfully!")
                print("Sample output:")
                lines = result.stdout.split('\n')
                for line in lines[-10:]:
                    if line.strip():
                        print(f"  {line}")
            else:
                print("❌ Analytics ETL failed:")
                print(result.stderr[:500])
                
        except Exception as e:
            print(f"❌ ETL error: {str(e)}")
    
    def get_final_status(self):
        """Get final comprehensive status"""
        print("\n📊 FINAL COMPLETENESS STATUS")
        print("=" * 80)
        
        # Company counts
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        
        # Market data coverage
        market_companies = set()
        offset = 0
        while True:
            batch = self.supabase.table('market_data').select('company_id').range(offset, offset + 999).execute()
            if not batch.data:
                break
            market_companies.update([r['company_id'] for r in batch.data])
            if len(batch.data) < 1000:
                break
            offset += 1000
        
        # Daily data coverage
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        daily_tickers = set([r['ticker'] for r in daily_data.data])
        
        # Financial coverage
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        fin_companies = set([r['company_id'] for r in fin_data.data])
        
        # Analytics coverage
        analytics_data = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        analytics_tickers = set([r['ticker'] for r in analytics_data.data])
        
        print(f"📊 Companies: {companies.count}")
        print(f"📈 With market data: {len(market_companies)} ({100*len(market_companies)/companies.count:.1f}%)")
        print(f"📅 With daily data: {len(daily_tickers)} ({100*len(daily_tickers)/companies.count:.1f}%)")
        print(f"💰 With financials: {len(fin_companies)} ({100*len(fin_companies)/companies.count:.1f}%)")
        print(f"🎯 With analytics: {len(analytics_tickers)} ({100*len(analytics_tickers)/companies.count:.1f}%)")
        
        # Calculate completeness scores
        score_10 = len(analytics_tickers)
        score_9 = len(daily_tickers) - len(analytics_tickers)
        score_7 = len(market_companies) - len(daily_tickers)
        score_5 = len(fin_companies) - len(market_companies)
        
        avg_score = (score_10 * 10 + score_9 * 9 + score_7 * 7 + score_5 * 5) / companies.count if companies.count > 0 else 0
        
        print(f"\n🎯 AVERAGE COMPLETENESS SCORE: {avg_score:.2f}/10")
        print(f"   Score 10 (Complete): {score_10} companies")
        print(f"   Score 9 (Daily data): {score_9} companies")  
        print(f"   Score 7 (Raw market): {score_7} companies")
        print(f"   Score 5 (Financials): {score_5} companies")
        
        if avg_score >= 9.0:
            print("\n🎉 EXCELLENT! Near-maximum completeness achieved!")
        elif avg_score >= 7.0:
            print("\n✅ GOOD progress toward maximum completeness")
        else:
            print("\n⚠️ More processing needed for higher completeness")

def main():
    fixer = FixedTrueLoader()
    
    # Fix existing data issues
    fixer.fix_existing_companies_data()
    fixer.fix_financial_loading()
    
    # Test analytics ETL
    fixer.run_analytics_etl_test()
    
    # Get final status
    fixer.get_final_status()

if __name__ == "__main__":
    main()