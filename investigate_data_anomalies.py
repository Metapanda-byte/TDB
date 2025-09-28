#!/usr/bin/env python3
"""
Investigate Data Anomalies
Focus on the extreme values and data quality issues discovered in the comprehensive test
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import json

class DataAnomalyInvestigator:
    def __init__(self):
        self.supabase = get_supabase()
    
    def investigate_extreme_ratios(self):
        """Investigate companies with extreme EV/EBITDA and P/S ratios"""
        print("🔍 INVESTIGATING EXTREME FINANCIAL RATIOS")
        print("=" * 60)
        
        # Find companies with extreme EV/EBITDA ratios
        print("\n📊 Companies with Extreme EV/EBITDA Ratios (>1000):")
        extreme_ev_ebitda = self.supabase.table('company_financials_analytics_daily').select(
            'ticker, date, ev_ebitda, enterprise_value, ltm_ebitda_pit'
        ).gt('ev_ebitda', 1000).order('ev_ebitda', desc=True).limit(10).execute()
        
        if extreme_ev_ebitda.data:
            for record in extreme_ev_ebitda.data:
                print(f"  {record['ticker']} ({record['date']}): EV/EBITDA = {record['ev_ebitda']:,.2f}")
                print(f"    Enterprise Value: ${record['enterprise_value']:,.2f}")
                print(f"    LTM EBITDA: ${record['ltm_ebitda_pit']:,.2f}")
                print()
        
        # Find companies with extreme P/S ratios
        print("\n📊 Companies with Extreme Price/Sales Ratios (>1000):")
        extreme_p2s = self.supabase.table('company_financials_analytics_daily').select(
            'ticker, date, price_to_sales, price_usd, ltm_revenue_pit'
        ).gt('price_to_sales', 1000).order('price_to_sales', desc=True).limit(10).execute()
        
        if extreme_p2s.data:
            for record in extreme_p2s.data:
                print(f"  {record['ticker']} ({record['date']}): P/S = {record['price_to_sales']:,.2f}")
                print(f"    Price: ${record['price_usd']:,.2f}")
                print(f"    LTM Revenue: ${record['ltm_revenue_pit']:,.2f}")
                print()
    
    def investigate_missing_price_to_sales(self):
        """Investigate why many companies are missing Price/Sales ratios"""
        print("\n🔍 INVESTIGATING MISSING PRICE/SALES RATIOS")
        print("=" * 60)
        
        # Check a few companies that should have P/S ratios
        test_companies = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
        
        for ticker in test_companies:
            print(f"\n📊 {ticker} Price/Sales Analysis:")
            
            # Get latest analytics
            analytics = self.supabase.table('company_financials_analytics_daily').select(
                'date, price_to_sales, price_usd, ltm_revenue_pit, shares_outstanding'
            ).eq('ticker', ticker).order('date', desc=True).limit(5).execute()
            
            if analytics.data:
                for record in analytics.data:
                    print(f"  {record['date']}:")
                    print(f"    Price: ${record['price_usd']:,.2f}" if record['price_usd'] else "    Price: NULL")
                    print(f"    LTM Revenue: ${record['ltm_revenue_pit']:,.2f}" if record['ltm_revenue_pit'] else "    LTM Revenue: NULL")
                    print(f"    Shares Outstanding: {record['shares_outstanding']:,.0f}" if record['shares_outstanding'] else "    Shares Outstanding: NULL")
                    print(f"    P/S Ratio: {record['price_to_sales']:,.2f}" if record['price_to_sales'] else "    P/S Ratio: NULL")
                    print()
            else:
                print(f"  No analytics data found")
    
    def investigate_financial_data_quality(self):
        """Investigate the quality of underlying financial data"""
        print("\n🔍 INVESTIGATING FINANCIAL DATA QUALITY")
        print("=" * 60)
        
        # Check a company with extreme ratios (FI - Fiserv)
        print("\n💰 FI (Fiserv) Financial Data Investigation:")
        
        # Get company ID
        company = self.supabase.table('companies').select('id, ticker, name').eq('ticker', 'FI').execute()
        if company.data:
            company_id = company.data[0]['id']
            
            # Get financial statements
            financials = self.supabase.table('financial_statements').select(
                'statement_type, period_type, period_end, data'
            ).eq('company_id', company_id).order('period_end', desc=True).limit(10).execute()
            
            if financials.data:
                for record in financials.data:
                    print(f"  {record['statement_type']} ({record['period_type']}) - {record['period_end']}:")
                    
                    # Look at the actual data structure
                    data = record['data']
                    if isinstance(data, dict):
                        # Check for revenue, net income, etc.
                        revenue = data.get('revenue')
                        net_income = data.get('netIncome') or data.get('net_income')
                        ebitda = data.get('ebitda')
                        
                        print(f"    Revenue: {revenue}")
                        print(f"    Net Income: {net_income}")
                        print(f"    EBITDA: {ebitda}")
                        
                        # Check if values are reasonable
                        if revenue and isinstance(revenue, (int, float)):
                            if revenue > 1000000000:  # > $1B
                                print(f"    ⚠️ Revenue seems high: ${revenue:,.0f}")
                        if net_income and isinstance(net_income, (int, float)):
                            if net_income > 1000000000:  # > $1B
                                print(f"    ⚠️ Net Income seems high: ${net_income:,.0f}")
                    print()
    
    def investigate_analytics_calculation_logic(self):
        """Investigate how analytics are being calculated"""
        print("\n🔍 INVESTIGATING ANALYTICS CALCULATION LOGIC")
        print("=" * 60)
        
        # Check the analytics table structure
        print("\n📋 Analytics Table Structure:")
        try:
            # Get sample analytics record
            sample = self.supabase.table('company_financials_analytics_daily').select('*').limit(1).execute()
            if sample.data:
                record = sample.data[0]
                print("  Available columns:")
                for key, value in record.items():
                    if key in ['ev_ebitda', 'pe_ratio', 'price_to_sales', 'enterprise_value', 'ltm_revenue_pit', 'ltm_ebitda_pit', 'ltm_net_income_pit']:
                        print(f"    {key}: {value} (type: {type(value).__name__})")
        except Exception as e:
            print(f"  Error accessing analytics table: {e}")
        
        # Check if there are any calculation functions
        print("\n🔧 Checking for Calculation Functions:")
        try:
            # Try to find any custom functions
            functions_query = """
            SELECT routine_name, routine_type 
            FROM information_schema.routines 
            WHERE routine_schema = 'public' 
            AND routine_name LIKE '%analytics%' OR routine_name LIKE '%calculate%'
            """
            # Since we can't use exec_sql, let's check what we can access directly
            print("  Direct table access available")
        except Exception as e:
            print(f"  Error checking functions: {e}")
    
    def run_investigation(self):
        """Run the complete investigation"""
        print("🚀 DATA ANOMALY INVESTIGATION")
        print("=" * 60)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        self.investigate_extreme_ratios()
        self.investigate_missing_price_to_sales()
        self.investigate_financial_data_quality()
        self.investigate_analytics_calculation_logic()
        
        print("\n🎉 INVESTIGATION COMPLETED")

if __name__ == "__main__":
    investigator = DataAnomalyInvestigator()
    investigator.run_investigation()








