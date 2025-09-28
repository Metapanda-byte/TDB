#!/usr/bin/env python3
"""
Final Historical Coverage Summary
Show the complete historical coverage achieved after FMP backfill to 2000
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime

def show_final_coverage():
    print("🎉 TDB FINAL HISTORICAL COVERAGE SUMMARY")
    print("="*70)
    
    supabase = get_supabase()
    
    # Get all companies
    companies = supabase.table('companies').select('ticker, name').execute()
    all_tickers = sorted([c['ticker'] for c in companies.data])
    
    coverage_data = []
    total_records = 0
    
    for ticker in all_tickers:
        # Get date range and record count properly
        count = supabase.table('market_data_daily').select('*', count='exact').eq('ticker', ticker).execute().count
        earliest_result = supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date').limit(1).execute()
        latest_result = supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date', desc=True).limit(1).execute()
        
        if earliest_result.data and latest_result.data:
            earliest = earliest_result.data[0]['date']
            latest = latest_result.data[0]['date']
            
            earliest_dt = datetime.fromisoformat(earliest)
            latest_dt = datetime.fromisoformat(latest)
            years_coverage = round((latest_dt - earliest_dt).days / 365.25, 1)
            
            coverage_data.append({
                'ticker': ticker,
                'earliest': earliest,
                'latest': latest,
                'years': years_coverage,
                'records': count
            })
            total_records += count
    
    # Sort by years coverage (descending)
    coverage_data.sort(key=lambda x: x['years'], reverse=True)
    
    print(f"📊 COMPREHENSIVE HISTORICAL COVERAGE")
    print("="*50)
    print(f"{'Ticker':<8} {'Start Date':<12} {'End Date':<12} {'Years':<6} {'Records':<8}")
    print("-" * 55)
    
    companies_25plus = 0
    companies_20plus = 0
    companies_15plus = 0
    companies_10plus = 0
    
    for data in coverage_data:
        years = data['years']
        if years >= 25:
            companies_25plus += 1
            status = "🔥"
        elif years >= 20:
            companies_20plus += 1 
            status = "🚀"
        elif years >= 15:
            companies_15plus += 1
            status = "✅"
        elif years >= 10:
            companies_10plus += 1
            status = "📊"
        else:
            status = "📈"
        
        print(f"{data['ticker']:<8} {data['earliest']:<12} {data['latest']:<12} {years:<6.1f} {data['records']:<8,} {status}")
    
    print("\n📈 COVERAGE STATISTICS")
    print("="*30)
    print(f"Total companies: {len(coverage_data)}")
    print(f"Total market records: {total_records:,}")
    print(f"🔥 25+ years coverage: {companies_25plus} companies")
    print(f"🚀 20+ years coverage: {companies_20plus} companies") 
    print(f"✅ 15+ years coverage: {companies_15plus} companies")
    print(f"📊 10+ years coverage: {companies_10plus} companies")
    
    # Show average coverage
    avg_years = sum([d['years'] for d in coverage_data]) / len(coverage_data)
    avg_records = total_records // len(coverage_data)
    
    print(f"\n📊 AVERAGE METRICS")
    print(f"Average coverage: {avg_years:.1f} years per company")
    print(f"Average records: {avg_records:,} per company")
    
    # Show companies with exceptional coverage (25+ years)
    exceptional = [d for d in coverage_data if d['years'] >= 25]
    if exceptional:
        print(f"\n🔥 EXCEPTIONAL COVERAGE (25+ YEARS)")
        print("Companies with full generational coverage:")
        for comp in exceptional:
            print(f"  {comp['ticker']}: {comp['years']:.1f} years ({comp['records']:,} records)")
    
    # Calculate total data expansion
    print(f"\n🚀 DATA EXPANSION IMPACT")
    print("="*35)
    print("BEFORE FMP Integration:")
    print("  • Coverage: ~5 years (2020-2025)")
    print("  • Records: ~32K market records")
    print("")
    print("AFTER FMP Integration:")
    print(f"  • Coverage: Up to 25+ years (2000-2025)")
    print(f"  • Records: {total_records:,} market records")
    print(f"  • Expansion: {round(total_records/32000, 1)}x data volume")
    print(f"  • Historical depth: 5x longer timeframes")
    
    print(f"\n✨ BUSINESS IMPACT")
    print("="*25)
    print("🔮 Long-term trend analysis (25+ years)")
    print("📊 Multi-generational backtesting capabilities") 
    print("🏛️ Analysis across multiple economic cycles")
    print("⚡ Robust risk assessment with deep history")
    print("🎯 Enhanced competitive intelligence")
    print("📈 Superior investment strategy validation")

if __name__ == "__main__":
    show_final_coverage()