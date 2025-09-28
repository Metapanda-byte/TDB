#!/usr/bin/env python3
"""
FMP Historical Data Backfill
Load missing historical market data (2015-2020) for existing 27 companies using FMP API
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_context, get_supabase
from datetime import datetime, timedelta
import requests
import time
import logging
from typing import Dict, List, Optional
import os

logger = logging.getLogger(__name__)
ctx = get_context()

class FMPHistoricalBackfill:
    """Load missing historical data using FMP API"""
    
    def __init__(self):
        self.supabase = get_supabase()
        
        # FMP API configuration - using existing key from codebase
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        
        self.fmp_base_url = "https://financialmodelingprep.com/api/v3"
        self.session = requests.Session()
        
    def analyze_historical_gaps(self) -> Dict:
        """Analyze what historical data we're missing"""
        
        print("🔍 ANALYZING HISTORICAL DATA GAPS")
        print("="*50)
        
        # Get all companies
        companies = self.supabase.table('companies').select('ticker, name').execute()
        all_tickers = [c['ticker'] for c in companies.data]
        
        gaps_analysis = {
            'total_companies': len(all_tickers),
            'companies': all_tickers,
            'current_earliest_dates': {},
            'target_start_date': '2000-01-01',
            'estimated_missing_records': 0
        }
        
        # Check current earliest dates for sample companies
        sample_tickers = all_tickers[:5]
        for ticker in sample_tickers:
            earliest = self.supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date').limit(1).execute()
            if earliest.data:
                current_earliest = earliest.data[0]['date']
                gaps_analysis['current_earliest_dates'][ticker] = current_earliest
                
                # Calculate missing days
                current_date = datetime.fromisoformat(current_earliest)
                target_date = datetime.fromisoformat(gaps_analysis['target_start_date'])
                missing_days = (current_date - target_date).days
                gaps_analysis['estimated_missing_records'] += missing_days
        
        # Scale to all companies
        avg_missing_per_company = gaps_analysis['estimated_missing_records'] // len(sample_tickers)
        gaps_analysis['estimated_missing_records'] = avg_missing_per_company * len(all_tickers)
        
        print(f"Companies to backfill: {gaps_analysis['total_companies']}")
        print(f"Target start date: {gaps_analysis['target_start_date']}")
        print(f"Current earliest dates (sample):")
        for ticker, date in gaps_analysis['current_earliest_dates'].items():
            print(f"  {ticker}: {date}")
        print(f"Estimated missing records: {gaps_analysis['estimated_missing_records']:,}")
        
        return gaps_analysis
    
    def fetch_historical_data_fmp(self, ticker: str, start_date: str, end_date: str) -> List[Dict]:
        """Fetch historical data from FMP API"""
        
        url = f"{self.fmp_base_url}/historical-price-full/{ticker}"
        params = {
            'from': start_date,
            'to': end_date,
            'apikey': self.fmp_api_key
        }
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if 'historical' in data and data['historical']:
                print(f"✅ {ticker}: Retrieved {len(data['historical'])} historical records")
                return data['historical']
            else:
                print(f"⚠️  {ticker}: No historical data returned")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"❌ {ticker}: API request failed - {e}")
            return []
        except Exception as e:
            print(f"❌ {ticker}: Error processing data - {e}")
            return []
    
    def transform_fmp_to_market_data(self, ticker: str, fmp_data: List[Dict]) -> List[Dict]:
        """Transform FMP data to our market_data_daily format"""
        
        # Get company_id for market_data table (uses company_id, not ticker)
        company = self.supabase.table('companies').select('id').eq('ticker', ticker).execute()
        if not company.data:
            print(f"❌ {ticker}: Company not found in database")
            return []
        
        company_id = company.data[0]['id']
        
        transformed_records = []
        
        for record in fmp_data:
            try:
                # Transform to market_data format (raw table with company_id)
                market_record = {
                    'company_id': company_id,
                    'date': record['date'],
                    'open': record.get('open'),
                    'high': record.get('high'), 
                    'low': record.get('low'),
                    'close': record.get('close'),
                    'adjusted_close': record.get('adjClose', record.get('close')),
                    'volume': record.get('volume'),
                    'unadjusted_volume': record.get('unadjustedVolume', record.get('volume')),
                    'change': record.get('change'),
                    'change_percent': record.get('changePercent'),
                    'vwap': record.get('vwap'),
                    'label': record.get('label', record['date']),
                    'change_over_time': record.get('changeOverTime', record.get('changePercent', 0) / 100 if record.get('changePercent') else 0)
                }
                
                # Also create market_data_daily record (normalized table with ticker)
                daily_record = {
                    'ticker': ticker,
                    'date': record['date'],
                    'open_usd': record.get('open'),
                    'high_usd': record.get('high'),
                    'low_usd': record.get('low'), 
                    'close_usd': record.get('close'),
                    'volume': record.get('volume'),
                    'market_cap_usd': None,  # Will be calculated later
                    'shares_outstanding': None  # Will be filled later
                }
                
                transformed_records.append({
                    'market_data': market_record,
                    'market_data_daily': daily_record
                })
                
            except Exception as e:
                print(f"⚠️  {ticker}: Error transforming record {record.get('date', 'unknown')}: {e}")
                continue
        
        return transformed_records
    
    def load_historical_data_for_ticker(self, ticker: str, target_start_date: str) -> Dict:
        """Load historical data for one ticker"""
        
        print(f"\n📈 Loading historical data for {ticker}")
        print("-" * 40)
        
        # Get current earliest date
        current_earliest = self.supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date').limit(1).execute()
        
        if not current_earliest.data:
            print(f"❌ {ticker}: No existing data found")
            return {'status': 'error', 'message': 'No existing data'}
        
        current_start = current_earliest.data[0]['date']
        end_date = (datetime.fromisoformat(current_start) - timedelta(days=1)).strftime('%Y-%m-%d')
        
        print(f"Target range: {target_start_date} to {end_date}")
        print(f"Current data starts: {current_start}")
        
        # Fetch from FMP
        fmp_data = self.fetch_historical_data_fmp(ticker, target_start_date, end_date)
        
        if not fmp_data:
            return {'status': 'no_data', 'records_fetched': 0}
        
        # Transform data
        transformed_data = self.transform_fmp_to_market_data(ticker, fmp_data)
        
        if not transformed_data:
            return {'status': 'transform_error', 'records_fetched': len(fmp_data)}
        
        # Insert in batches
        results = {
            'status': 'success',
            'records_fetched': len(fmp_data),
            'records_transformed': len(transformed_data),
            'market_data_inserted': 0,
            'market_data_daily_inserted': 0,
            'errors': []
        }
        
        # Insert market_data (raw table)
        try:
            market_data_records = [r['market_data'] for r in transformed_data]
            batch_size = 1000
            
            for i in range(0, len(market_data_records), batch_size):
                batch = market_data_records[i:i+batch_size]
                self.supabase.table('market_data').insert(batch).execute()
                results['market_data_inserted'] += len(batch)
                print(f"  Inserted market_data batch {i//batch_size + 1}")
                
        except Exception as e:
            results['errors'].append(f"market_data: {str(e)}")
            
        # Insert market_data_daily (normalized table)
        try:
            daily_records = [r['market_data_daily'] for r in transformed_data]
            
            for i in range(0, len(daily_records), batch_size):
                batch = daily_records[i:i+batch_size]
                self.supabase.table('market_data_daily').insert(batch).execute()
                results['market_data_daily_inserted'] += len(batch)
                print(f"  Inserted market_data_daily batch {i//batch_size + 1}")
                
        except Exception as e:
            results['errors'].append(f"market_data_daily: {str(e)}")
        
        print(f"✅ {ticker}: Inserted {results['market_data_inserted']} + {results['market_data_daily_inserted']} records")
        
        return results
    
    def execute_historical_backfill(self, limit_companies: Optional[int] = None) -> Dict:
        """Execute historical backfill for all companies"""
        
        # Analyze gaps
        gaps_analysis = self.analyze_historical_gaps()
        
        print(f"\n🚀 STARTING HISTORICAL BACKFILL")
        print("="*50)
        
        companies_to_process = gaps_analysis['companies']
        if limit_companies:
            companies_to_process = companies_to_process[:limit_companies]
            print(f"Limited to first {limit_companies} companies for testing")
        
        results = {
            'companies_processed': [],
            'companies_failed': [],
            'total_records_fetched': 0,
            'total_records_inserted': 0,
            'errors': []
        }
        
        for i, ticker in enumerate(companies_to_process, 1):
            print(f"\n[{i}/{len(companies_to_process)}] Processing {ticker}...")
            
            try:
                ticker_result = self.load_historical_data_for_ticker(ticker, gaps_analysis['target_start_date'])
                
                if ticker_result['status'] == 'success':
                    results['companies_processed'].append(ticker)
                    results['total_records_fetched'] += ticker_result['records_fetched']
                    results['total_records_inserted'] += ticker_result['market_data_inserted'] + ticker_result['market_data_daily_inserted']
                else:
                    results['companies_failed'].append(ticker)
                    results['errors'].extend(ticker_result.get('errors', []))
                
                # Rate limiting
                time.sleep(0.3)  # FMP allows 300 calls/minute
                
            except Exception as e:
                results['companies_failed'].append(ticker)
                results['errors'].append(f"{ticker}: {str(e)}")
                print(f"❌ {ticker}: Unexpected error - {e}")
        
        print(f"\n✅ HISTORICAL BACKFILL COMPLETE")
        print(f"Companies processed: {len(results['companies_processed'])}")
        print(f"Companies failed: {len(results['companies_failed'])}")
        print(f"Total records fetched: {results['total_records_fetched']:,}")
        print(f"Total records inserted: {results['total_records_inserted']:,}")
        
        return results

def main():
    """Execute FMP historical backfill"""
    
    print("🚀 FMP HISTORICAL DATA BACKFILL")
    print("="*50)
    
    backfiller = FMPHistoricalBackfill()
    
    # Process all 27 companies
    print("Processing all 27 companies...")
    results = backfiller.execute_historical_backfill()
    
    if results['companies_processed']:
        print(f"\n🎯 SUCCESS! Ready to process all {27} companies")
        print("Remove limit_companies parameter to process all companies")
    else:
        print(f"\n⚠️  Issues detected. Review errors before proceeding:")
        for error in results['errors'][:3]:
            print(f"  • {error}")

if __name__ == "__main__":
    main()