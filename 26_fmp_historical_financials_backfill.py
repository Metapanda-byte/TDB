#!/usr/bin/env python3
"""
FMP Historical Financials Backfill (2000-2015)
Load missing historical financial statements back to 2000 to match market data depth
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_context, get_supabase
from datetime import datetime, timedelta
import requests
import time
import logging
from typing import Dict, List, Optional
import json

logger = logging.getLogger(__name__)
ctx = get_context()

class FMPHistoricalFinancialsBackfill:
    """Load missing historical financial statements using FMP API"""
    
    def __init__(self):
        self.supabase = get_supabase()
        self.fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        self.fmp_base_url = "https://financialmodelingprep.com/api/v3"
        self.session = requests.Session()
        
    def analyze_financial_gaps(self) -> Dict:
        """Analyze what historical financial data we're missing"""
        
        print("🔍 ANALYZING FINANCIAL DATA GAPS (2000-2015)")
        print("="*60)
        
        # Get all companies
        companies = self.supabase.table('companies').select('ticker, name, id').execute()
        all_companies = {c['ticker']: c for c in companies.data}
        
        gaps_analysis = {
            'total_companies': len(all_companies),
            'companies': all_companies,
            'current_financial_coverage': {},
            'target_start_date': '2000-01-01',
            'estimated_missing_periods': 0
        }
        
        # Check current financial data coverage for sample companies
        sample_tickers = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'META']
        
        for ticker in sample_tickers:
            print(f"\n📊 Checking {ticker} financial coverage...")
            
            # Check current earliest financial data
            earliest_financial = self.supabase.table('mv_financials_simple').select('period_end').eq('ticker', ticker).order('period_end').limit(1).execute()
            
            if earliest_financial.data:
                current_start = earliest_financial.data[0]['period_end']
                gaps_analysis['current_financial_coverage'][ticker] = current_start
                
                # Calculate gap
                current_date = datetime.fromisoformat(current_start)
                target_date = datetime.fromisoformat(gaps_analysis['target_start_date'])
                
                if current_date > target_date:
                    missing_years = (current_date - target_date).days / 365.25
                    missing_quarters = int(missing_years * 4)
                    gaps_analysis['estimated_missing_periods'] += missing_quarters
                    
                    print(f"  Current start: {current_start}")
                    print(f"  Gap to 2000: {missing_years:.1f} years (~{missing_quarters} quarters)")
                else:
                    print(f"  Current start: {current_start} (already covers target)")
            else:
                print(f"  No financial data found")
                gaps_analysis['current_financial_coverage'][ticker] = None
        
        # Get total estimated missing records across all companies
        avg_missing = gaps_analysis['estimated_missing_periods'] // len(sample_tickers) if sample_tickers else 0
        gaps_analysis['estimated_missing_periods'] = avg_missing * len(all_companies)
        
        print(f"\n📈 GAP ANALYSIS SUMMARY")
        print(f"Companies to backfill: {gaps_analysis['total_companies']}")
        print(f"Target coverage: 2000-2015 (15+ years)")
        print(f"Estimated missing quarterly periods: {gaps_analysis['estimated_missing_periods']:,}")
        print(f"Current coverage starts around: 2015 (needs 2000-2015 backfill)")
        
        return gaps_analysis
    
    def fetch_historical_financial_data(self, ticker: str, statement_type: str, target_start: str, current_start: str) -> List[Dict]:
        """Fetch historical financial data from FMP API"""
        
        # Calculate end date (year before current data starts to avoid overlap)
        current_start_dt = datetime.fromisoformat(current_start)
        end_date = (current_start_dt - timedelta(days=365)).strftime('%Y-%m-%d')
        
        # FMP endpoint mapping
        endpoints = {
            'income': 'income-statement',
            'balance': 'balance-sheet-statement', 
            'cash_flow': 'cash-flow-statement'
        }
        
        endpoint = endpoints.get(statement_type, 'income-statement')
        
        # Fetch both annual and quarterly data
        results = []
        
        for period in ['annual', 'quarter']:
            url = f"{self.fmp_base_url}/{endpoint}/{ticker}"
            params = {
                'period': period,
                'from': target_start,
                'to': end_date,
                'limit': 100,  # Get up to 100 periods (25 years * 4 quarters)
                'apikey': self.fmp_api_key
            }
            
            try:
                print(f"    Fetching {period} {statement_type} data ({target_start} to {end_date})...")
                response = self.session.get(url, params=params, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                
                if data and isinstance(data, list):
                    # Filter data to ensure it's within our target range
                    filtered_data = []
                    for record in data:
                        if record.get('date'):
                            record_date = datetime.fromisoformat(record['date'])
                            target_date = datetime.fromisoformat(target_start)
                            current_date = datetime.fromisoformat(current_start)
                            
                            if target_date <= record_date < current_date:
                                record['period_type'] = 'annual' if period == 'annual' else 'quarterly'
                                record['statement_type'] = statement_type
                                filtered_data.append(record)
                    
                    results.extend(filtered_data)
                    print(f"      ✅ Retrieved {len(filtered_data)} {period} records")
                else:
                    print(f"      ⚠️  No {period} data returned")
                    
                # Rate limiting
                time.sleep(0.2)
                
            except requests.exceptions.RequestException as e:
                print(f"      ❌ API request failed: {e}")
            except Exception as e:
                print(f"      ❌ Error processing {period} data: {e}")
        
        if results:
            print(f"    ✅ Total {statement_type}: {len(results)} records for {ticker}")
        else:
            print(f"    ⚠️  No {statement_type} data available for {ticker}")
        
        return results
    
    def transform_financial_data_to_schema(self, ticker: str, company_id: str, fmp_data: List[Dict]) -> Dict:
        """Transform FMP financial data to TDB schema"""
        
        financial_records = []
        
        for record in fmp_data:
            try:
                period_end = record.get('date')
                period_type = record.get('period_type', 'quarterly')
                statement_type = record.get('statement_type', 'income')
                
                # Create financial_statements record (raw JSON storage)
                financial_record = {
                    'company_id': company_id,
                    'period_end': period_end,
                    'period_type': period_type,
                    'statement_type': statement_type,
                    'data': record,  # Store full JSON
                    'reported_currency': record.get('reportedCurrency', 'USD'),
                    'calendar_year': record.get('calendarYear'),
                    'accepted_date': record.get('acceptedDate'),
                    'filing_date': record.get('fillingDate')  # Note: FMP uses 'fillingDate'
                }
                financial_records.append(financial_record)
                    
            except Exception as e:
                print(f"      ⚠️  Error transforming record for {period_end}: {e}")
                continue
        
        return {
            'status': 'success',
            'financial_statements': financial_records,
            'records_transformed': len(financial_records)
        }
    
    def insert_financial_data(self, ticker: str, transformed_data: Dict) -> Dict:
        """Insert transformed financial data into database"""
        
        results = {
            'status': 'success',
            'financial_statements_inserted': 0,
            'errors': []
        }
        
        # Insert financial_statements (raw JSON data)
        if transformed_data['financial_statements']:
            try:
                batch_size = 50  # Smaller batches for financial data
                financial_records = transformed_data['financial_statements']
                
                for i in range(0, len(financial_records), batch_size):
                    batch = financial_records[i:i+batch_size]
                    self.supabase.table('financial_statements').upsert(
                        batch, 
                        on_conflict='company_id,period_end,statement_type'
                    ).execute()
                    results['financial_statements_inserted'] += len(batch)
                    print(f"      Inserted financial_statements batch {i//batch_size + 1}")
                    
            except Exception as e:
                results['errors'].append(f"financial_statements: {str(e)}")
        
        if results['errors']:
            print(f"      ⚠️  {ticker}: {len(results['errors'])} errors during insert")
        else:
            print(f"      ✅ {ticker}: Inserted {results['financial_statements_inserted']} records")
        
        return results
    
    def load_historical_financials_for_company(self, ticker: str, company_data: Dict, target_start: str) -> Dict:
        """Load historical financial data for one company"""
        
        print(f"\n💰 Loading historical financials for {ticker}...")
        print("-" * 50)
        
        company_id = company_data['id']
        company_name = company_data['name']
        
        # Check current earliest financial date
        current_earliest = self.supabase.table('mv_financials_simple').select('period_end').eq('ticker', ticker).order('period_end').limit(1).execute()
        
        if not current_earliest.data:
            print(f"  ⚠️  No existing financial data for {ticker}, loading all available")
            current_start = '2030-01-01'  # Use future date to load everything
        else:
            current_start = current_earliest.data[0]['period_end']
            print(f"  Current financial data starts: {current_start}")
        
        # Calculate years gap
        current_dt = datetime.fromisoformat(current_start)
        target_dt = datetime.fromisoformat(target_start)
        years_gap = (current_dt - target_dt).days / 365.25
        
        if years_gap <= 1:
            print(f"  ✅ Already has good coverage ({years_gap:.1f} year gap)")
            return {'status': 'skip', 'reason': 'Already has good coverage'}
        
        print(f"  🎯 Target: Fill {years_gap:.1f} year gap ({target_start} to {current_start})")
        
        # Load different statement types
        statement_types = ['income', 'balance', 'cash_flow']
        company_results = {
            'status': 'success',
            'statement_types_loaded': [],
            'total_records_fetched': 0,
            'total_records_inserted': 0,
            'errors': []
        }
        
        for stmt_type in statement_types:
            print(f"\n  📋 Loading {stmt_type} statements...")
            
            try:
                # Fetch data from FMP
                fmp_data = self.fetch_historical_financial_data(ticker, stmt_type, target_start, current_start)
                
                if not fmp_data:
                    print(f"    ⚠️  No {stmt_type} data available")
                    continue
                
                # Transform data
                transformed_data = self.transform_financial_data_to_schema(ticker, company_id, fmp_data)
                
                # Insert data
                insert_results = self.insert_financial_data(ticker, transformed_data)
                
                if insert_results['status'] == 'success':
                    company_results['statement_types_loaded'].append(stmt_type)
                    company_results['total_records_fetched'] += len(fmp_data)
                    company_results['total_records_inserted'] += insert_results['financial_statements_inserted']
                else:
                    company_results['errors'].extend(insert_results.get('errors', []))
                
                # Rate limiting between statement types
                time.sleep(0.5)
                
            except Exception as e:
                error_msg = f"{stmt_type}: {str(e)}"
                company_results['errors'].append(error_msg)
                print(f"    ❌ Error loading {stmt_type}: {e}")
        
        print(f"\n  ✅ {ticker}: Loaded {len(company_results['statement_types_loaded'])}/3 statement types")
        print(f"     Records: {company_results['total_records_fetched']} fetched, {company_results['total_records_inserted']} inserted")
        
        return company_results
    
    def execute_historical_financials_backfill(self, limit_companies: Optional[int] = None) -> Dict:
        """Execute historical financials backfill for all companies"""
        
        # Analyze gaps
        gaps_analysis = self.analyze_financial_gaps()
        
        print(f"\n🚀 STARTING HISTORICAL FINANCIALS BACKFILL")
        print("="*60)
        print("Loading Income Statements, Balance Sheets, and Cash Flow Statements (2000-2015)")
        
        companies_to_process = list(gaps_analysis['companies'].keys())
        if limit_companies:
            companies_to_process = companies_to_process[:limit_companies]
            print(f"Limited to first {limit_companies} companies for testing")
        
        results = {
            'companies_processed': [],
            'companies_failed': [],
            'companies_skipped': [],
            'total_records_fetched': 0,
            'total_records_inserted': 0,
            'statement_types_summary': {},
            'errors': []
        }
        
        for i, ticker in enumerate(companies_to_process, 1):
            print(f"\n[{i}/{len(companies_to_process)}] Processing {ticker}...")
            
            company_data = gaps_analysis['companies'][ticker]
            
            try:
                company_result = self.load_historical_financials_for_company(ticker, company_data, gaps_analysis['target_start_date'])
                
                if company_result['status'] == 'success':
                    results['companies_processed'].append(ticker)
                    results['total_records_fetched'] += company_result['total_records_fetched']
                    results['total_records_inserted'] += company_result['total_records_inserted']
                    
                    # Track statement types loaded
                    for stmt_type in company_result['statement_types_loaded']:
                        if stmt_type not in results['statement_types_summary']:
                            results['statement_types_summary'][stmt_type] = 0
                        results['statement_types_summary'][stmt_type] += 1
                        
                elif company_result['status'] == 'skip':
                    results['companies_skipped'].append(ticker)
                else:
                    results['companies_failed'].append(ticker)
                    results['errors'].extend(company_result.get('errors', []))
                
                # Rate limiting between companies
                time.sleep(1.0)
                
            except Exception as e:
                results['companies_failed'].append(ticker)
                results['errors'].append(f"{ticker}: {str(e)}")
                print(f"❌ {ticker}: Unexpected error - {e}")
        
        print(f"\n✅ HISTORICAL FINANCIALS BACKFILL COMPLETE")
        print("="*55)
        print(f"Companies processed: {len(results['companies_processed'])}")
        print(f"Companies skipped: {len(results['companies_skipped'])}")
        print(f"Companies failed: {len(results['companies_failed'])}")
        print(f"Total records fetched: {results['total_records_fetched']:,}")
        print(f"Total records inserted: {results['total_records_inserted']:,}")
        
        print(f"\n📊 STATEMENT TYPES LOADED:")
        for stmt_type, count in results['statement_types_summary'].items():
            print(f"  {stmt_type}: {count} companies")
        
        return results

def main():
    """Execute FMP historical financials backfill"""
    
    print("🚀 FMP HISTORICAL FINANCIALS BACKFILL (2000-2015)")
    print("="*70)
    print("Loading Income, Balance Sheet, and Cash Flow data to match 25+ year market coverage")
    
    backfiller = FMPHistoricalFinancialsBackfill()
    
    # Process all companies - fixed schema issues
    print("\nProcessing all companies with corrected schema...")
    results = backfiller.execute_historical_financials_backfill()
    
    if results['companies_processed']:
        print(f"\n🎉 SUCCESS! Loaded historical financials")
        print(f"Companies processed: {len(results['companies_processed'])}")
        print(f"Companies skipped: {len(results['companies_skipped'])}")
        print(f"Total financial records inserted: {results['total_records_inserted']:,}")
        
        print(f"\n📊 STATEMENT TYPES COVERAGE:")
        for stmt_type, count in results['statement_types_summary'].items():
            print(f"  {stmt_type}: {count} companies")
    else:
        print(f"\n⚠️  Loading failed. Check errors:")
        for error in results['errors'][:5]:
            print(f"  • {error}")

if __name__ == "__main__":
    main()