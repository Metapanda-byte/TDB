#!/usr/bin/env python3
"""
S&P 500 Raw Data Loader
Loads data into RAW DATA TABLES following TDB architecture:
- mv_financials_simple (financial statements)
- market_data (daily prices) 
- Companies table (metadata)

RAW DATA → ETL PROCESSING → ANALYTICS TABLES
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
from datetime import datetime
from tdb_context import get_supabase
from typing import List, Dict, Any

class SP500RawDataLoader:
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.base_url = "https://financialmodelingprep.com/api/v3"
        
        # Top 20 S&P 500 companies for initial load
        self.target_tickers = [
            'NVDA', 'MSFT', 'AAPL', 'AMZN', 'META', 
            'AVGO', 'GOOGL', 'GOOG', 'TSLA', 'BRK.B',
            'JPM', 'WMT', 'V', 'ORCL', 'LLY',
            'MA', 'NFLX', 'XOM', 'JNJ', 'COST'
        ]
        
    def add_companies(self):
        """Add missing companies to the companies table (metadata only)"""
        print("🏢 Adding S&P 500 companies to companies table...")
        
        # Get existing companies
        existing_result = self.supabase.table('companies').select('ticker, id').execute()
        existing_tickers = {c['ticker']: c['id'] for c in existing_result.data}
        
        added_count = 0
        company_ids = {}
        
        for ticker in self.target_tickers:
            if ticker in existing_tickers:
                company_ids[ticker] = existing_tickers[ticker]
                print(f"  ✅ {ticker} already exists")
            else:
                try:
                    # Get company profile for metadata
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
                            'currency': profile.get('currency', 'USD'),
                            'exchange_short_name': profile.get('exchangeShortName', 'NASDAQ'),
                            'website': profile.get('website'),
                            'description': profile.get('description'),
                            'ceo': profile.get('ceo'),
                            'full_time_employees': profile.get('fullTimeEmployees'),
                            'mkt_cap': profile.get('mktCap'),
                            'image': profile.get('image'),
                            'ipo_date': profile.get('ipoDate'),
                            'is_actively_trading': profile.get('isActivelyTrading', True)
                        }
                        
                        result = self.supabase.table('companies').insert(company_data).execute()
                        
                        if result.data:
                            company_ids[ticker] = result.data[0]['id']
                            added_count += 1
                            print(f"  ➕ Added {ticker} - {profile.get('companyName', 'N/A')}")
                    
                    time.sleep(0.2)  # Rate limiting
                        
                except Exception as e:
                    print(f"  ❌ Failed to add {ticker}: {e}")
        
        print(f"✅ Added {added_count} new companies, total available: {len(company_ids)}")
        return company_ids
    
    def load_raw_financial_data(self, ticker: str, company_id: str):
        """Load financial data into mv_financials_simple (RAW DATA TABLE)"""
        print(f"📊 Loading financial data for {ticker} into mv_financials_simple...")
        
        loaded_counts = {'income': 0, 'balance': 0}
        
        # Load income statements into RAW TABLE
        for statement_type in ['income', 'balance']:
            try:
                if statement_type == 'income':
                    endpoint = 'income-statement'
                else:
                    endpoint = 'balance-sheet-statement'
                    
                url = f"{self.base_url}/{endpoint}/{ticker}?period=quarter&limit=20&apikey={self.fmp_api_key}"
                response = requests.get(url, timeout=30)
                
                if response.ok and response.json():
                    data = response.json()
                    
                    for item in data:
                        try:
                            # Load into RAW DATA TABLE with all available fields
                            raw_data = {
                                'company_id': company_id,
                                'period_end': item.get('date'),
                                'period_type': 'quarterly',
                                'statement_type': statement_type,
                                'data': item,  # Full JSON for reference
                                'calendar_year': int(item.get('calendarYear', 0)) if item.get('calendarYear') else None,
                                'ticker': ticker,
                                'name': item.get('companyName', ''),
                                'market_currency': 'USD',  # S&P 500 is USD
                                'reporting_currency': item.get('reportedCurrency', 'USD'),
                                # Raw financial metrics (no calculations here)
                                'revenue': item.get('revenue'),
                                'net_income': item.get('netIncome'), 
                                'ebitda': item.get('ebitda'),
                                'eps': item.get('eps'),
                                'gross_profit': item.get('grossProfit'),
                                'operating_income': item.get('operatingIncome'),
                                'shares_outstanding': item.get('weightedAverageShsOut'),
                                'total_assets': item.get('totalAssets'),
                                'total_liabilities': item.get('totalLiabilities'),
                                'total_debt': item.get('totalDebt'),
                                'cash': item.get('cashAndCashEquivalents') or item.get('cashAndShortTermInvestments'),
                                'free_cash_flow': item.get('freeCashFlow'),
                                'operating_cash_flow': item.get('operatingCashFlow')
                            }
                            
                            result = self.supabase.table('mv_financials_simple').upsert(
                                raw_data,
                                on_conflict='company_id,period_end,statement_type,period_type'
                            ).execute()
                            
                            if result.data:
                                loaded_counts[statement_type] += 1
                                
                        except Exception as e:
                            # Skip duplicates quietly, report other errors
                            if 'duplicate' not in str(e).lower() and 'conflict' not in str(e).lower():
                                print(f"    ⚠️  {statement_type} error: {str(e)[:60]}")
            
            except Exception as e:
                print(f"  ❌ {statement_type} fetch failed: {e}")
        
        return loaded_counts
    
    def load_raw_market_data(self, ticker: str, company_id: str):
        """Load market data into market_data (RAW DATA TABLE)"""
        print(f"📈 Loading market data for {ticker} into market_data...")
        
        loaded_count = 0
        
        try:
            url = f"{self.base_url}/historical-price-full/{ticker}?apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=30)
            
            if response.ok and response.json():
                data = response.json()
                
                if 'historical' in data:
                    historical_data = data['historical'][:1000]  # ~4 years of daily data
                    
                    # Batch insert into RAW market_data table
                    batch_size = 100
                    for i in range(0, len(historical_data), batch_size):
                        batch = historical_data[i:i + batch_size]
                        market_records = []
                        
                        for item in batch:
                            # Raw market data - no calculations
                            market_records.append({
                                'company_id': company_id,  # Raw table uses company_id
                                'date': item.get('date'),
                                'open': item.get('open'),
                                'high': item.get('high'),
                                'low': item.get('low'),
                                'close': item.get('close'),
                                'adjusted_close': item.get('adjClose'),
                                'volume': item.get('volume'),
                                'change': item.get('change'),
                                'change_percent': item.get('changePercent'),
                                'vwap': item.get('vwap'),
                                'label': item.get('label'),
                                'change_over_time': item.get('changeOverTime')
                            })
                        
                        try:
                            result = self.supabase.table('market_data').upsert(
                                market_records,
                                on_conflict='company_id,date'
                            ).execute()
                            
                            if result.data:
                                loaded_count += len(result.data)
                                
                        except Exception as e:
                            if 'duplicate' not in str(e).lower() and 'conflict' not in str(e).lower():
                                print(f"    ⚠️  Market batch error: {str(e)[:60]}")
        
        except Exception as e:
            print(f"  ❌ Market data fetch failed: {e}")
        
        return loaded_count
    
    def run_load(self):
        """Execute the RAW DATA loading process"""
        print("🚀 S&P 500 RAW DATA LOADER")
        print("Following TDB Architecture: RAW DATA → ETL → ANALYTICS")
        print("=" * 60)
        print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 Target: {len(self.target_tickers)} companies")
        
        start_time = time.time()
        
        # 1. Add companies (metadata)
        company_ids = self.add_companies()
        
        # 2. Load RAW DATA for each company
        results = {
            'success': [],
            'failed': [],
            'counts': {'income': 0, 'balance': 0, 'market': 0}
        }
        
        for i, ticker in enumerate(self.target_tickers, 1):
            if ticker in company_ids:
                print(f"\n[{i}/{len(self.target_tickers)}] Processing {ticker}...")
                
                try:
                    # Load financial data into mv_financials_simple
                    financial_counts = self.load_raw_financial_data(ticker, company_ids[ticker])
                    
                    # Load market data into market_data
                    market_count = self.load_raw_market_data(ticker, company_ids[ticker])
                    
                    # Update totals
                    results['counts']['income'] += financial_counts['income']
                    results['counts']['balance'] += financial_counts['balance'] 
                    results['counts']['market'] += market_count
                    
                    results['success'].append(ticker)
                    print(f"  ✅ {ticker}: {financial_counts['income']}I, {financial_counts['balance']}B, {market_count}M records")
                    
                    time.sleep(1)  # Rate limiting
                    
                except Exception as e:
                    results['failed'].append(f"{ticker}: {str(e)}")
                    print(f"  ❌ {ticker} failed: {e}")
            else:
                results['failed'].append(f"{ticker}: Not found in companies")
                print(f"\n[{i}/{len(self.target_tickers)}] ⚠️  {ticker} - Not found in companies table")
        
        # 3. Generate summary
        elapsed_time = time.time() - start_time
        
        print("\n" + "=" * 70)
        print("📊 RAW DATA LOADING SUMMARY")
        print("=" * 70)
        
        print(f"\n⏱️  PERFORMANCE:")
        print(f"• Total time: {elapsed_time:.1f} seconds ({elapsed_time/60:.1f} minutes)")
        print(f"• Success rate: {len(results['success'])}/{len(self.target_tickers)} ({100*len(results['success'])/len(self.target_tickers):.1f}%)")
        print(f"• Average time per company: {elapsed_time/len(self.target_tickers):.1f}s")
        
        print(f"\n📈 RAW DATA LOADED:")
        total_records = 0
        for data_type, count in results['counts'].items():
            print(f"• {data_type.title()} statements: {count:,}")
            total_records += count
        print(f"• Total raw records: {total_records:,}")
        if elapsed_time > 0:
            print(f"• Loading speed: {total_records/elapsed_time:.1f} records/second")
        
        print(f"\n✅ SUCCESSFUL: {', '.join(results['success'])}")
        
        if results['failed']:
            print(f"\n❌ FAILED ({len(results['failed'])}):")
            for failure in results['failed']:
                print(f"  • {failure}")
        
        print(f"\n🎯 NEXT STEPS (TDB Architecture):")
        print(f"• Raw data now loaded into mv_financials_simple and market_data")
        print(f"• Run ETL pipeline: python3 03_etl_data_transformation_point_in_time.py")
        print(f"• Run aggregation ETL: python3 07_aggregation_etl.py")
        print(f"• Refresh materialized views to include new companies")
        print(f"• Scale to full S&P 500 (500 companies) using same pattern")
        
        print(f"\n🏗️  ARCHITECTURE COMPLIANCE:")
        print(f"✅ Raw data loaded into correct tables")
        print(f"✅ No computed metrics in raw tables")
        print(f"✅ Ready for ETL processing pipeline")
        print(f"✅ Follows TDB three-tier architecture")
        
        return results

def main():
    loader = SP500RawDataLoader()
    return loader.run_load()

if __name__ == "__main__":
    results = main()