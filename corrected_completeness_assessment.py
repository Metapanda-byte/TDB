#!/usr/bin/env python3
"""
Corrected Completeness Assessment
Based on deep audit findings - the database is already nearly complete!
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime

def get_corrected_completeness():
    """Get the REAL completeness status based on deep audit findings"""
    print("🎯 CORRECTED COMPLETENESS ASSESSMENT")
    print("=" * 60)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    supabase = get_supabase()
    
    # Get total companies
    companies = supabase.table('companies').select('*', count='exact').execute()
    total_companies = companies.count
    print(f"🏢 Total Companies: {total_companies}")
    print()
    
    # Get daily data coverage (using proper pagination)
    daily_tickers = set()
    offset = 0
    limit = 1000
    
    while True:
        result = supabase.table('market_data_daily').select('ticker').range(offset, offset + limit - 1).execute()
        if not result.data:
            break
        for record in result.data:
            if record.get('ticker'):
                daily_tickers.add(record['ticker'])
        offset += limit
        if len(result.data) < limit:
            break
    
    daily_coverage = len(daily_tickers)
    print(f"📊 Daily Market Data Coverage:")
    print(f"  ✅ Companies WITH daily data: {daily_coverage}")
    print(f"  ❌ Companies MISSING daily data: {total_companies - daily_coverage}")
    print(f"  📊 Coverage: {daily_coverage}/{total_companies} ({daily_coverage/total_companies*100:.1f}%)")
    print()
    
    # Get financial data coverage (using proper pagination)
    financial_companies = set()
    offset = 0
    limit = 1000
    
    while True:
        result = supabase.table('financial_statements').select('company_id').range(offset, offset + limit - 1).execute()
        if not result.data:
            break
        for record in result.data:
            if record.get('company_id'):
                financial_companies.add(record['company_id'])
        offset += limit
        if len(result.data) < limit:
            break
    
    financial_coverage = len(financial_companies)
    print(f"💰 Financial Data Coverage:")
    print(f"  ✅ Companies WITH financials: {financial_coverage}")
    print(f"  ❌ Companies MISSING financials: {total_companies - financial_coverage}")
    print(f"  📊 Coverage: {financial_coverage}/{total_companies} ({financial_coverage/total_companies*100:.1f}%)")
    print()
    
    # Get analytics coverage
    analytics_daily_tickers = set()
    offset = 0
    limit = 1000
    
    while True:
        result = supabase.table('company_financials_analytics_daily').select('ticker').range(offset, offset + limit - 1).execute()
        if not result.data:
            break
        for record in result.data:
            if record.get('ticker'):
                analytics_daily_tickers.add(record['ticker'])
        offset += limit
        if len(result.data) < limit:
            break
    
    analytics_coverage = len(analytics_daily_tickers)
    print(f"📈 Analytics Coverage:")
    print(f"  ✅ Companies WITH analytics: {analytics_coverage}")
    print(f"  ❌ Companies MISSING analytics: {total_companies - analytics_coverage}")
    print(f"  📊 Coverage: {analytics_coverage}/{total_companies} ({analytics_coverage/total_companies*100:.1f}%)")
    print()
    
    # Calculate REAL completeness scores
    print("🎯 REAL COMPLETENESS SCORE CALCULATION")
    print("=" * 50)
    
    # Score 10: Complete (daily + financials + analytics)
    score_10 = len(set(daily_tickers) & set([c['ticker'] for c in companies.data if c['id'] in financial_companies]) & analytics_daily_tickers)
    
    # Score 9: Daily + Financials but no analytics
    score_9 = len(set(daily_tickers) & set([c['ticker'] for c in companies.data if c['id'] in financial_companies])) - score_10
    
    # Score 8: Daily only (no financials, no analytics)
    score_8 = daily_coverage - score_10 - score_9
    
    # Score 0: No data
    score_0 = total_companies - daily_coverage
    
    total_score = (score_10 * 10 + score_9 * 9 + score_8 * 8)
    average_score = total_score / total_companies if total_companies > 0 else 0
    
    print(f"Score 10 (Complete):     {score_10:3} companies")
    print(f"Score 9 (Daily+Fin):    {score_9:3} companies")
    print(f"Score 8 (Daily only):   {score_8:3} companies")
    print(f"Score 0 (No data):      {score_0:3} companies")
    print(f"AVERAGE COMPLETENESS SCORE: {average_score:.2f}/10")
    print()
    
    # Status assessment
    if average_score >= 9.5:
        print("🎉 STATUS: EXCELLENT! Near-maximum completeness achieved!")
    elif average_score >= 9.0:
        print("✅ STATUS: EXCELLENT! Very high completeness achieved!")
    elif average_score >= 8.0:
        print("✅ STATUS: VERY GOOD! High completeness achieved!")
    else:
        print("⚠️ STATUS: More work needed for higher completeness")
    
    print()
    print("💡 KEY INSIGHTS:")
    print(f"• The database is already {average_score:.1f}/10 complete")
    print(f"• {daily_coverage}/{total_companies} companies have daily data")
    print(f"• {financial_coverage}/{total_companies} companies have financials")
    print(f"• {analytics_coverage}/{total_companies} companies have analytics")
    
    if analytics_coverage < total_companies:
        print(f"• Focus on expanding analytics coverage for {total_companies - analytics_coverage} companies")
    
    return {
        'total_companies': total_companies,
        'daily_coverage': daily_coverage,
        'financial_coverage': financial_coverage,
        'analytics_coverage': analytics_coverage,
        'completeness_score': average_score
    }

def main():
    results = get_corrected_completeness()
    
    print(f"\n💾 ASSESSMENT COMPLETED")
    print(f"Real Completeness Score: {results['completeness_score']:.2f}/10")
    print(f"Companies: {results['total_companies']}")
    print(f"Daily Coverage: {results['daily_coverage']}")
    print(f"Financial Coverage: {results['financial_coverage']}")
    print(f"Analytics Coverage: {results['analytics_coverage']}")

if __name__ == "__main__":
    main()
