#!/usr/bin/env python3
"""
ACCURATE DATA AVAILABILITY AUDIT
Based on actual database state rather than assumptions
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime, timedelta
from collections import defaultdict, Counter

def run_accurate_audit():
    """Run accurate data audit based on current database state"""
    
    supabase = get_supabase()
    
    print("🔍 ACCURATE DATA AVAILABILITY AUDIT")
    print("Based on Current Database State")
    print("="*60)
    
    # 1. Get all companies
    print("\n📋 LOADING COMPANIES...")
    companies_result = supabase.table('companies').select('*').execute()
    companies = {c['ticker']: c for c in companies_result.data}
    company_id_to_ticker = {c['id']: c['ticker'] for c in companies_result.data}
    
    print(f"   Total companies in database: {len(companies)}")
    
    # 2. Market data analysis
    print("\n📈 MARKET DATA ANALYSIS...")
    
    # Get all market data tickers with counts
    market_result = supabase.table('market_data_daily').select('ticker, date').execute()
    market_data_by_ticker = defaultdict(list)
    
    for record in market_result.data:
        market_data_by_ticker[record['ticker']].append(record['date'])
    
    market_tickers = set(market_data_by_ticker.keys())
    
    print(f"   Companies with market data: {len(market_tickers)}")
    print(f"   Total market data records: {len(market_result.data):,}")
    
    # Sample of market data coverage
    if market_data_by_ticker:
        sample_ticker = list(market_tickers)[0]
        sample_count = len(market_data_by_ticker[sample_ticker])
        print(f"   Sample ({sample_ticker}): {sample_count} records")
        
        # Date range
        all_dates = [record['date'] for record in market_result.data]
        print(f"   Date range: {min(all_dates)} to {max(all_dates)}")
    
    # 3. Financial data analysis  
    print("\n💰 FINANCIAL DATA ANALYSIS...")
    
    financial_result = supabase.table('financial_statements').select('company_id, period_end').eq('statement_type', 'income').execute()
    financial_data_by_company = defaultdict(list)
    
    for record in financial_result.data:
        financial_data_by_company[record['company_id']].append(record['period_end'])
    
    # Map to tickers
    financial_tickers = set()
    financial_data_by_ticker = {}
    
    for company_id, periods in financial_data_by_company.items():
        if company_id in company_id_to_ticker:
            ticker = company_id_to_ticker[company_id]
            financial_tickers.add(ticker)
            financial_data_by_ticker[ticker] = periods
    
    print(f"   Companies with financial data: {len(financial_tickers)}")
    print(f"   Total financial records: {len(financial_result.data):,}")
    
    # Sample financial coverage
    if financial_data_by_ticker:
        sample_ticker = list(financial_tickers)[0]
        sample_count = len(financial_data_by_ticker[sample_ticker])
        print(f"   Sample ({sample_ticker}): {sample_count} periods")
        
        # Date range
        all_periods = [record['period_end'] for record in financial_result.data]
        print(f"   Period range: {min(all_periods)} to {max(all_periods)}")
    
    # 4. Analytics data analysis
    print("\n🧮 ANALYTICS DATA ANALYSIS...")
    
    analytics_result = supabase.table('company_financials_analytics_daily').select('ticker, date').execute()
    analytics_data_by_ticker = defaultdict(list)
    
    for record in analytics_result.data:
        analytics_data_by_ticker[record['ticker']].append(record['date'])
    
    analytics_tickers = set(analytics_data_by_ticker.keys())
    
    print(f"   Companies with daily analytics: {len(analytics_tickers)}")
    print(f"   Total analytics records: {len(analytics_result.data):,}")
    
    # Sample analytics coverage
    if analytics_data_by_ticker:
        for ticker in list(analytics_tickers):
            count = len(analytics_data_by_ticker[ticker])
            print(f"   {ticker}: {count:,} records")
            if len([t for t in analytics_tickers if len(analytics_data_by_ticker[t]) > 100]) >= 3:
                break
    
    # 5. Data completeness matrix
    print("\n📊 DATA COMPLETENESS ANALYSIS...")
    
    completeness_categories = {
        'complete_pipeline': 0,     # Market + Financial + Analytics
        'analytics_ready': 0,       # Market + Financial (can create analytics)
        'market_only': 0,          # Only market data
        'financial_only': 0,       # Only financial data  
        'analytics_only': 0,       # Only analytics (shouldn't happen)
        'no_data': 0               # No data at all
    }
    
    company_status = {}
    
    for ticker in companies.keys():
        has_market = ticker in market_tickers
        has_financial = ticker in financial_tickers
        has_analytics = ticker in analytics_tickers
        
        company_status[ticker] = {
            'market': has_market,
            'financial': has_financial, 
            'analytics': has_analytics,
            'sector': companies[ticker].get('sector', 'Unknown'),
            'name': companies[ticker].get('name', ticker)
        }
        
        # Categorize
        if has_market and has_financial and has_analytics:
            completeness_categories['complete_pipeline'] += 1
        elif has_market and has_financial:
            completeness_categories['analytics_ready'] += 1
        elif has_market and not has_financial:
            completeness_categories['market_only'] += 1
        elif has_financial and not has_market:
            completeness_categories['financial_only'] += 1
        elif has_analytics and not (has_market and has_financial):
            completeness_categories['analytics_only'] += 1
        else:
            completeness_categories['no_data'] += 1
    
    # Display results
    print("\n🎯 COMPLETENESS SUMMARY:")
    total = len(companies)
    
    for category, count in completeness_categories.items():
        percentage = (count / total) * 100
        status_icon = "✅" if count > 0 else "❌"
        
        category_name = category.replace('_', ' ').title()
        print(f"   {status_icon} {category_name}: {count}/{total} ({percentage:.1f}%)")
    
    # 6. Missing data analysis
    print("\n⚠️  MISSING DATA ANALYSIS:")
    
    missing_market = [t for t in companies.keys() if t not in market_tickers]
    missing_financial = [t for t in companies.keys() if t not in financial_tickers]
    missing_analytics = [t for t in companies.keys() if t not in analytics_tickers]
    
    print(f"   Missing market data: {len(missing_market)} companies")
    if missing_market:
        print(f"      Examples: {', '.join(missing_market[:10])}")
    
    print(f"   Missing financial data: {len(missing_financial)} companies")  
    if missing_financial:
        print(f"      Examples: {', '.join(missing_financial[:10])}")
    
    print(f"   Missing analytics data: {len(missing_analytics)} companies")
    if missing_analytics:
        print(f"      Examples: {', '.join(missing_analytics[:10])}")
    
    # 7. Sector analysis
    print("\n🏢 SECTOR ANALYSIS:")
    
    sector_stats = defaultdict(lambda: {
        'total': 0,
        'market': 0, 
        'financial': 0,
        'analytics': 0,
        'complete': 0
    })
    
    for ticker, status in company_status.items():
        sector = status['sector']
        sector_stats[sector]['total'] += 1
        
        if status['market']:
            sector_stats[sector]['market'] += 1
        if status['financial']:
            sector_stats[sector]['financial'] += 1
        if status['analytics']:
            sector_stats[sector]['analytics'] += 1
        if status['market'] and status['financial'] and status['analytics']:
            sector_stats[sector]['complete'] += 1
    
    print("Sector                     | Total | Market | Financial | Analytics | Complete | Complete %")
    print("-" * 90)
    
    for sector in sorted(sector_stats.keys()):
        stats = sector_stats[sector]
        complete_pct = (stats['complete'] / stats['total'] * 100) if stats['total'] > 0 else 0
        
        print(f"{sector[:25]:<25} | {stats['total']:5} | {stats['market']:6} | {stats['financial']:9} | {stats['analytics']:9} | {stats['complete']:8} | {complete_pct:9.1f}%")
    
    # 8. Recommendations
    print("\n🎯 STRATEGIC RECOMMENDATIONS:")
    
    if completeness_categories['complete_pipeline'] < 400:
        needed = 400 - completeness_categories['complete_pipeline']
        print(f"   1️⃣ PRIORITY: Complete pipeline for {needed} more companies to reach 400 target")
    
    if completeness_categories['analytics_ready'] > completeness_categories['complete_pipeline']:
        can_create = completeness_categories['analytics_ready'] - completeness_categories['complete_pipeline']
        print(f"   2️⃣ QUICK WIN: Run ETL for {can_create} companies that have raw data but missing analytics")
    
    if len(missing_financial) > 100:
        print(f"   3️⃣ DATA SOURCING: Source financial data for {len(missing_financial)} companies")
    
    if len(missing_market) > 100:
        print(f"   4️⃣ MARKET DATA: Source market data for {len(missing_market)} companies")
    
    # 9. Current state assessment
    print("\n🏆 CURRENT STATE ASSESSMENT:")
    
    total_usable = completeness_categories['complete_pipeline'] + completeness_categories['analytics_ready']
    
    if completeness_categories['complete_pipeline'] >= 400:
        print("   ✅ EXCELLENT: 400+ companies with complete data pipeline")
    elif total_usable >= 400:
        print(f"   ✅ GOOD: {total_usable} companies ready for analytics (just need ETL run)")
    elif completeness_categories['complete_pipeline'] >= 200:
        print(f"   ⚠️  MODERATE: {completeness_categories['complete_pipeline']} companies complete, need data sourcing")
    else:
        print(f"   🔴 NEEDS WORK: Only {completeness_categories['complete_pipeline']} companies complete")
    
    return {
        'companies': companies,
        'market_tickers': market_tickers,
        'financial_tickers': financial_tickers,
        'analytics_tickers': analytics_tickers,
        'completeness': completeness_categories,
        'sector_stats': dict(sector_stats)
    }

if __name__ == "__main__":
    results = run_accurate_audit()