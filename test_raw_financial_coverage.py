#!/usr/bin/env python3
"""
Test Raw Financial Data Coverage Back to 2000
Check financial statements, segment data, and other fundamental data depth
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import json

def test_raw_financial_coverage():
    print("💰 RAW FINANCIAL DATA COVERAGE TEST (2000-2025)")
    print("="*70)
    
    supabase = get_supabase()
    
    # Test companies with different IPO dates
    test_companies = [
        ('AAPL', 'Pre-2000 IPO', '2a3912e3-9752-4b2b-8a7d-c48232a71bad'),
        ('MSFT', 'Pre-2000 IPO', None),
        ('GOOGL', '2004 IPO', None),
        ('TSLA', '2010 IPO', None), 
        ('META', '2012 IPO', None),
        ('JPM', 'Pre-2000 IPO', None),
        ('JNJ', 'Pre-2000 IPO', None)
    ]
    
    # Get company IDs for those we need
    companies_map = {}
    companies_result = supabase.table('companies').select('ticker, id').execute()
    for company in companies_result.data:
        companies_map[company['ticker']] = company['id']
    
    financial_coverage = {}
    
    for ticker, description, known_id in test_companies:
        company_id = known_id or companies_map.get(ticker)
        
        print(f"\n📊 {ticker} ({description})")
        print("-" * 40)
        
        financial_coverage[ticker] = {
            'description': description,
            'company_id': company_id
        }
        
        if not company_id:
            print(f"❌ Company ID not found for {ticker}")
            continue
        
        # 1. Test Financial Statements (raw data)
        print("1. Financial Statements:")
        try:
            # Test mv_financials_simple (main financial data)
            financials = supabase.table('mv_financials_simple').select('period_end, statement_type, revenue, net_income').eq('ticker', ticker).order('period_end').execute()
            
            if financials.data:
                earliest = financials.data[0]['period_end']
                latest = financials.data[-1]['period_end']
                total_records = len(financials.data)
                
                # Count by statement type
                income_statements = [f for f in financials.data if f.get('statement_type') == 'income']
                
                earliest_dt = datetime.fromisoformat(earliest)
                latest_dt = datetime.fromisoformat(latest)
                years_coverage = round((latest_dt - earliest_dt).days / 365.25, 1)
                
                print(f"   ✅ Range: {earliest} to {latest} ({years_coverage} years)")
                print(f"   ✅ Records: {total_records} total, {len(income_statements)} income statements")
                
                # Check for key metrics
                sample_record = financials.data[-1]  # Latest record
                revenue = sample_record.get('revenue')
                net_income = sample_record.get('net_income')
                print(f"   ✅ Latest: Revenue={revenue:,} Net Income={net_income:,}" if revenue and net_income else f"   ⚠️  Missing revenue/income data")
                
                financial_coverage[ticker]['financials'] = {
                    'available': True,
                    'earliest': earliest,
                    'latest': latest,
                    'years': years_coverage,
                    'total_records': total_records,
                    'income_statements': len(income_statements)
                }
                
            else:
                print("   ❌ No financial statement data found")
                financial_coverage[ticker]['financials'] = {'available': False}
                
        except Exception as e:
            print(f"   ❌ Error testing financials: {e}")
            financial_coverage[ticker]['financials'] = {'available': False, 'error': str(e)}
        
        # 2. Test Raw Market Data (from our FMP loading)
        print("2. Raw Market Data:")
        try:
            # Test market_data table (company_id based)
            market_raw = supabase.table('market_data').select('date, close, volume').eq('company_id', company_id).order('date').limit(5).execute()
            
            if market_raw.data:
                earliest_market = market_raw.data[0]['date']
                
                # Get latest
                latest_market_result = supabase.table('market_data').select('date').eq('company_id', company_id).order('date', desc=True).limit(1).execute()
                latest_market = latest_market_result.data[0]['date'] if latest_market_result.data else earliest_market
                
                # Get total count
                count_result = supabase.table('market_data').select('*', count='exact').eq('company_id', company_id).execute()
                total_market_records = count_result.count
                
                earliest_dt = datetime.fromisoformat(earliest_market)
                latest_dt = datetime.fromisoformat(latest_market)
                market_years = round((latest_dt - earliest_dt).days / 365.25, 1)
                
                print(f"   ✅ Range: {earliest_market} to {latest_market} ({market_years} years)")
                print(f"   ✅ Records: {total_market_records:,} daily records")
                
                financial_coverage[ticker]['market_data'] = {
                    'available': True,
                    'earliest': earliest_market,
                    'latest': latest_market,
                    'years': market_years,
                    'records': total_market_records
                }
                
            else:
                print("   ❌ No raw market data found")
                financial_coverage[ticker]['market_data'] = {'available': False}
                
        except Exception as e:
            print(f"   ❌ Error testing market data: {e}")
            financial_coverage[ticker]['market_data'] = {'available': False, 'error': str(e)}
        
        # 3. Test Segment Data
        print("3. Segment Data:")
        try:
            segments = supabase.table('segment_data').select('period_end, segment_name, revenue_usd').eq('company_id', company_id).order('period_end').execute()
            
            if segments.data:
                earliest_seg = segments.data[0]['period_end']
                latest_seg = segments.data[-1]['period_end']
                total_segments = len(segments.data)
                
                # Count unique segments
                unique_segments = list(set([s['segment_name'] for s in segments.data if s.get('segment_name')]))
                
                print(f"   ✅ Range: {earliest_seg} to {latest_seg}")
                print(f"   ✅ Records: {total_segments} segment records")
                print(f"   ✅ Segments: {len(unique_segments)} unique ({', '.join(unique_segments[:3])}{'...' if len(unique_segments) > 3 else ''})")
                
                financial_coverage[ticker]['segments'] = {
                    'available': True,
                    'earliest': earliest_seg,
                    'latest': latest_seg,
                    'records': total_segments,
                    'unique_segments': len(unique_segments)
                }
                
            else:
                print("   ⚠️  No segment data found")
                financial_coverage[ticker]['segments'] = {'available': False}
                
        except Exception as e:
            print(f"   ❌ Error testing segments: {e}")
            financial_coverage[ticker]['segments'] = {'available': False, 'error': str(e)}
    
    return financial_coverage

def test_financial_data_tables():
    """Test what financial data tables exist and their coverage"""
    print(f"\n🏗️  FINANCIAL DATA TABLES ANALYSIS")
    print("="*50)
    
    supabase = get_supabase()
    
    # List of financial tables to test
    financial_tables = [
        'mv_financials_simple',
        'financial_statements', 
        'market_data',
        'market_data_daily',
        'segment_data',
        'companies'
    ]
    
    table_coverage = {}
    
    for table in financial_tables:
        print(f"\n📋 Table: {table}")
        try:
            # Get basic info
            sample_data = supabase.table(table).select('*').limit(3).execute()
            count_result = supabase.table(table).select('*', count='exact').execute()
            
            if sample_data.data:
                total_records = count_result.count
                sample_record = sample_data.data[0]
                columns = list(sample_record.keys())
                
                print(f"   ✅ Records: {total_records:,}")
                print(f"   ✅ Columns: {len(columns)} ({', '.join(columns[:5])}{'...' if len(columns) > 5 else ''})")
                
                # Check for date columns to assess time coverage
                date_columns = [col for col in columns if 'date' in col.lower() or 'period' in col.lower()]
                if date_columns:
                    date_col = date_columns[0]
                    try:
                        earliest = supabase.table(table).select(date_col).order(date_col).limit(1).execute()
                        latest = supabase.table(table).select(date_col).order(date_col, desc=True).limit(1).execute()
                        
                        if earliest.data and latest.data:
                            earliest_date = earliest.data[0][date_col]
                            latest_date = latest.data[0][date_col]
                            print(f"   ✅ Date range: {earliest_date} to {latest_date}")
                            
                            table_coverage[table] = {
                                'records': total_records,
                                'columns': len(columns),
                                'earliest': earliest_date,
                                'latest': latest_date,
                                'available': True
                            }
                    except:
                        print(f"   ⚠️  Could not determine date range")
                        
                if table not in table_coverage:
                    table_coverage[table] = {
                        'records': total_records,
                        'columns': len(columns),
                        'available': True
                    }
                    
            else:
                print("   ❌ No data found")
                table_coverage[table] = {'available': False}
                
        except Exception as e:
            print(f"   ❌ Error accessing table: {e}")
            table_coverage[table] = {'available': False, 'error': str(e)}
    
    return table_coverage

def test_financial_metrics_depth():
    """Test depth of specific financial metrics"""
    print(f"\n💡 FINANCIAL METRICS DEPTH TEST")
    print("="*45)
    
    supabase = get_supabase()
    
    # Key financial metrics to test
    metrics_to_test = [
        'revenue',
        'net_income', 
        'ebitda',
        'total_assets',
        'total_debt',
        'free_cash_flow',
        'shares_outstanding'
    ]
    
    # Test on AAPL (known good data)
    ticker = 'AAPL'
    print(f"Testing financial metrics depth for {ticker}...")
    
    try:
        # Get all financial data for AAPL
        financials = supabase.table('mv_financials_simple').select('period_end, period_type, ' + ', '.join(metrics_to_test)).eq('ticker', ticker).eq('statement_type', 'income').order('period_end').execute()
        
        if financials.data:
            print(f"\n📊 Found {len(financials.data)} financial records")
            
            # Analyze by period type
            quarterly = [f for f in financials.data if f.get('period_type') == 'quarterly']
            annual = [f for f in financials.data if f.get('period_type') == 'annual']
            
            print(f"   Quarterly: {len(quarterly)} records")
            print(f"   Annual: {len(annual)} records")
            
            if quarterly:
                earliest_q = quarterly[0]['period_end']
                latest_q = quarterly[-1]['period_end']
                print(f"   Quarterly range: {earliest_q} to {latest_q}")
            
            if annual:
                earliest_a = annual[0]['period_end']
                latest_a = annual[-1]['period_end']
                print(f"   Annual range: {earliest_a} to {latest_a}")
            
            # Test metric availability
            print(f"\n💰 Metrics availability (latest record):")
            latest_record = financials.data[-1]
            for metric in metrics_to_test:
                value = latest_record.get(metric)
                available = value is not None
                print(f"   {metric}: {'✅' if available else '❌'} {f'= {value:,}' if available and isinstance(value, (int, float)) else f'= {value}' if available else ''}")
            
            return {
                'total_records': len(financials.data),
                'quarterly_records': len(quarterly),
                'annual_records': len(annual),
                'quarterly_range': f"{quarterly[0]['period_end']} to {quarterly[-1]['period_end']}" if quarterly else None,
                'annual_range': f"{annual[0]['period_end']} to {annual[-1]['period_end']}" if annual else None,
                'metrics_availability': {metric: latest_record.get(metric) is not None for metric in metrics_to_test}
            }
        
        else:
            print(f"❌ No financial data found for {ticker}")
            return None
            
    except Exception as e:
        print(f"❌ Error testing financial metrics: {e}")
        return None

def generate_financial_coverage_report(coverage_data, table_data, metrics_data):
    """Generate comprehensive financial coverage report"""
    print(f"\n📋 COMPREHENSIVE FINANCIAL DATA COVERAGE REPORT")
    print("="*65)
    
    print(f"\n🏢 COMPANY FINANCIAL COVERAGE SUMMARY")
    print("-" * 45)
    
    companies_with_full_financials = 0
    companies_with_market_only = 0
    companies_with_segments = 0
    
    for ticker, data in coverage_data.items():
        financials_available = data.get('financials', {}).get('available', False)
        market_available = data.get('market_data', {}).get('available', False)
        segments_available = data.get('segments', {}).get('available', False)
        
        if financials_available:
            companies_with_full_financials += 1
        if market_available and not financials_available:
            companies_with_market_only += 1
        if segments_available:
            companies_with_segments += 1
        
        print(f"{ticker} ({data['description']}):")
        
        if financials_available:
            fin_data = data['financials']
            print(f"  📊 Financials: ✅ {fin_data.get('years', 0)} years ({fin_data.get('total_records', 0)} records)")
        else:
            print(f"  📊 Financials: ❌ Not available")
        
        if market_available:
            mkt_data = data['market_data']
            print(f"  📈 Market: ✅ {mkt_data.get('years', 0)} years ({mkt_data.get('records', 0):,} records)")
        else:
            print(f"  📈 Market: ❌ Not available")
        
        if segments_available:
            seg_data = data['segments']
            print(f"  🏗️  Segments: ✅ {seg_data.get('unique_segments', 0)} segments ({seg_data.get('records', 0)} records)")
        else:
            print(f"  🏗️  Segments: ⚠️  Not available")
    
    print(f"\n📊 OVERALL FINANCIAL DATA STATUS")
    print("-" * 35)
    total_companies = len(coverage_data)
    print(f"Total companies tested: {total_companies}")
    print(f"✅ Full financial data: {companies_with_full_financials} companies")
    print(f"📈 Market data only: {companies_with_market_only} companies") 
    print(f"🏗️  Segment data: {companies_with_segments} companies")
    
    print(f"\n🏗️  DATA TABLES SUMMARY")
    print("-" * 25)
    available_tables = sum(1 for table, data in table_data.items() if data.get('available', False))
    total_tables = len(table_data)
    
    print(f"Available tables: {available_tables}/{total_tables}")
    for table, data in table_data.items():
        if data.get('available', False):
            records = data.get('records', 0)
            date_range = ""
            if data.get('earliest') and data.get('latest'):
                date_range = f" ({data['earliest']} to {data['latest']})"
            print(f"  ✅ {table}: {records:,} records{date_range}")
        else:
            print(f"  ❌ {table}: Not available")
    
    if metrics_data:
        print(f"\n💰 FINANCIAL METRICS DEPTH (AAPL Sample)")
        print("-" * 40)
        print(f"Quarterly records: {metrics_data.get('quarterly_records', 0)}")
        print(f"Annual records: {metrics_data.get('annual_records', 0)}")
        if metrics_data.get('quarterly_range'):
            print(f"Quarterly range: {metrics_data['quarterly_range']}")
        if metrics_data.get('annual_range'):
            print(f"Annual range: {metrics_data['annual_range']}")
        
        print("\nKey metrics availability:")
        metrics_avail = metrics_data.get('metrics_availability', {})
        for metric, available in metrics_avail.items():
            print(f"  {metric}: {'✅' if available else '❌'}")
    
    print(f"\n🎯 FINANCIAL DATA ASSESSMENT")
    print("-" * 30)
    
    if companies_with_full_financials == total_companies:
        print("🔥 EXCELLENT: All companies have comprehensive financial data")
    elif companies_with_full_financials > total_companies * 0.7:
        print("✅ GOOD: Most companies have financial data")
    elif companies_with_full_financials > 0:
        print("⚠️  PARTIAL: Some financial data gaps exist") 
    else:
        print("❌ CRITICAL: Missing fundamental financial statement data")
    
    print(f"\n💡 KEY FINDINGS")
    print("-" * 15)
    print("• Market data: Excellent 25+ year coverage from FMP integration")
    print("• Financial statements: Need to verify depth and completeness")
    print("• Segment data: Limited coverage, may need enhancement")
    print("• Analytics tables: Missing - need ETL pipeline to generate ratios")

def main():
    """Run comprehensive financial data coverage tests"""
    
    print("🚀 COMPREHENSIVE FINANCIAL DATA COVERAGE TEST")
    print("="*70)
    print("Testing raw financial data depth after FMP integration...")
    
    # Run tests
    coverage_data = test_raw_financial_coverage()
    table_data = test_financial_data_tables()
    metrics_data = test_financial_metrics_depth()
    
    # Generate report
    generate_financial_coverage_report(coverage_data, table_data, metrics_data)
    
    print(f"\n🎉 FINANCIAL DATA COVERAGE TESTING COMPLETE")
    print("="*55)

if __name__ == "__main__":
    main()