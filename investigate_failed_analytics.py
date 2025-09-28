#!/usr/bin/env python3
"""
Investigate Failed Analytics Companies
Analyze the 87 companies that failed to generate analytics
to understand why ETL failed and potentially fix issues
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FailedAnalyticsInvestigator:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_companies_without_analytics(self):
        """Get companies that don't have analytics data"""
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker, name').execute()
        all_companies = {c['ticker']: c for c in companies.data}
        
        # Get companies with analytics
        analytics = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        analytics_tickers = set([r['ticker'] for r in analytics.data if r.get('ticker')])
        
        # Find companies missing analytics
        missing_analytics = [ticker for ticker in all_companies.keys() if ticker not in analytics_tickers]
        
        logger.info(f"Found {len(missing_analytics)} companies without analytics")
        return missing_analytics, all_companies
    
    def investigate_company_data_structure(self, ticker, company_id):
        """Investigate the data structure for a specific company"""
        logger.info(f"🔍 Investigating {ticker}...")
        
        # Get financial statements
        fin_data = self.supabase.table('financial_statements').select('*').eq('company_id', company_id).limit(5).execute()
        
        if not fin_data.data:
            logger.warning(f"  ❌ No financial statements found for {ticker}")
            return "NO_FINANCIAL_DATA"
        
        # Get market data
        market_data = self.supabase.table('market_data_daily').select('*').eq('ticker', ticker).limit(5).execute()
        
        if not market_data.data:
            logger.warning(f"  ❌ No market data found for {ticker}")
            return "NO_MARKET_DATA"
        
        # Analyze financial data structure
        sample_fin = fin_data.data[0]
        data_field = sample_fin.get('data', {})
        
        issues = []
        
        # Check if required fields exist
        required_fields = ['revenue', 'ebitda', 'net_income', 'total_debt', 'cash']
        missing_fields = [field for field in required_fields if field not in data_field]
        
        if missing_fields:
            issues.append(f"Missing fields: {missing_fields}")
        
        # Check data types and values
        for field in required_fields:
            if field in data_field:
                value = data_field[field]
                if value is None:
                    issues.append(f"{field} is None")
                elif isinstance(value, (int, float)) and value == 0:
                    issues.append(f"{field} is zero")
                elif isinstance(value, str):
                    issues.append(f"{field} is string instead of numeric")
        
        # Check statement types
        statement_types = [s.get('statement_type') for s in fin_data.data]
        if 'income_statement' not in statement_types:
            issues.append("Missing income statement")
        if 'balance_sheet' not in statement_types:
            issues.append("Missing balance sheet")
        
        # Check period types
        period_types = [s.get('period_type') for s in fin_data.data]
        if 'annual' not in period_types:
            issues.append("Missing annual periods")
        
        if issues:
            logger.warning(f"  ⚠️ Issues found for {ticker}: {issues}")
            return f"DATA_ISSUES: {', '.join(issues)}"
        else:
            logger.info(f"  ✅ Data structure looks good for {ticker}")
            return "DATA_OK"
    
    def run_investigation(self):
        """Run the full investigation"""
        logger.info("🔍 INVESTIGATING FAILED ANALYTICS COMPANIES")
        logger.info("=" * 60)
        
        missing_tickers, all_companies = self.get_companies_without_analytics()
        
        # Sample investigation of first 20 companies
        sample_size = min(20, len(missing_tickers))
        sample_tickers = missing_tickers[:sample_size]
        
        logger.info(f"Investigating sample of {sample_size} companies...")
        
        results = {}
        for ticker in sample_tickers:
            company_id = all_companies[ticker]['id']
            result = self.investigate_company_data_structure(ticker, company_id)
            results[ticker] = result
        
        # Analyze results
        logger.info("\n📊 INVESTIGATION RESULTS SUMMARY")
        logger.info("=" * 60)
        
        issue_counts = {}
        for ticker, result in results.items():
            if result.startswith("DATA_ISSUES:"):
                issues = result.replace("DATA_ISSUES: ", "")
                for issue in issues.split(", "):
                    issue_counts[issue] = issue_counts.get(issue, 0) + 1
            else:
                issue_counts[result] = issue_counts.get(result, 0) + 1
        
        logger.info("Issue breakdown:")
        for issue, count in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True):
            logger.info(f"  {issue}: {count} companies")
        
        # Show sample of problematic companies
        logger.info(f"\nSample problematic companies:")
        for ticker, result in results.items():
            if result != "DATA_OK":
                logger.info(f"  {ticker}: {result}")
        
        return results, issue_counts

if __name__ == "__main__":
    investigator = FailedAnalyticsInvestigator()
    results, issue_counts = investigator.run_investigation()
