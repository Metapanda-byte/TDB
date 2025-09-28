#!/usr/bin/env python3
"""
Quick identification of other potential raw data gaps for FMP loading
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime, timedelta
import json

def check_other_data_gaps():
    print("🔍 COMPREHENSIVE RAW DATA GAP ANALYSIS")
    print("="*60)
    
    supabase = get_supabase()
    
    # Get all companies
    companies = supabase.table('companies').select('*').execute()
    print(f"Total companies: {len(companies.data)}")
    
    print("\n📊 CURRENT DATA COVERAGE")
    print("="*35)
    
    # 1. Company profile completeness
    print("1. Company Profile Data:")
    sample_company = companies.data[0]
    profile_fields = ['name', 'sector', 'industry', 'country', 'exchange', 'currency']
    missing_profile_fields = []
    
    for field in profile_fields:
        if not sample_company.get(field):
            missing_profile_fields.append(field)
    
    print(f"   Sample company fields: {list(sample_company.keys())}")
    if missing_profile_fields:
        print(f"   Missing profile data: {missing_profile_fields}")
    else:
        print("   ✅ Profile data looks complete")
    
    # 2. Financial data completeness and recency
    print("\n2. Financial Statement Data:")
    latest_financials = supabase.table('mv_financials_simple').select('period_end, ticker').order('period_end', desc=True).limit(10).execute()
    
    if latest_financials.data:
        latest_date = latest_financials.data[0]['period_end']
        latest_tickers = [r['ticker'] for r in latest_financials.data[:5]]
        print(f"   Latest financial period: {latest_date}")
        print(f"   Recent tickers: {latest_tickers}")
        
        # Check how recent this is
        latest_dt = datetime.fromisoformat(latest_date)
        months_old = (datetime.now() - latest_dt).days / 30
        print(f"   Age: {months_old:.1f} months old")
        
        if months_old > 6:
            print(f"   ⚠️  Financial data may need updating (Q3/Q4 2024)")
        else:
            print("   ✅ Financial data is recent")
    
    # 3. Market data recency
    print("\n3. Market Data Recency:")
    latest_market = supabase.table('market_data_daily').select('date, ticker').order('date', desc=True).limit(5).execute()
    
    if latest_market.data:
        latest_date = latest_market.data[0]['date']
        days_old = (datetime.now().date() - datetime.fromisoformat(latest_date).date()).days
        print(f"   Latest market data: {latest_date} ({days_old} days old)")
        
        if days_old > 7:
            print(f"   ⚠️  Market data needs updating (current to today)")
        else:
            print("   ✅ Market data is current")
    
    # 4. Missing fundamental ratios
    print("\n4. Fundamental Ratios:")
    # Check if we have pre-calculated ratios from external sources
    try:
        # This table might not exist yet
        ratios = supabase.table('fundamental_ratios').select('*', count='exact').execute()
        print(f"   External ratios: {ratios.count} records")
    except:
        print("   💡 Opportunity: Load FMP fundamental ratios for validation")
    
    # 5. Segment data depth
    print("\n5. Segment Data Analysis:")
    segments = supabase.table('segment_data').select('*', count='exact').execute()
    segment_sample = supabase.table('segment_data').select('segment_type, segment_name').limit(10).execute()
    
    print(f"   Total segment records: {segments.count}")
    if segment_sample.data:
        segment_types = list(set([s['segment_type'] for s in segment_sample.data]))
        print(f"   Segment types: {segment_types}")
        print(f"   Sample segments: {[s['segment_name'] for s in segment_sample.data[:3]]}")
    
    print(f"\n🎯 IDENTIFIED FMP LOADING OPPORTUNITIES")
    print("="*50)
    
    opportunities = []
    
    # Historical market data (confirmed gap)
    opportunities.append({
        'priority': 'HIGH',
        'type': 'Historical Market Data',
        'description': 'Extend history from ~2020 back to 2015',
        'fmp_endpoint': '/historical-price-full/{ticker}',
        'estimated_records': f'{len(companies.data)} companies × ~1,250 days = ~{len(companies.data) * 1250:,} records'
    })
    
    # Recent market data updates
    if 'days_old' in locals() and days_old > 3:
        opportunities.append({
            'priority': 'MEDIUM',
            'type': 'Recent Market Data',
            'description': f'Update market data (gap of {days_old} days)',
            'fmp_endpoint': '/historical-price-full/{ticker}',
            'estimated_records': f'{len(companies.data)} × {days_old} = {len(companies.data) * days_old} records'
        })
    
    # Recent financial statements
    if 'months_old' in locals() and months_old > 4:
        opportunities.append({
            'priority': 'MEDIUM', 
            'type': 'Recent Financial Statements',
            'description': f'Load latest quarters (data is {months_old:.1f} months old)',
            'fmp_endpoint': '/income-statement/{ticker}',
            'estimated_records': f'{len(companies.data)} × 4 quarters = {len(companies.data) * 4} records'
        })
    
    # Fundamental ratios for validation
    opportunities.append({
        'priority': 'LOW',
        'type': 'Fundamental Ratios',
        'description': 'Load FMP ratios to validate our calculations',
        'fmp_endpoint': '/ratios/{ticker}',
        'estimated_records': f'{len(companies.data)} × historical years = ~{len(companies.data) * 5:,} records'
    })
    
    # Company profiles enhancement
    if missing_profile_fields:
        opportunities.append({
            'priority': 'LOW',
            'type': 'Company Profiles',
            'description': f'Enhance company metadata ({len(missing_profile_fields)} missing fields)',
            'fmp_endpoint': '/profile/{ticker}',
            'estimated_records': f'{len(companies.data)} company profiles'
        })
    
    # Display opportunities
    for i, opp in enumerate(opportunities, 1):
        print(f"\n{i}. {opp['type']} ({opp['priority']} Priority)")
        print(f"   {opp['description']}")
        print(f"   FMP Endpoint: {opp['fmp_endpoint']}")
        print(f"   Records: {opp['estimated_records']}")
    
    print(f"\n🚀 RECOMMENDED LOADING ORDER:")
    print("="*35)
    high_priority = [o for o in opportunities if o['priority'] == 'HIGH']
    medium_priority = [o for o in opportunities if o['priority'] == 'MEDIUM']
    
    print("Start with HIGH priority:")
    for opp in high_priority:
        print(f"  1. {opp['type']}")
    
    if medium_priority:
        print("\nThen MEDIUM priority:")
        for opp in medium_priority:
            print(f"  2. {opp['type']}")
    
    print(f"\n💡 NEXT STEPS:")
    print("1. Run: python3 22_fmp_historical_backfill.py (for historical data)")
    print("2. Create recent data update script if needed")
    print("3. Consider fundamental ratios for validation")

if __name__ == "__main__":
    check_other_data_gaps()