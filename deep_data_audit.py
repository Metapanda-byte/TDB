#!/usr/bin/env python3
"""
Deep Data Audit - Properly handle Supabase pagination
Get accurate counts and understand real data gaps
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DeepDataAuditor:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_all_companies_with_pagination(self):
        """Get all companies using proper pagination"""
        all_companies = []
        offset = 0
        limit = 1000
        
        while True:
            result = self.supabase.table('companies').select('id, ticker, name').range(offset, offset + limit - 1).execute()
            
            if not result.data:
                break
                
            all_companies.extend(result.data)
            offset += limit
            
            if len(result.data) < limit:
                break
        
        logger.info(f"Retrieved {len(all_companies)} companies with pagination")
        return all_companies
    
    def get_all_market_data_companies_with_pagination(self):
        """Get all companies with market data using pagination"""
        market_companies = set()
        offset = 0
        limit = 1000
        
        while True:
            result = self.supabase.table('market_data').select('company_id').range(offset, offset + limit - 1).execute()
            
            if not result.data:
                break
                
            for record in result.data:
                if record.get('company_id'):
                    market_companies.add(record['company_id'])
            
            offset += limit
            
            if len(result.data) < limit:
                break
        
        logger.info(f"Retrieved {len(market_companies)} unique companies with market data")
        return market_companies
    
    def get_all_daily_data_tickers_with_pagination(self):
        """Get all tickers with daily data using pagination"""
        daily_tickers = set()
        offset = 0
        limit = 1000
        
        while True:
            result = self.supabase.table('market_data_daily').select('ticker').range(offset, offset + limit - 1).execute()
            
            if not result.data:
                break
                
            for record in result.data:
                if record.get('ticker'):
                    daily_tickers.add(record['ticker'])
            
            offset += limit
            
            if len(result.data) < limit:
                break
        
        logger.info(f"Retrieved {len(daily_tickers)} unique tickers with daily data")
        return daily_tickers
    
    def get_all_financial_companies_with_pagination(self):
        """Get all companies with financial data using pagination"""
        financial_companies = set()
        offset = 0
        limit = 1000
        
        while True:
            result = self.supabase.table('financial_statements').select('company_id').range(offset, offset + limit - 1).execute()
            
            if not result.data:
                break
                
            for record in result.data:
                if record.get('company_id'):
                    financial_companies.add(record['company_id'])
            
            offset += limit
            
            if len(result.data) < limit:
                break
        
        logger.info(f"Retrieved {len(financial_companies)} unique companies with financial data")
        return financial_companies
    
    def get_all_analytics_tickers_with_pagination(self, table_name):
        """Get all tickers with analytics data using pagination"""
        analytics_tickers = set()
        offset = 0
        limit = 1000
        
        while True:
            result = self.supabase.table(table_name).select('ticker').range(offset, offset + limit - 1).execute()
            
            if not result.data:
                break
                
            for record in result.data:
                if record.get('ticker'):
                    analytics_tickers.add(record['ticker'])
            
            offset += limit
            
            if len(result.data) < limit:
                break
        
        logger.info(f"Retrieved {len(analytics_tickers)} unique tickers from {table_name}")
        return analytics_tickers
    
    def get_company_record_counts_with_pagination(self, company_id):
        """Get accurate record counts for a specific company using pagination"""
        # Market data count
        market_count = 0
        offset = 0
        limit = 1000
        
        while True:
            result = self.supabase.table('market_data').select('id').eq('company_id', company_id).range(offset, offset + limit - 1).execute()
            
            if not result.data:
                break
                
            market_count += len(result.data)
            offset += limit
            
            if len(result.data) < limit:
                break
        
        return market_count
    
    def run_deep_audit(self):
        """Run comprehensive data audit with proper pagination"""
        logger.info("🔍 Starting Deep Data Audit with Proper Pagination")
        logger.info("=" * 70)
        
        # Get all data with proper pagination
        all_companies = self.get_all_companies_with_pagination()
        market_companies = self.get_all_market_data_companies_with_pagination()
        daily_tickers = self.get_all_daily_data_tickers_with_pagination()
        financial_companies = self.get_all_financial_companies_with_pagination()
        
        # Analytics tables
        analytics_daily_tickers = self.get_all_analytics_tickers_with_pagination('company_financials_analytics_daily')
        analytics_weekly_tickers = self.get_all_analytics_tickers_with_pagination('company_financials_analytics_weekly')
        analytics_monthly_tickers = self.get_all_analytics_tickers_with_pagination('company_financials_analytics_monthly')
        
        # Create company lookup
        companies_dict = {c['id']: c for c in all_companies}
        
        # Analyze gaps
        logger.info("\n📊 DATA COVERAGE ANALYSIS")
        logger.info("=" * 50)
        
        # Market data coverage
        market_tickers = [companies_dict.get(cid, {}).get('ticker', 'UNKNOWN') for cid in market_companies if cid in companies_dict]
        missing_market = [c['ticker'] for c in all_companies if c['id'] not in market_companies]
        
        logger.info(f"Market Data Coverage:")
        logger.info(f"  ✅ Companies WITH market data: {len(market_tickers)}")
        logger.info(f"  ❌ Companies MISSING market data: {len(missing_market)}")
        logger.info(f"  📊 Coverage: {len(market_tickers)}/{len(all_companies)} ({len(market_tickers)/len(all_companies)*100:.1f}%)")
        
        # Daily data coverage
        missing_daily = [c['ticker'] for c in all_companies if c['ticker'] not in daily_tickers]
        
        logger.info(f"\nDaily Data Coverage:")
        logger.info(f"  ✅ Companies WITH daily data: {len(daily_tickers)}")
        logger.info(f"  ❌ Companies MISSING daily data: {len(missing_daily)}")
        logger.info(f"  📊 Coverage: {len(daily_tickers)}/{len(all_companies)} ({len(daily_tickers)/len(all_companies)*100:.1f}%)")
        
        # Financial data coverage
        financial_tickers = [companies_dict.get(cid, {}).get('ticker', 'UNKNOWN') for cid in financial_companies if cid in companies_dict]
        missing_financial = [c['ticker'] for c in all_companies if c['id'] not in financial_companies]
        
        logger.info(f"\nFinancial Data Coverage:")
        logger.info(f"  ✅ Companies WITH financials: {len(financial_tickers)}")
        logger.info(f"  ❌ Companies MISSING financials: {len(missing_financial)}")
        logger.info(f"  📊 Coverage: {len(financial_tickers)}/{len(all_companies)} ({len(financial_tickers)/len(all_companies)*100:.1f}%)")
        
        # Analytics coverage
        logger.info(f"\nAnalytics Coverage:")
        logger.info(f"  📈 Daily analytics: {len(analytics_daily_tickers)} companies")
        logger.info(f"  📊 Weekly analytics: {len(analytics_weekly_tickers)} companies")
        logger.info(f"  📉 Monthly analytics: {len(analytics_monthly_tickers)} companies")
        
        # Sample detailed analysis for companies with market data
        logger.info(f"\n🔍 DETAILED ANALYSIS - Companies with Market Data")
        logger.info("=" * 60)
        
        for i, company_id in enumerate(list(market_companies)[:5]):  # First 5 for sample
            if company_id in companies_dict:
                company = companies_dict[company_id]
                market_count = self.get_company_record_counts_with_pagination(company_id)
                daily_count = len([r for r in self.supabase.table('market_data_daily').select('id').eq('ticker', company['ticker']).execute().data])
                
                logger.info(f"{company['ticker']}: Market={market_count:,}, Daily={daily_count:,}")
        
        # Calculate completeness scores
        logger.info(f"\n🎯 COMPLETENESS SCORE CALCULATION")
        logger.info("=" * 50)
        
        # Score 10: Complete (daily + financials)
        score_10 = len(set(daily_tickers) & set([c['ticker'] for c in all_companies if c['id'] in financial_companies]))
        
        # Score 9: Daily only (no financials)
        score_9 = len(daily_tickers) - score_10
        
        # Score 7: Market only (no daily, no financials)
        score_7 = len(market_tickers) - len(daily_tickers)
        
        # Score 5: Financial only (no market, no daily)
        score_5 = len(financial_tickers) - len([c['ticker'] for c in all_companies if c['id'] in market_companies])
        
        # Score 0: No data
        score_0 = len(all_companies) - max(len(market_tickers), len(financial_tickers))
        
        total_score = (score_10 * 10 + score_9 * 9 + score_7 * 7 + score_5 * 5)
        average_score = total_score / len(all_companies) if all_companies else 0
        
        logger.info(f"Score 10 (Complete):     {score_10:3} companies")
        logger.info(f"Score 9 (Daily only):    {score_9:3} companies")
        logger.info(f"Score 7 (Market only):   {score_7:3} companies")
        logger.info(f"Score 5 (Financial only): {score_5:3} companies")
        logger.info(f"Score 0 (No data):       {score_0:3} companies")
        logger.info(f"AVERAGE COMPLETENESS SCORE: {average_score:.2f}/10")
        
        # Recommendations
        logger.info(f"\n💡 RECOMMENDATIONS")
        logger.info("=" * 30)
        
        if score_7 > 0:
            logger.info(f"🔥 PRIORITY 1: Convert {score_7} companies from Score 7 to Score 9")
            logger.info(f"   - Convert raw market_data to daily format")
            logger.info(f"   - This will improve score from {average_score:.2f} to ~9.0+")
        
        if score_9 > 0:
            logger.info(f"📊 PRIORITY 2: Load financials for {score_9} companies from Score 9 to Score 10")
            logger.info(f"   - Integrate with FMP API for real financial data")
            logger.info(f"   - This will achieve maximum completeness")
        
        if score_0 > 0:
            logger.info(f"⚠️ PRIORITY 3: Load market data for {score_0} companies with no data")
            logger.info(f"   - These companies need complete data loading")
        
        return {
            'total_companies': len(all_companies),
            'market_coverage': len(market_tickers),
            'daily_coverage': len(daily_tickers),
            'financial_coverage': len(financial_tickers),
            'completeness_score': average_score,
            'score_breakdown': {
                'score_10': score_10,
                'score_9': score_9,
                'score_7': score_7,
                'score_5': score_5,
                'score_0': score_0
            }
        }

def main():
    auditor = DeepDataAuditor()
    results = auditor.run_deep_audit()
    
    print(f"\n💾 DEEP AUDIT COMPLETED")
    print(f"Completeness Score: {results['completeness_score']:.2f}/10")
    print(f"Companies: {results['total_companies']}")
    print(f"Market Coverage: {results['market_coverage']}")
    print(f"Daily Coverage: {results['daily_coverage']}")
    print(f"Financial Coverage: {results['financial_coverage']}")

if __name__ == "__main__":
    main()
