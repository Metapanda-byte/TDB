#!/usr/bin/env python3
"""
EV Calculation Deep Dive
Trace the data flow from source tables to analytics for Enterprise Value calculations
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import json

class EVCalculationDeepDive:
    def __init__(self):
        self.supabase = get_supabase()
    
    def trace_data_source(self):
        """Trace where EV calculation data should come from"""
        print("🔍 TRACING EV CALCULATION DATA SOURCE")
        print("=" * 80)
        
        # Check 1: What tables exist for EV calculations
        print("\n📋 AVAILABLE TABLES FOR EV CALCULATIONS")
        print("-" * 50)
        
        # Check if we have the analytics table
        try:
            analytics_sample = self.supabase.table('company_financials_analytics_daily').select('*').limit(1).execute()
            if analytics_sample.data:
                print("✅ company_financials_analytics_daily table exists")
                print(f"  Sample record keys: {list(analytics_sample.data[0].keys())}")
                
                # Check what EV-related fields exist
                ev_fields = [k for k in analytics_sample.data[0].keys() if 'enterprise' in k.lower() or 'ev' in k.lower()]
                print(f"  EV-related fields: {ev_fields}")
            else:
                print("❌ No data in analytics table")
        except Exception as e:
            print(f"❌ Error accessing analytics table: {e}")
        
        # Check 2: Market data table for price and market cap
        print(f"\n📈 MARKET DATA TABLE CHECK")
        print("-" * 50)
        
        try:
            market_sample = self.supabase.table('market_data_daily').select('*').eq('ticker', 'GM').limit(1).execute()
            if market_sample.data:
                print("✅ market_data_daily table exists")
                print(f"  Sample record keys: {list(market_sample.data[0].keys())}")
                
                # Check for price and market cap fields
                price_fields = [k for k in market_sample.data[0].keys() if 'price' in k.lower()]
                market_cap_fields = [k for k in market_sample.data[0].keys() if 'market' in k.lower() or 'cap' in k.lower()]
                
                print(f"  Price fields: {price_fields}")
                print(f"  Market cap fields: {market_cap_fields}")
            else:
                print("❌ No market data for GM")
        except Exception as e:
            print(f"❌ Error accessing market data: {e}")
        
        # Check 3: Financial statements for debt and cash
        print(f"\n💰 FINANCIAL STATEMENTS TABLE CHECK")
        print("-" * 50)
        
        try:
            # Get GM's company ID
            gm_company = self.supabase.table('companies').select('id, ticker, name').eq('ticker', 'GM').execute()
            if gm_company.data:
                company_id = gm_company.data[0]['id']
                print(f"GM Company ID: {company_id}")
                
                # Check financial statements
                fin_sample = self.supabase.table('financial_statements').select('*').eq('company_id', company_id).limit(1).execute()
                if fin_sample.data:
                    print("✅ financial_statements table exists")
                    print(f"  Sample record keys: {list(fin_sample.data[0].keys())}")
                    
                    # Check the data structure
                    data = fin_sample.data[0].get('data', {})
                    if isinstance(data, dict):
                        print(f"  Financial data fields: {list(data.keys())}")
                        
                        # Look for debt and cash fields
                        debt_fields = [k for k in data.keys() if 'debt' in k.lower() or 'liability' in k.lower()]
                        cash_fields = [k for k in data.keys() if 'cash' in k.lower()]
                        
                        print(f"  Debt-related fields: {debt_fields}")
                        print(f"  Cash-related fields: {cash_fields}")
                else:
                    print("❌ No financial statements for GM")
            else:
                print("❌ GM company not found")
        except Exception as e:
            print(f"❌ Error accessing financial statements: {e}")
    
    def analyze_ev_calculation_flow(self):
        """Analyze how EV should be calculated and where the breakdown occurs"""
        print(f"\n🧮 EV CALCULATION FLOW ANALYSIS")
        print("=" * 80)
        
        print("\n📊 ENTERPRISE VALUE FORMULA:")
        print("  EV = Market Cap + Total Debt - Cash & Cash Equivalents")
        print("  EV = (Price × Shares Outstanding) + Total Debt - Cash")
        
        # Check 1: Market Cap calculation
        print(f"\n📈 MARKET CAP CALCULATION CHECK")
        print("-" * 50)
        
        try:
            # Get GM's latest market data
            market_data = self.supabase.table('market_data_daily').select(
                'date, close_usd, market_cap_usd, shares_outstanding'
            ).eq('ticker', 'GM').order('date', desc=True).limit(5).execute()
            
            if market_data.data:
                print("Latest GM Market Data:")
                for record in market_data.data:
                    price = record.get('close_usd')
                    market_cap = record.get('market_cap_usd')
                    shares = record.get('shares_outstanding')
                    
                    print(f"  {record['date']}:")
                    print(f"    Price: ${price:.2f}" if price else "    Price: NULL")
                    print(f"    Market Cap: ${market_cap:,.0f}" if market_cap else "    Market Cap: NULL")
                    print(f"    Shares: {shares:,.0f}" if shares else "    Shares: NULL")
                    
                    # Calculate market cap manually if we have price and shares
                    if price and shares:
                        calculated_market_cap = price * shares
                        print(f"    Calculated Market Cap: ${calculated_market_cap:,.0f}")
                        
                        if market_cap:
                            difference = abs(calculated_market_cap - market_cap)
                            percentage_diff = (difference / market_cap) * 100
                            print(f"    Difference: ${difference:,.0f} ({percentage_diff:.2f}%)")
            else:
                print("❌ No market data available")
        except Exception as e:
            print(f"❌ Error checking market cap: {e}")
        
        # Check 2: Debt and Cash data
        print(f"\n💳 DEBT & CASH DATA CHECK")
        print("-" * 50)
        
        try:
            if gm_company.data:
                company_id = gm_company.data[0]['id']
                
                # Get balance sheet data
                balance_sheets = self.supabase.table('financial_statements').select(
                    'period_end, data'
                ).eq('company_id', company_id).eq('statement_type', 'balance').order('period_end', desc=True).limit(5).execute()
                
                if balance_sheets.data:
                    print("Latest Balance Sheet Data:")
                    for record in balance_sheets.data:
                        data = record.get('data', {})
                        print(f"  {record['period_end']}:")
                        
                        # Look for debt and cash
                        total_debt = data.get('totalDebt') or data.get('total_debt') or data.get('debt')
                        cash = data.get('cashAndCashEquivalents') or data.get('cash') or data.get('cash_equivalents')
                        
                        if total_debt:
                            print(f"    Total Debt: ${total_debt:,.0f}")
                        else:
                            print(f"    Total Debt: NULL")
                        
                        if cash:
                            print(f"    Cash: ${cash:,.0f}")
                        else:
                            print(f"    Cash: NULL")
                        
                        # Calculate Net Debt if we have both
                        if total_debt and cash:
                            net_debt = total_debt - cash
                            print(f"    Net Debt: ${net_debt:,.0f}")
                else:
                    print("❌ No balance sheet data available")
        except Exception as e:
            print(f"❌ Error checking debt & cash: {e}")
        
        # Check 3: Analytics table EV calculation
        print(f"\n📊 ANALYTICS TABLE EV CALCULATION CHECK")
        print("-" * 50)
        
        try:
            # Get GM's analytics data
            analytics_data = self.supabase.table('company_financials_analytics_daily').select(
                'date, enterprise_value, ev_ebitda, ltm_ebitda_pit, market_cap_usd'
            ).eq('ticker', 'GM').order('date', desc=True).limit(5).execute()
            
            if analytics_data.data:
                print("Latest Analytics Data:")
                for record in analytics_data.data:
                    ev = record.get('enterprise_value')
                    ev_ebitda = record.get('ev_ebitda')
                    ebitda = record.get('ltm_ebitda_pit')
                    market_cap = record.get('market_cap_usd')
                    
                    print(f"  {record['date']}:")
                    print(f"    Enterprise Value: ${ev:,.0f}" if ev else "    Enterprise Value: NULL")
                    print(f"    EV/EBITDA: {ev_ebitda:.2f}" if ev_ebitda else "    EV/EBITDA: NULL")
                    print(f"    LTM EBITDA: ${ebitda:,.0f}" if ebitda else "    LTM EBITDA: NULL")
                    print(f"    Market Cap: ${market_cap:,.0f}" if market_cap else "    Market Cap: NULL")
                    
                    # Try to calculate EV manually if we have the components
                    if market_cap and ebitda and ev_ebitda:
                        calculated_ev = ev_ebitda * ebitda
                        print(f"    Calculated EV: ${calculated_ev:,.0f}")
                        
                        if ev:
                            difference = abs(calculated_ev - ev)
                            percentage_diff = (difference / ev) * 100 if ev != 0 else 0
                            print(f"    EV Difference: ${difference:,.0f} ({percentage_diff:.2f}%)")
            else:
                print("❌ No analytics data available")
        except Exception as e:
            print(f"❌ Error checking analytics: {e}")
    
    def identify_data_breakdown(self):
        """Identify where the data flow breaks down"""
        print(f"\n🚨 DATA FLOW BREAKDOWN ANALYSIS")
        print("=" * 80)
        
        print("\n🔍 POTENTIAL BREAKDOWN POINTS:")
        print("1. Source Data Missing")
        print("2. ETL Process Failure")
        print("3. Calculation Logic Error")
        print("4. Data Type Mismatch")
        print("5. Missing Dependencies")
        
        # Check 1: Are source fields populated?
        print(f"\n📊 SOURCE DATA AVAILABILITY CHECK")
        print("-" * 50)
        
        try:
            # Check market data completeness
            market_completeness = self.supabase.table('market_data_daily').select(
                'ticker', count='exact'
            ).eq('ticker', 'GM').execute()
            
            market_with_price = self.supabase.table('market_data_daily').select(
                'ticker', count='exact'
            ).eq('ticker', 'GM').not_.is_('close_usd', 'null').execute()
            
            market_with_market_cap = self.supabase.table('market_data_daily').select(
                'ticker', count='exact'
            ).eq('ticker', 'GM').not_.is_('market_cap_usd', 'null').execute()
            
            print(f"Market Data Completeness:")
            print(f"  Total records: {market_completeness.count}")
            print(f"  With price: {market_with_price.count}")
            print(f"  With market cap: {market_with_market_cap.count}")
            
            # Check financial data completeness
            if gm_company.data:
                company_id = gm_company.data[0]['id']
                
                fin_total = self.supabase.table('financial_statements').select(
                    'id', count='exact'
                ).eq('company_id', company_id).execute()
                
                fin_balance = self.supabase.table('financial_statements').select(
                    'id', count='exact'
                ).eq('company_id', company_id).eq('statement_type', 'balance').execute()
                
                print(f"Financial Data Completeness:")
                print(f"  Total statements: {fin_total.count}")
                print(f"  Balance sheets: {fin_balance.count}")
                
        except Exception as e:
            print(f"❌ Error checking data completeness: {e}")
        
        # Check 2: ETL process status
        print(f"\n⚙️ ETL PROCESS STATUS CHECK")
        print("-" * 50)
        
        try:
            # Check if analytics table has recent updates
            analytics_recent = self.supabase.table('company_financials_analytics_daily').select(
                'date'
            ).eq('ticker', 'GM').order('date', desc=True).limit(1).execute()
            
            if analytics_recent.data:
                latest_analytics = analytics_recent.data[0]['date']
                current_date = datetime.now()
                
                if isinstance(latest_analytics, str):
                    latest_analytics = datetime.strptime(latest_analytics, '%Y-%m-%d')
                
                days_since_update = (current_date - latest_analytics).days
                print(f"Latest Analytics Update: {latest_analytics.strftime('%Y-%m-%d')}")
                print(f"Days Since Update: {days_since_update}")
                
                if days_since_update > 30:
                    print("  ⚠️ Analytics table appears stale (>30 days)")
                else:
                    print("  ✅ Analytics table appears current")
            else:
                print("❌ No analytics data found")
                
        except Exception as e:
            print(f"❌ Error checking ETL status: {e}")
    
    def run_deep_dive(self):
        """Run the complete deep dive analysis"""
        print("🚀 EV CALCULATION DEEP DIVE ANALYSIS")
        print("=" * 80)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        self.trace_data_source()
        self.analyze_ev_calculation_flow()
        self.identify_data_breakdown()
        
        print(f"\n🎉 DEEP DIVE ANALYSIS COMPLETED")
        print("=" * 60)
        print("Key Findings:")
        print("  1. Data source identification")
        print("  2. Calculation flow analysis")
        print("  3. Breakdown point identification")
        print("  4. ETL process status")

if __name__ == "__main__":
    analyzer = EVCalculationDeepDive()
    analyzer.run_deep_dive()








