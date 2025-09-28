#!/usr/bin/env python3
"""
Comprehensive Data Availability Test
Test data coverage across companies, metrics, and timeframes after FMP integration
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime, timedelta
import json
from typing import Dict, List

def test_data_availability():
    print("🧪 COMPREHENSIVE DATA AVAILABILITY TEST")
    print("="*70)
    
    supabase = get_supabase()
    
    # Test companies - mix of old (25+ years) and newer (IPO after 2000)
    test_companies = [
        'AAPL',   # 25+ years, established
        'MSFT',   # 25+ years, established  
        'GOOGL',  # IPO 2004, ~21 years
        'TSLA',   # IPO 2010, ~15 years
        'META',   # IPO 2012, ~13 years
        'NVDA',   # 25+ years but grew significantly
        'JPM',    # 25+ years, financial sector
        'JNJ',    # 25+ years, healthcare
    ]
    
    # Test timeframes
    timeframes = [
        {'name': '1Y', 'start_date': '2023-08-22', 'table': 'company_financials_analytics_daily'},
        {'name': '5Y', 'start_date': '2019-08-22', 'table': 'company_financials_analytics_weekly'}, 
        {'name': '10Y', 'start_date': '2014-08-22', 'table': 'company_financials_analytics_monthly'},
        {'name': '25Y', 'start_date': '2000-01-01', 'table': 'company_financials_analytics_monthly'}
    ]
    
    # Key metrics to test
    metrics_to_test = {
        'Market Data': ['market_cap', 'price'],
        'Financial Ratios': ['ev_ebitda', 'pe_ratio', 'price_to_book'],
        'Financial Metrics': ['ltm_revenue_pit', 'ltm_ebitda_pit', 'ltm_net_income_pit'],
        'Raw Market Data': ['open_usd', 'high_usd', 'low_usd', 'close_usd', 'volume']
    }
    
    results = {
        'companies_tested': test_companies,
        'timeframes_tested': [tf['name'] for tf in timeframes],
        'availability_matrix': {},
        'coverage_stats': {},
        'issues_found': []
    }
    
    print(f"Testing {len(test_companies)} companies across {len(timeframes)} timeframes")
    print(f"Companies: {', '.join(test_companies)}")
    print(f"Timeframes: {', '.join([tf['name'] for tf in timeframes])}")
    
    # Test each company across timeframes
    for company in test_companies:
        print(f"\n📊 Testing {company}...")
        results['availability_matrix'][company] = {}
        
        for timeframe in timeframes:
            tf_name = timeframe['name']
            start_date = timeframe['start_date']
            table = timeframe['table']
            
            print(f"  {tf_name} timeframe ({start_date} onwards)...")
            
            # Test analytics data availability
            try:
                analytics_data = supabase.table(table).select('date, market_cap, ev_ebitda, pe_ratio, ltm_revenue_pit').eq('ticker', company).gte('date', start_date).order('date').limit(5).execute()
                
                analytics_count = len(analytics_data.data) if analytics_data.data else 0
                analytics_available = analytics_count > 0
                
                # Get date range if data exists
                if analytics_available:
                    earliest_analytics = analytics_data.data[0]['date']
                    # Get latest date from full dataset
                    latest_result = supabase.table(table).select('date').eq('ticker', company).gte('date', start_date).order('date', desc=True).limit(1).execute()
                    latest_analytics = latest_result.data[0]['date'] if latest_result.data else earliest_analytics
                else:
                    earliest_analytics = None
                    latest_analytics = None
                    
            except Exception as e:
                analytics_available = False
                analytics_count = 0
                earliest_analytics = None
                latest_analytics = None
                results['issues_found'].append(f"{company} {tf_name}: Analytics table error - {str(e)}")
            
            # Test raw market data availability  
            try:
                market_data = supabase.table('market_data_daily').select('date, open_usd, close_usd, volume').eq('ticker', company).gte('date', start_date).order('date').limit(5).execute()
                
                market_count = len(market_data.data) if market_data.data else 0
                market_available = market_count > 0
                
                if market_available:
                    earliest_market = market_data.data[0]['date']
                    latest_market_result = supabase.table('market_data_daily').select('date').eq('ticker', company).gte('date', start_date).order('date', desc=True).limit(1).execute()
                    latest_market = latest_market_result.data[0]['date'] if latest_market_result.data else earliest_market
                else:
                    earliest_market = None
                    latest_market = None
                    
            except Exception as e:
                market_available = False 
                market_count = 0
                earliest_market = None
                latest_market = None
                results['issues_found'].append(f"{company} {tf_name}: Market data error - {str(e)}")
            
            # Store results
            results['availability_matrix'][company][tf_name] = {
                'analytics_available': analytics_available,
                'analytics_count_sample': analytics_count,
                'analytics_date_range': f"{earliest_analytics} to {latest_analytics}" if earliest_analytics else None,
                'market_data_available': market_available,
                'market_count_sample': market_count,
                'market_date_range': f"{earliest_market} to {latest_market}" if earliest_market else None,
                'table_used': table
            }
            
            # Status indicator
            if analytics_available and market_available:
                status = "✅"
            elif analytics_available or market_available:
                status = "⚠️"
            else:
                status = "❌"
                
            print(f"    Analytics: {'✅' if analytics_available else '❌'} Market: {'✅' if market_available else '❌'} {status}")
    
    return results

def test_specific_metrics():
    """Test availability of specific financial metrics"""
    print(f"\n🔬 DETAILED METRICS AVAILABILITY TEST")
    print("="*50)
    
    supabase = get_supabase()
    
    # Test key metrics across sample companies
    sample_companies = ['AAPL', 'GOOGL', 'TSLA']
    test_date = '2023-01-01'
    
    metrics_to_check = {
        'Market Metrics': ['market_cap', 'price', 'shares_outstanding'],
        'Valuation Ratios': ['ev_ebitda', 'pe_ratio', 'price_to_book', 'price_to_sales'],
        'Financial Performance': ['ltm_revenue_pit', 'ltm_ebitda_pit', 'ltm_net_income_pit', 'ltm_free_cash_flow_pit'],
        'Market Data': ['open_usd', 'high_usd', 'low_usd', 'close_usd', 'volume']
    }
    
    metrics_results = {}
    
    for company in sample_companies:
        print(f"\n📈 Testing metrics for {company}...")
        metrics_results[company] = {}
        
        for category, metrics in metrics_to_check.items():
            print(f"  {category}:")
            
            if category == 'Market Data':
                # Test raw market data table
                try:
                    data = supabase.table('market_data_daily').select(','.join(metrics)).eq('ticker', company).gte('date', test_date).limit(1).execute()
                    
                    if data.data:
                        sample_record = data.data[0]
                        for metric in metrics:
                            value = sample_record.get(metric)
                            available = value is not None
                            print(f"    {metric}: {'✅' if available else '❌'} {f'= {value}' if available else ''}")
                            
                            metrics_results[company][metric] = {
                                'available': available,
                                'sample_value': value,
                                'category': category
                            }
                    else:
                        print(f"    No market data found for {company}")
                        
                except Exception as e:
                    print(f"    Error testing market data: {e}")
            
            else:
                # Test analytics tables
                try:
                    data = supabase.table('company_financials_analytics_daily').select(','.join(metrics)).eq('ticker', company).gte('date', test_date).limit(1).execute()
                    
                    if data.data:
                        sample_record = data.data[0]
                        for metric in metrics:
                            value = sample_record.get(metric)
                            available = value is not None
                            print(f"    {metric}: {'✅' if available else '❌'} {f'= {value}' if available else ''}")
                            
                            metrics_results[company][metric] = {
                                'available': available,
                                'sample_value': value,
                                'category': category
                            }
                    else:
                        print(f"    No analytics data found for {company}")
                        
                except Exception as e:
                    print(f"    Error testing {category}: {e}")
    
    return metrics_results

def test_historical_depth():
    """Test how deep our historical data goes"""
    print(f"\n🕰️  HISTORICAL DEPTH TEST")
    print("="*40)
    
    supabase = get_supabase()
    
    # Test companies with different IPO dates
    depth_test_companies = [
        ('AAPL', 'Pre-2000 IPO'),
        ('GOOGL', '2004 IPO'), 
        ('TSLA', '2010 IPO'),
        ('META', '2012 IPO')
    ]
    
    depth_results = {}
    
    for ticker, description in depth_test_companies:
        print(f"\n📅 {ticker} ({description}):")
        
        # Test market data depth
        try:
            earliest_market = supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date').limit(1).execute()
            latest_market = supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date', desc=True).limit(1).execute()
            
            if earliest_market.data and latest_market.data:
                start_date = earliest_market.data[0]['date']
                end_date = latest_market.data[0]['date']
                
                start_dt = datetime.fromisoformat(start_date)
                end_dt = datetime.fromisoformat(end_date)
                years_coverage = round((end_dt - start_dt).days / 365.25, 1)
                
                print(f"  Market Data: {start_date} to {end_date} ({years_coverage} years)")
                
                depth_results[ticker] = {
                    'market_start': start_date,
                    'market_end': end_date,
                    'market_years': years_coverage,
                    'description': description
                }
            else:
                print(f"  Market Data: ❌ No data found")
                
        except Exception as e:
            print(f"  Market Data: ❌ Error - {e}")
        
        # Test analytics data depth
        try:
            earliest_analytics = supabase.table('company_financials_analytics_daily').select('date').eq('ticker', ticker).order('date').limit(1).execute()
            latest_analytics = supabase.table('company_financials_analytics_daily').select('date').eq('ticker', ticker).order('date', desc=True).limit(1).execute()
            
            if earliest_analytics.data and latest_analytics.data:
                start_date = earliest_analytics.data[0]['date']
                end_date = latest_analytics.data[0]['date']
                
                start_dt = datetime.fromisoformat(start_date)
                end_dt = datetime.fromisoformat(end_date)
                years_coverage = round((end_dt - start_dt).days / 365.25, 1)
                
                print(f"  Analytics Data: {start_date} to {end_date} ({years_coverage} years)")
                
                if ticker in depth_results:
                    depth_results[ticker].update({
                        'analytics_start': start_date,
                        'analytics_end': end_date, 
                        'analytics_years': years_coverage
                    })
            else:
                print(f"  Analytics Data: ❌ No data found")
                
        except Exception as e:
            print(f"  Analytics Data: ❌ Error - {e}")
    
    return depth_results

def generate_availability_report(availability_results, metrics_results, depth_results):
    """Generate comprehensive availability report"""
    print(f"\n📋 COMPREHENSIVE DATA AVAILABILITY REPORT")
    print("="*60)
    
    # Summary statistics
    total_tests = len(availability_results['companies_tested']) * len(availability_results['timeframes_tested'])
    successful_tests = 0
    partial_tests = 0
    failed_tests = 0
    
    for company, timeframes in availability_results['availability_matrix'].items():
        for tf_name, tf_data in timeframes.items():
            if tf_data['analytics_available'] and tf_data['market_data_available']:
                successful_tests += 1
            elif tf_data['analytics_available'] or tf_data['market_data_available']:
                partial_tests += 1
            else:
                failed_tests += 1
    
    print(f"📊 OVERALL DATA AVAILABILITY")
    print(f"Total tests run: {total_tests}")
    print(f"✅ Fully available: {successful_tests} ({successful_tests/total_tests*100:.1f}%)")
    print(f"⚠️  Partially available: {partial_tests} ({partial_tests/total_tests*100:.1f}%)")
    print(f"❌ Not available: {failed_tests} ({failed_tests/total_tests*100:.1f}%)")
    
    print(f"\n🏢 COMPANY-BY-COMPANY SUMMARY")
    print("-" * 40)
    for company in availability_results['companies_tested']:
        company_data = availability_results['availability_matrix'][company]
        
        available_timeframes = sum(1 for tf in company_data.values() 
                                 if tf['analytics_available'] and tf['market_data_available'])
        total_timeframes = len(company_data)
        
        print(f"{company}: {available_timeframes}/{total_timeframes} timeframes fully available")
        
        # Show specific gaps
        for tf_name, tf_data in company_data.items():
            if not (tf_data['analytics_available'] and tf_data['market_data_available']):
                issues = []
                if not tf_data['analytics_available']:
                    issues.append("No analytics")
                if not tf_data['market_data_available']:
                    issues.append("No market data")
                print(f"  {tf_name}: ⚠️  {', '.join(issues)}")
    
    print(f"\n⏱️  HISTORICAL COVERAGE SUMMARY")
    print("-" * 35)
    for company, data in depth_results.items():
        market_years = data.get('market_years', 0)
        analytics_years = data.get('analytics_years', 0)
        
        print(f"{company} ({data['description']}):")
        print(f"  Market data: {market_years} years")
        print(f"  Analytics data: {analytics_years} years")
    
    if availability_results['issues_found']:
        print(f"\n🚨 ISSUES IDENTIFIED")
        print("-" * 25)
        for issue in availability_results['issues_found'][:10]:  # Show first 10
            print(f"  • {issue}")
        
        if len(availability_results['issues_found']) > 10:
            print(f"  ... and {len(availability_results['issues_found']) - 10} more issues")
    
    print(f"\n✨ DATA QUALITY ASSESSMENT")
    print("-" * 30)
    
    if successful_tests / total_tests > 0.9:
        print("🔥 EXCELLENT: >90% data availability across all tests")
    elif successful_tests / total_tests > 0.7:
        print("✅ GOOD: >70% data availability, minor gaps")
    elif successful_tests / total_tests > 0.5:
        print("⚠️  FAIR: >50% availability, significant gaps exist")
    else:
        print("❌ POOR: <50% availability, major data issues")
    
    print(f"\n🎯 RECOMMENDATIONS")
    print("-" * 20)
    
    if failed_tests > 0:
        print("• Investigate companies/timeframes with no data")
    if partial_tests > 0:
        print("• Address partial availability issues")
    if len(availability_results['issues_found']) > 0:
        print("• Review and fix identified technical issues")
    
    print("• Consider adding more recent financial statement updates")
    print("• Validate point-in-time accuracy for historical ratios")

def main():
    """Run comprehensive data availability tests"""
    
    print("🚀 RUNNING COMPREHENSIVE DATA AVAILABILITY TESTS")
    print("="*70)
    print("Testing data after FMP historical backfill integration...")
    
    # Run all tests
    availability_results = test_data_availability()
    metrics_results = test_specific_metrics()
    depth_results = test_historical_depth()
    
    # Generate comprehensive report
    generate_availability_report(availability_results, metrics_results, depth_results)
    
    print(f"\n🎉 DATA AVAILABILITY TESTING COMPLETE")
    print("="*50)

if __name__ == "__main__":
    main()