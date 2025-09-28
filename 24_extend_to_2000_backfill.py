#!/usr/bin/env python3
"""
FMP Historical Data Extension to Year 2000
Extend historical market data back to 2000 where available (20+ years coverage)
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_context, get_supabase
from datetime import datetime, timedelta
import requests
import time
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)
ctx = get_context()

class FMPExtendTo2000:
    """Extend historical data back to year 2000"""
    
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.fmp_base_url = "https://financialmodelingprep.com/api/v3"
        self.session = requests.Session()
        
    def analyze_current_earliest_dates(self) -> Dict:
        """Analyze current earliest dates to see extension opportunities"""
        
        print("🔍 ANALYZING CURRENT EARLIEST DATES FOR 2000 EXTENSION")
        print("="*70)
        
        companies = self.supabase.table('companies').select('ticker, name').execute()
        all_tickers = sorted([c['ticker'] for c in companies.data])
        
        earliest_dates = {}
        extension_opportunities = []
        
        for ticker in all_tickers:
            earliest = self.supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date').limit(1).execute()
            if earliest.data:
                earliest_date = earliest.data[0]['date']
                earliest_dates[ticker] = earliest_date
                
                # Calculate potential extension
                current_start = datetime.fromisoformat(earliest_date)
                target_start = datetime.fromisoformat('2000-01-01')
                
                if current_start > target_start:
                    potential_days = (current_start - target_start).days
                    potential_years = round(potential_days / 365.25, 1)
                    
                    extension_opportunities.append({
                        'ticker': ticker,
                        'current_start': earliest_date,
                        'potential_extension_years': potential_years,
                        'potential_records': potential_days
                    })
        
        # Sort by potential extension
        extension_opportunities.sort(key=lambda x: x['potential_extension_years'], reverse=True)
        
        analysis = {
            'total_companies': len(all_tickers),
            'earliest_dates': earliest_dates,
            'extension_opportunities': extension_opportunities,
            'total_potential_records': sum([opp['potential_records'] for opp in extension_opportunities])
        }
        
        print(f"Companies analyzed: {analysis['total_companies']}")
        print(f"Total potential additional records: {analysis['total_potential_records']:,}")
        
        print(f"\nTop extension opportunities:")
        for opp in extension_opportunities[:10]:
            print(f"  {opp['ticker']}: {opp['current_start']} → potential +{opp['potential_extension_years']} years ({opp['potential_records']:,} records)")
        
        return analysis
    
    def fetch_extended_historical_data(self, ticker: str, target_start: str, current_start: str) -> List[Dict]:
        """Fetch historical data from target start to current start"""
        
        # Calculate end date (day before current data starts)
        end_date = (datetime.fromisoformat(current_start) - timedelta(days=1)).strftime('%Y-%m-%d')
        
        url = f"{self.fmp_base_url}/historical-price-full/{ticker}"
        params = {
            'from': target_start,
            'to': end_date,
            'apikey': self.fmp_api_key
        }
        
        try:
            response = self.session.get(url, params=params, timeout=30)
            response.raise_for_status()
            
            data = response.json()
            
            if 'historical' in data and data['historical']:
                print(f"✅ {ticker}: Retrieved {len(data['historical'])} records ({target_start} to {end_date})")
                return data['historical']
            else:
                print(f"⚠️  {ticker}: No data available for {target_start} to {end_date}")
                return []
                
        except requests.exceptions.RequestException as e:
            print(f"❌ {ticker}: API request failed - {e}")
            return []
        except Exception as e:
            print(f"❌ {ticker}: Error processing data - {e}")
            return []
    
    def transform_and_insert_data(self, ticker: str, fmp_data: List[Dict]) -> Dict:
        """Transform FMP data and insert into both tables"""
        
        # Get company_id
        company = self.supabase.table('companies').select('id').eq('ticker', ticker).execute()
        if not company.data:
            return {'status': 'error', 'message': 'Company not found'}
        
        company_id = company.data[0]['id']
        
        # Transform data
        market_data_records = []
        daily_records = []
        
        for record in fmp_data:
            try:
                # Market data record (raw table)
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
                market_data_records.append(market_record)
                
                # Daily record (normalized table)
                daily_record = {
                    'ticker': ticker,
                    'date': record['date'],
                    'open_usd': record.get('open'),
                    'high_usd': record.get('high'),
                    'low_usd': record.get('low'),
                    'close_usd': record.get('close'),
                    'volume': record.get('volume'),
                    'market_cap_usd': None,
                    'shares_outstanding': None
                }
                daily_records.append(daily_record)
                
            except Exception as e:
                print(f"⚠️  {ticker}: Error transforming record {record.get('date')}: {e}")
                continue
        
        # Insert in batches
        results = {
            'status': 'success',
            'records_transformed': len(market_data_records),
            'market_data_inserted': 0,
            'daily_data_inserted': 0,
            'errors': []
        }
        
        # Insert market_data
        try:
            batch_size = 1000
            for i in range(0, len(market_data_records), batch_size):
                batch = market_data_records[i:i+batch_size]
                self.supabase.table('market_data').insert(batch).execute()
                results['market_data_inserted'] += len(batch)
                print(f"  Inserted market_data batch {i//batch_size + 1}")
        except Exception as e:
            results['errors'].append(f"market_data: {str(e)}")
        
        # Insert market_data_daily
        try:
            for i in range(0, len(daily_records), batch_size):
                batch = daily_records[i:i+batch_size]
                self.supabase.table('market_data_daily').insert(batch).execute()
                results['daily_data_inserted'] += len(batch)
                print(f"  Inserted daily_data batch {i//batch_size + 1}")
        except Exception as e:
            results['errors'].append(f"daily_data: {str(e)}")
        
        return results
    
    def execute_2000_extension(self, limit_companies: Optional[int] = None) -> Dict:
        """Execute extension back to 2000"""
        
        # Analyze current state
        analysis = self.analyze_current_earliest_dates()
        
        print(f"\n🚀 STARTING 2000 EXTENSION")
        print("="*40)
        
        opportunities = analysis['extension_opportunities']
        if limit_companies:
            opportunities = opportunities[:limit_companies]
            print(f"Processing first {limit_companies} companies with biggest extensions")
        
        results = {
            'companies_processed': [],
            'companies_failed': [],
            'companies_no_data': [],
            'total_records_fetched': 0,
            'total_records_inserted': 0,
            'errors': []
        }
        
        for i, opportunity in enumerate(opportunities, 1):
            ticker = opportunity['ticker']
            current_start = opportunity['current_start']
            potential_years = opportunity['potential_extension_years']
            
            print(f"\n[{i}/{len(opportunities)}] Extending {ticker} (+{potential_years} years)...")
            
            try:
                # Fetch data from 2000 to current start
                fmp_data = self.fetch_extended_historical_data(ticker, '2000-01-01', current_start)
                
                if not fmp_data:
                    results['companies_no_data'].append(ticker)
                    continue
                
                # Transform and insert
                insert_result = self.transform_and_insert_data(ticker, fmp_data)
                
                if insert_result['status'] == 'success':
                    results['companies_processed'].append(ticker)
                    results['total_records_fetched'] += len(fmp_data)
                    results['total_records_inserted'] += (insert_result['market_data_inserted'] + insert_result['daily_data_inserted'])
                    print(f"✅ {ticker}: Added {len(fmp_data):,} records (+{potential_years} years)")
                else:
                    results['companies_failed'].append(ticker)
                    results['errors'].extend(insert_result.get('errors', []))
                
                # Rate limiting
                time.sleep(0.3)
                
            except Exception as e:
                results['companies_failed'].append(ticker)
                results['errors'].append(f"{ticker}: {str(e)}")
                print(f"❌ {ticker}: Unexpected error - {e}")
        
        print(f"\n✅ 2000 EXTENSION COMPLETE")
        print(f"Companies successfully extended: {len(results['companies_processed'])}")
        print(f"Companies with no additional data: {len(results['companies_no_data'])}")
        print(f"Companies failed: {len(results['companies_failed'])}")
        print(f"Total additional records: {results['total_records_inserted']:,}")
        
        # Show new historical coverage
        if results['companies_processed']:
            print(f"\n📈 NEW HISTORICAL COVERAGE:")
            for ticker in results['companies_processed'][:5]:
                earliest = self.supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date').limit(1).execute()
                if earliest.data:
                    new_start = earliest.data[0]['date']
                    years_coverage = round((datetime.now() - datetime.fromisoformat(new_start)).days / 365.25, 1)
                    print(f"  {ticker}: Now starts {new_start} ({years_coverage} years coverage)")
        
        return results

def main():
    """Execute 2000 extension for high-potential companies"""
    
    print("🚀 EXTEND TDB HISTORICAL DATA TO YEAR 2000")
    print("="*60)
    print("Target: 20+ years of historical coverage where available")
    
    extender = FMPExtendTo2000()
    
    # Process ALL companies for complete 2000 extension
    print("\nProcessing ALL companies for complete extension to 2000...")
    results = extender.execute_2000_extension()
    
    if results['companies_processed']:
        print(f"\n🎉 SUCCESS! Extended {len(results['companies_processed'])} companies")
        print(f"Added {results['total_records_inserted']:,} additional historical records")
        print("\n🎯 Ready to extend remaining companies")
        print("Remove limit_companies parameter to process all companies")
    else:
        print(f"\n⚠️  No extensions completed. Check API availability.")

if __name__ == "__main__":
    main()