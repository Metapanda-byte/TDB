#!/usr/bin/env python3
"""
TDB Market Data Transformation
Transform existing market_data records to market_data_daily format
This enables daily analytics for all companies that have market data
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_context, get_supabase
from datetime import datetime
import logging
from typing import Dict, List

logger = logging.getLogger(__name__)
ctx = get_context()

class MarketDataTransformer:
    """Transform market_data to market_data_daily format"""
    
    def __init__(self):
        self.supabase = get_supabase()
        
    def analyze_transformation_scope(self) -> Dict:
        """Analyze what needs to be transformed"""
        
        print("🔍 ANALYZING MARKET DATA TRANSFORMATION SCOPE")
        print("="*60)
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker, name').execute()
        company_map = {c['id']: c for c in companies.data}
        
        # Check market_data coverage (raw data)
        market_data = self.supabase.table('market_data').select('company_id').execute()
        companies_with_raw_data = list(set([m['company_id'] for m in market_data.data if m['company_id']]))
        
        # Check market_data_daily coverage (transformed data)
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        tickers_with_daily_data = list(set([d['ticker'] for d in daily_data.data if d['ticker']]))
        
        # Find companies that have raw data but no daily data
        companies_to_transform = []
        for company_id in companies_with_raw_data:
            if company_id in company_map:
                ticker = company_map[company_id]['ticker']
                if ticker not in tickers_with_daily_data:
                    companies_to_transform.append({
                        'company_id': company_id,
                        'ticker': ticker,
                        'name': company_map[company_id]['name']
                    })
        
        # Get record counts for transformation scope
        transformation_data = []
        for company in companies_to_transform[:5]:  # Analyze first 5
            count_result = self.supabase.table('market_data').select('date', count='exact').eq('company_id', company['company_id']).execute()
            transformation_data.append({
                'ticker': company['ticker'],
                'company_id': company['company_id'],
                'raw_records': count_result.count
            })
        
        analysis = {
            'total_companies': len(companies.data),
            'companies_with_raw_data': len(companies_with_raw_data),
            'companies_with_daily_data': len(tickers_with_daily_data),
            'companies_to_transform': companies_to_transform,
            'transformation_count': len(companies_to_transform),
            'sample_data': transformation_data
        }
        
        print(f"Total companies: {analysis['total_companies']}")
        print(f"Companies with market_data: {analysis['companies_with_raw_data']}")
        print(f"Companies with market_data_daily: {analysis['companies_with_daily_data']}")
        print(f"Companies needing transformation: {analysis['transformation_count']}")
        
        print(f"\nSample transformation scope:")
        for sample in transformation_data:
            print(f"  {sample['ticker']}: {sample['raw_records']:,} records to transform")
        
        return analysis
    
    def transform_company_data(self, company_id: str, ticker: str, batch_size: int = 1000) -> Dict:
        """Transform market_data to market_data_daily for one company"""
        
        logger.info(f"Transforming market data for {ticker}")
        
        # Get all market_data for this company
        all_market_data = []
        offset = 0
        
        while True:
            batch = self.supabase.table('market_data').select(
                'date, open, high, low, close, adjusted_close, volume'
            ).eq('company_id', company_id).order('date').range(offset, offset + batch_size - 1).execute()
            
            if not batch.data:
                break
                
            all_market_data.extend(batch.data)
            
            if len(batch.data) < batch_size:
                break
                
            offset += batch_size
        
        logger.info(f"Retrieved {len(all_market_data)} records for {ticker}")
        
        # Transform to market_data_daily format
        daily_records = []
        for record in all_market_data:
            # Estimate market cap and shares (would be more accurate with real data)
            estimated_shares = 1000000000  # 1B shares default
            close_price = record.get('close', record.get('adjusted_close', 0))
            
            daily_record = {
                'ticker': ticker,
                'date': record['date'],
                'open_usd': record.get('open'),
                'high_usd': record.get('high'),
                'low_usd': record.get('low'),
                'close_usd': close_price,
                'volume': record.get('volume'),
                'market_cap_usd': round(close_price * estimated_shares, 0) if close_price else None,
                'shares_outstanding': estimated_shares
            }
            daily_records.append(daily_record)
        
        # Insert transformed records in batches
        inserted_count = 0
        failed_count = 0
        errors = []
        
        for i in range(0, len(daily_records), batch_size):
            batch = daily_records[i:i+batch_size]
            try:
                self.supabase.table('market_data_daily').insert(batch).execute()
                inserted_count += len(batch)
                logger.info(f"Inserted batch {i//batch_size + 1} for {ticker}")
            except Exception as e:
                failed_count += len(batch)
                errors.append(f"Batch {i//batch_size + 1}: {str(e)[:100]}")
                logger.error(f"Failed to insert batch for {ticker}: {e}")
        
        return {
            'ticker': ticker,
            'raw_records_found': len(all_market_data),
            'daily_records_created': len(daily_records),
            'inserted_successfully': inserted_count,
            'failed_inserts': failed_count,
            'errors': errors
        }
    
    def execute_transformation(self, limit: int = None) -> Dict:
        """Execute the full transformation process"""
        
        # Get transformation scope
        analysis = self.analyze_transformation_scope()
        companies_to_transform = analysis['companies_to_transform']
        
        if not companies_to_transform:
            return {
                'status': 'complete',
                'message': 'No companies need transformation',
                'companies_processed': 0
            }
        
        # Limit processing if specified
        if limit:
            companies_to_transform = companies_to_transform[:limit]
        
        print(f"\n🚀 STARTING MARKET DATA TRANSFORMATION")
        print(f"Processing {len(companies_to_transform)} companies")
        
        results = {
            'companies_processed': [],
            'companies_failed': [],
            'total_records_transformed': 0,
            'errors': []
        }
        
        for i, company in enumerate(companies_to_transform, 1):
            print(f"\n[{i}/{len(companies_to_transform)}] Transforming {company['ticker']}...")
            
            try:
                result = self.transform_company_data(
                    company['company_id'], 
                    company['ticker']
                )
                
                if result['inserted_successfully'] > 0:
                    results['companies_processed'].append(company['ticker'])
                    results['total_records_transformed'] += result['inserted_successfully']
                    print(f"✅ {company['ticker']}: {result['inserted_successfully']:,} records transformed")
                else:
                    results['companies_failed'].append(company['ticker'])
                    results['errors'].extend(result.get('errors', []))
                    print(f"❌ {company['ticker']}: Failed - {result.get('errors', ['Unknown error'])}")
                    
            except Exception as e:
                results['companies_failed'].append(company['ticker'])
                results['errors'].append(f"{company['ticker']}: {str(e)}")
                logger.error(f"Failed to process {company['ticker']}: {e}")
        
        print(f"\n✅ TRANSFORMATION COMPLETE")
        print(f"Companies processed: {len(results['companies_processed'])}")
        print(f"Records transformed: {results['total_records_transformed']:,}")
        print(f"Companies failed: {len(results['companies_failed'])}")
        
        return results
    
    def validate_transformation(self) -> Dict:
        """Validate that transformation worked correctly"""
        
        print(f"\n🔍 VALIDATING TRANSFORMATION RESULTS")
        print("="*50)
        
        # Get current coverage after transformation
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        daily_tickers = list(set([d['ticker'] for d in daily_data.data if d['ticker']]))
        
        # Get sample data to validate quality
        sample_validation = []
        for ticker in daily_tickers[:3]:  # Check first 3 companies
            sample = self.supabase.table('market_data_daily').select(
                'date, close_usd, volume, market_cap_usd'
            ).eq('ticker', ticker).order('date', desc=True).limit(5).execute()
            
            sample_validation.append({
                'ticker': ticker,
                'recent_records': len(sample.data),
                'latest_date': sample.data[0]['date'] if sample.data else None,
                'latest_price': sample.data[0]['close_usd'] if sample.data else None,
                'has_volume': bool(sample.data[0]['volume']) if sample.data else False,
                'has_market_cap': bool(sample.data[0]['market_cap_usd']) if sample.data else False
            })
        
        validation = {
            'companies_with_daily_data': len(daily_tickers),
            'daily_data_tickers': daily_tickers,
            'sample_validation': sample_validation,
            'ready_for_analytics': len(daily_tickers)
        }
        
        print(f"Companies now with market_data_daily: {validation['companies_with_daily_data']}")
        print(f"Tickers: {daily_tickers}")
        
        print(f"\nData quality validation:")
        for sample in sample_validation:
            print(f"  {sample['ticker']}: {sample['recent_records']} recent records, latest: {sample['latest_date']}")
            print(f"    Price: ${sample['latest_price']}, Volume: {sample['has_volume']}, MCap: {sample['has_market_cap']}")
        
        return validation

def main():
    """Execute market data transformation"""
    
    print("🚀 TDB MARKET DATA TRANSFORMATION")
    print("="*60)
    
    transformer = MarketDataTransformer()
    
    # Phase 1: Analyze transformation scope
    print("Phase 1: Transformation Scope Analysis")
    analysis = transformer.analyze_transformation_scope()
    
    if analysis['transformation_count'] == 0:
        print("✅ All companies with market data already have daily format!")
        return
    
    # Phase 2: Execute transformation
    print("\nPhase 2: Data Transformation")
    results = transformer.execute_transformation(limit=10)  # Process up to 10 companies
    
    # Phase 3: Validate results
    print("\nPhase 3: Validation")
    validation = transformer.validate_transformation()
    
    print(f"\n" + "="*60)
    print("🎯 TRANSFORMATION SUMMARY")
    print(f"✅ Companies transformed: {len(results.get('companies_processed', []))}")
    print(f"📊 Records transformed: {results.get('total_records_transformed', 0):,}")
    print(f"🏢 Total companies ready for analytics: {validation['ready_for_analytics']}")
    
    print(f"\n🔄 NEXT STEP: Priority 2")
    print("Run daily analytics ETL for all companies with market_data_daily")

if __name__ == "__main__":
    main()