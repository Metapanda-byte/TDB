#!/usr/bin/env python3
"""
Holistic Shares Outstanding Analysis
Check if shares outstanding data is missing across all companies or just specific ones
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import random

class HolisticSharesAnalyzer:
    def __init__(self):
        self.supabase = get_supabase()
    
    def analyze_shares_coverage_global(self):
        """Analyze shares outstanding coverage across all companies"""
        print("🔍 GLOBAL SHARES OUTSTANDING COVERAGE ANALYSIS")
        print("=" * 80)
        
        try:
            # Get total count of companies
            total_companies = self.supabase.table('companies').select('id', count='exact').execute()
            print(f"Total companies in database: {total_companies.count}")
            
            # Get count of companies with any market data
            companies_with_market_data = self.supabase.table('market_data_daily').select(
                'ticker', count='exact'
            ).execute()
            
            # Get unique tickers with market data
            unique_tickers = self.supabase.table('market_data_daily').select('ticker').execute()
            ticker_set = set([r['ticker'] for r in unique_tickers.data])
            print(f"Companies with market data: {len(ticker_set)}")
            
            # Sample some tickers for detailed analysis
            sample_tickers = random.sample(list(ticker_set), min(20, len(ticker_set)))
            print(f"Sample companies for analysis: {sample_tickers}")
            
            # Analyze shares coverage for sample companies
            shares_coverage = {}
            for ticker in sample_tickers:
                # Get total records for this ticker
                total_records = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', ticker).execute()
                
                # Get records with shares data
                records_with_shares = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', ticker).not_.is_('shares_outstanding', 'null').execute()
                
                shares_coverage[ticker] = {
                    'total_records': total_records.count,
                    'with_shares': records_with_shares.count,
                    'missing_shares': total_records.count - records_with_shares.count,
                    'coverage_percent': (records_with_shares.count / total_records.count * 100) if total_records.count > 0 else 0
                }
            
            # Display results
            print(f"\n📊 SHARES COVERAGE BY COMPANY (Sample)")
            print("-" * 80)
            print(f"{'Ticker':<8} {'Total':<8} {'With Shares':<12} {'Missing':<10} {'Coverage':<10}")
            print("-" * 80)
            
            total_coverage = 0
            for ticker, data in shares_coverage.items():
                print(f"{ticker:<8} {data['total_records']:<8} {data['with_shares']:<12} {data['missing_shares']:<10} {data['coverage_percent']:<10.1f}%")
                total_coverage += data['coverage_percent']
            
            avg_coverage = total_coverage / len(shares_coverage) if shares_coverage else 0
            print("-" * 80)
            print(f"Average coverage: {avg_coverage:.1f}%")
            
            # Categorize companies by coverage
            complete_coverage = [t for t, d in shares_coverage.items() if d['coverage_percent'] == 100]
            partial_coverage = [t for t, d in shares_coverage.items() if 0 < d['coverage_percent'] < 100]
            no_coverage = [t for t, d in shares_coverage.items() if d['coverage_percent'] == 0]
            
            print(f"\n📈 COVERAGE CATEGORIES:")
            print(f"  Complete coverage (100%): {len(complete_coverage)} companies")
            print(f"  Partial coverage (1-99%): {len(partial_coverage)} companies")
            print(f"  No coverage (0%): {len(no_coverage)} companies")
            
            if complete_coverage:
                print(f"  Examples of complete coverage: {', '.join(complete_coverage[:5])}")
            if partial_coverage:
                print(f"  Examples of partial coverage: {', '.join(partial_coverage[:5])}")
            if no_coverage:
                print(f"  Examples of no coverage: {', '.join(no_coverage[:5])}")
                
        except Exception as e:
            print(f"❌ Error in global analysis: {e}")
    
    def analyze_market_cap_coverage(self):
        """Analyze market cap coverage across companies"""
        print(f"\n📊 MARKET CAP COVERAGE ANALYSIS")
        print("=" * 80)
        
        try:
            # Use the same sample tickers
            unique_tickers = self.supabase.table('market_data_daily').select('ticker').execute()
            ticker_set = set([r['ticker'] for r in unique_tickers.data])
            sample_tickers = random.sample(list(ticker_set), min(15, len(ticker_set)))
            
            market_cap_coverage = {}
            for ticker in sample_tickers:
                # Get total records for this ticker
                total_records = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', ticker).execute()
                
                # Get records with market cap data
                records_with_cap = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', ticker).not_.is_('market_cap_usd', 'null').execute()
                
                market_cap_coverage[ticker] = {
                    'total_records': total_records.count,
                    'with_market_cap': records_with_cap.count,
                    'missing_market_cap': total_records.count - records_with_cap.count,
                    'coverage_percent': (records_with_cap.count / total_records.count * 100) if total_records.count > 0 else 0
                }
            
            # Display results
            print(f"{'Ticker':<8} {'Total':<8} {'With Cap':<10} {'Missing':<10} {'Coverage':<10}")
            print("-" * 80)
            
            total_cap_coverage = 0
            for ticker, data in market_cap_coverage.items():
                print(f"{ticker:<8} {data['total_records']:<8} {data['with_market_cap']:<10} {data['missing_market_cap']:<10} {data['coverage_percent']:<10.1f}%")
                total_cap_coverage += data['coverage_percent']
            
            avg_cap_coverage = total_cap_coverage / len(market_cap_coverage) if market_cap_coverage else 0
            print("-" * 80)
            print(f"Average market cap coverage: {avg_cap_coverage:.1f}%")
            
        except Exception as e:
            print(f"❌ Error in market cap analysis: {e}")
    
    def check_data_consistency_patterns(self):
        """Check for patterns in data consistency"""
        print(f"\n🔍 DATA CONSISTENCY PATTERN ANALYSIS")
        print("=" * 80)
        
        try:
            # Check if there are any companies with complete data
            print("Looking for companies with complete market data...")
            
            # Find companies that might have shares data
            potential_complete_companies = self.supabase.table('market_data_daily').select(
                'ticker'
            ).not_.is_('shares_outstanding', 'null').limit(10).execute()
            
            if potential_complete_companies.data:
                print(f"✅ Found {len(potential_complete_companies.data)} companies with shares data")
                
                # Examine one in detail
                sample_ticker = potential_complete_companies.data[0]['ticker']
                print(f"\n📊 Detailed analysis of {sample_ticker}:")
                
                # Get sample data
                sample_data = self.supabase.table('market_data_daily').select(
                    'date, close_usd, shares_outstanding, market_cap_usd'
                ).eq('ticker', sample_ticker).not_.is_('shares_outstanding', 'null').limit(5).execute()
                
                if sample_data.data:
                    for record in sample_data.data:
                        price = record.get('close_usd')
                        shares = record.get('shares_outstanding')
                        market_cap = record.get('market_cap_usd')
                        
                        print(f"  {record['date']}:")
                        print(f"    Price: ${price:.2f}")
                        print(f"    Shares: {shares:,.0f}")
                        print(f"    Market Cap: ${market_cap:,.0f}" if market_cap else "    Market Cap: NULL")
                        
                        # Calculate expected market cap
                        if price and shares:
                            expected_cap = price * shares
                            print(f"    Expected Market Cap: ${expected_cap:,.0f}")
                            
                            if market_cap:
                                difference = abs(expected_cap - market_cap)
                                percentage_diff = (difference / market_cap * 100) if market_cap != 0 else 0
                                print(f"    Difference: ${difference:,.0f} ({percentage_diff:.2f}%)")
            else:
                print("❌ No companies found with shares data")
                
                # Check if this is a systemic issue
                print("\n🔍 Checking for systemic data patterns...")
                
                # Look at the market_data_daily table structure
                sample_record = self.supabase.table('market_data_daily').select('*').limit(1).execute()
                if sample_record.data:
                    record = sample_record.data[0]
                    print(f"Table structure: {list(record.keys())}")
                    
                    # Check which fields are populated vs NULL
                    populated_fields = []
                    null_fields = []
                    
                    for field, value in record.items():
                        if value is not None:
                            populated_fields.append(field)
                        else:
                            null_fields.append(field)
                    
                    print(f"Populated fields: {populated_fields}")
                    print(f"NULL fields: {null_fields}")
                    
        except Exception as e:
            print(f"❌ Error in consistency analysis: {e}")
    
    def check_alternative_data_sources(self):
        """Check if shares data exists in other tables"""
        print(f"\n🔍 CHECKING ALTERNATIVE DATA SOURCES")
        print("=" * 80)
        
        try:
            print("Looking for shares data in other tables...")
            
            # Check if shares data might be in financial statements
            print("\n📊 Checking financial statements for shares data...")
            
            # Get a sample company
            sample_company = self.supabase.table('companies').select('id, ticker, name').limit(1).execute()
            
            if sample_company.data:
                company_id = sample_company.data[0]['id']
                ticker = sample_company.data[0]['ticker']
                
                print(f"Examining {ticker} financial statements...")
                
                # Check for shares-related fields in financial statements
                financials = self.supabase.table('financial_statements').select(
                    'statement_type, period_end, data'
                ).eq('company_id', company_id).limit(3).execute()
                
                if financials.data:
                    for record in financials.data:
                        data = record.get('data', {})
                        statement_type = record.get('statement_type')
                        
                        # Look for shares-related fields
                        shares_fields = [k for k in data.keys() if 'share' in k.lower() or 'outstanding' in k.lower()]
                        
                        if shares_fields:
                            print(f"  {statement_type} statement ({record['period_end']}):")
                            for field in shares_fields:
                                value = data.get(field)
                                print(f"    {field}: {value}")
                        else:
                            print(f"  {statement_type} statement ({record['period_end']}): No shares fields found")
                
                # Check if there are other tables that might contain shares data
                print(f"\n🔍 Checking for other potential data sources...")
                
                # Since we can't list all tables, let's check what we know exists
                print("Known tables with potential shares data:")
                print("  - market_data_daily (shares_outstanding: mostly NULL)")
                print("  - financial_statements (some shares fields in JSONB)")
                print("  - company_financials_analytics_daily (shares_outstanding: populated)")
                
                # Check if analytics table has shares data
                analytics_shares = self.supabase.table('company_financials_analytics_daily').select(
                    'ticker, shares_outstanding'
                ).eq('ticker', ticker).not_.is_('shares_outstanding', 'null').limit(1).execute()
                
                if analytics_shares.data:
                    print(f"\n✅ Analytics table has shares data for {ticker}: {analytics_shares.data[0]['shares_outstanding']:,.0f}")
                    print("This suggests the ETL process can access shares data from somewhere!")
                else:
                    print(f"\n❌ Analytics table also missing shares data for {ticker}")
                    
        except Exception as e:
            print(f"❌ Error checking alternative sources: {e}")
    
    def run_holistic_analysis(self):
        """Run the complete holistic analysis"""
        print("🚀 HOLISTIC SHARES OUTSTANDING ANALYSIS")
        print("=" * 80)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        self.analyze_shares_coverage_global()
        self.analyze_market_cap_coverage()
        self.check_data_consistency_patterns()
        self.check_alternative_data_sources()
        
        print(f"\n🎉 HOLISTIC ANALYSIS COMPLETED")
        print("=" * 60)
        print("This analysis will reveal if shares data missing is:")
        print("  1. Systemic across all companies")
        print("  2. Isolated to specific companies")
        print("  3. Available in alternative sources")
        print("  4. A data pipeline issue")

if __name__ == "__main__":
    analyzer = HolisticSharesAnalyzer()
    analyzer.run_holistic_analysis()








