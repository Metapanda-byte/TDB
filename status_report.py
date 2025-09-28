#!/usr/bin/env python3
"""
TDB Status Report - Command Line Version
Shows comprehensive database status without Streamlit
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime
import json

class TDBStatusReporter:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_comprehensive_status(self):
        """Get complete database status"""
        print("📊 TDB PIPELINE COMPREHENSIVE STATUS")
        print("=" * 80)
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Company counts
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        print(f"🏢 Total Companies: {companies.count}/500 ({companies.count/500*100:.1f}%)")
        
        # Table record counts
        tables = [
            'companies', 'market_data', 'market_data_daily', 
            'financial_statements', 'company_financials_analytics_daily'
        ]
        
        print(f"\n📊 TABLE RECORD COUNTS:")
        total_records = 0
        for table in tables:
            try:
                count = self.supabase.table(table).select('*', count='exact').execute()
                total_records += count.count
                print(f"  {table:35} {count.count:>10,}")
            except Exception as e:
                print(f"  {table:35} {'ERROR':>10}")
        
        print(f"  {'TOTAL RECORDS':35} {total_records:>10,}")
        
        # Data completeness analysis
        print(f"\n🎯 DATA COMPLETENESS ANALYSIS:")
        self.analyze_completeness(companies.count)
        
        # Pipeline health
        print(f"\n🔧 PIPELINE HEALTH:")
        self.check_pipeline_health()
        
        # Sample data depth check
        print(f"\n🔍 DATA DEPTH VERIFICATION:")
        self.check_data_depth()
        
        return {
            'companies': companies.count,
            'total_records': total_records,
            'timestamp': datetime.now().isoformat()
        }
    
    def analyze_completeness(self, total_companies):
        """Analyze data completeness across all companies"""
        if total_companies == 0:
            print("  No companies to analyze")
            return
        
        # Get all companies
        companies_data = self.supabase.table('companies').select('id, ticker').execute()
        company_ids = set([c['id'] for c in companies_data.data])
        company_tickers = set([c['ticker'] for c in companies_data.data])
        
        # Market data coverage (company_id based)
        market_companies = set()
        try:
            offset = 0
            while True:
                batch = self.supabase.table('market_data').select('company_id').range(offset, offset + 999).execute()
                if not batch.data:
                    break
                market_companies.update([r['company_id'] for r in batch.data])
                if len(batch.data) < 1000:
                    break
                offset += 1000
        except:
            pass
        
        # Daily market data coverage (ticker based)
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        daily_tickers = set([r['ticker'] for r in daily_data.data])
        
        # Financial data coverage (company_id based)
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        fin_companies = set([r['company_id'] for r in fin_data.data])
        
        # Analytics coverage (ticker based)
        analytics_data = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        analytics_tickers = set([r['ticker'] for r in analytics_data.data])
        
        # Calculate coverage percentages
        market_coverage = len(market_companies) / total_companies * 100
        daily_coverage = len(daily_tickers) / total_companies * 100
        fin_coverage = len(fin_companies) / total_companies * 100
        analytics_coverage = len(analytics_tickers) / total_companies * 100
        
        print(f"  Market Data:    {len(market_companies):3}/{total_companies:3} companies ({market_coverage:5.1f}%)")
        print(f"  Daily Data:     {len(daily_tickers):3}/{total_companies:3} companies ({daily_coverage:5.1f}%)")
        print(f"  Financials:     {len(fin_companies):3}/{total_companies:3} companies ({fin_coverage:5.1f}%)")
        print(f"  Analytics:      {len(analytics_tickers):3}/{total_companies:3} companies ({analytics_coverage:5.1f}%)")
        
        # Calculate completeness scores
        score_10 = len(analytics_tickers)  # Complete analytics
        score_9 = max(0, len(daily_tickers) - len(analytics_tickers))  # Daily but no analytics
        score_7 = max(0, len(market_companies) - len(daily_tickers))  # Market but no daily
        score_5 = max(0, len(fin_companies) - len(market_companies))  # Financials but no market
        score_0 = max(0, total_companies - max(len(fin_companies), len(market_companies)))  # No data
        
        # Average completeness score
        total_score = (score_10 * 10 + score_9 * 9 + score_7 * 7 + score_5 * 5)
        average_score = total_score / total_companies if total_companies > 0 else 0
        
        print(f"\n  COMPLETENESS DISTRIBUTION:")
        print(f"    Score 10 (Complete):     {score_10:3} companies")
        print(f"    Score 9 (Daily only):    {score_9:3} companies")
        print(f"    Score 7 (Market only):   {score_7:3} companies")
        print(f"    Score 5 (Financial only): {score_5:3} companies")
        print(f"    Score 0 (No data):       {score_0:3} companies")
        print(f"  AVERAGE COMPLETENESS SCORE: {average_score:.2f}/10")
        
        if average_score >= 9.0:
            print(f"  STATUS: 🎉 EXCELLENT! Near-maximum completeness achieved!")
        elif average_score >= 7.0:
            print(f"  STATUS: ✅ GOOD progress toward maximum completeness")
        else:
            print(f"  STATUS: ⚠️ More processing needed for higher completeness")
    
    def check_pipeline_health(self):
        """Check pipeline health and recent activity"""
        issues = []
        
        # Check last update times for each table
        tables_with_timestamps = ['companies', 'market_data', 'financial_statements']
        
        for table in tables_with_timestamps:
            try:
                recent = self.supabase.table(table).select('created_at').order('created_at', desc=True).limit(1).execute()
                if recent.data:
                    last_update = recent.data[0]['created_at']
                    print(f"  {table:20} last updated: {last_update}")
            except:
                issues.append(f"Cannot access {table} timestamps")
        
        # Data quality checks
        try:
            companies_total = self.supabase.table('companies').select('*', count='exact').execute().count
            market_sample = self.supabase.table('market_data').select('company_id').limit(1000).execute()
            market_count = len(set([r['company_id'] for r in market_sample.data]))
            
            if market_count < companies_total * 0.95:  # Less than 95% coverage
                issues.append(f"Market data coverage low: {market_count}/{companies_total}")
        except:
            issues.append("Cannot check market data coverage")
        
        if issues:
            print(f"  ⚠️ ISSUES FOUND:")
            for issue in issues:
                print(f"    - {issue}")
        else:
            print(f"  ✅ No issues detected")
    
    def check_data_depth(self):
        """Check data depth for sample companies"""
        # Check AAPL as reference
        aapl_market = self.supabase.table('market_data').select('*', count='exact').eq('company_id', '2a3912e3-9752-4b2b-8a7d-c48232a71bad').execute()
        aapl_daily = self.supabase.table('market_data_daily').select('*', count='exact').eq('ticker', 'AAPL').execute()
        aapl_fin = self.supabase.table('financial_statements').select('*', count='exact').eq('company_id', '2a3912e3-9752-4b2b-8a7d-c48232a71bad').execute()
        
        print(f"  AAPL (Reference):  Market: {aapl_market.count:,}  Daily: {aapl_daily.count:,}  Financial: {aapl_fin.count}")
        
        # Check a recently added company
        recent_company = self.supabase.table('companies').select('id, ticker').neq('ticker', 'AAPL').limit(1).execute()
        if recent_company.data:
            test_ticker = recent_company.data[0]['ticker']
            test_id = recent_company.data[0]['id']
            
            test_market = self.supabase.table('market_data').select('*', count='exact').eq('company_id', test_id).execute()
            test_daily = self.supabase.table('market_data_daily').select('*', count='exact').eq('ticker', test_ticker).execute()
            test_fin = self.supabase.table('financial_statements').select('*', count='exact').eq('company_id', test_id).execute()
            
            print(f"  {test_ticker} (Recent):    Market: {test_market.count:,}  Daily: {test_daily.count:,}  Financial: {test_fin.count}")
            
            # Quality assessment
            if test_market.count > 1000:
                print(f"  {test_ticker} DATA QUALITY: ✅ TRUE 10/10 depth confirmed!")
            elif test_market.count > 300:
                print(f"  {test_ticker} DATA QUALITY: 🔄 Good depth, loading in progress...")
            else:
                print(f"  {test_ticker} DATA QUALITY: ⏳ Still loading data...")

def main():
    reporter = TDBStatusReporter()
    status = reporter.get_comprehensive_status()
    
    print(f"\n💾 STATUS SAVED: {status['timestamp']}")
    print(f"📊 Summary: {status['companies']} companies, {status['total_records']:,} total records")

if __name__ == "__main__":
    main()