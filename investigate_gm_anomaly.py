#!/usr/bin/env python3
"""
Investigate GM EV/EBITDA Anomaly
Look into the dramatic drop from 8.81 to 2.73 on December 31st, 2024
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import pandas as pd

class GMAnomalyInvestigator:
    def __init__(self):
        self.supabase = get_supabase()
    
    def investigate_gm_data(self):
        """Investigate GM's data around the anomaly"""
        print("🔍 INVESTIGATING GM EV/EBITDA ANOMALY")
        print("=" * 60)
        
        # Get GM's recent analytics data
        print("📊 Fetching GM's recent analytics data...")
        gm_analytics = self.supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, enterprise_value, ltm_ebitda_pit, price_usd, market_cap_usd, shares_outstanding'
        ).eq('ticker', 'GM').gte('date', '2024-12-20').order('date', desc=True).execute()
        
        if gm_analytics.data:
            print(f"✅ Found {len(gm_analytics.data)} records")
            print("\n📈 Recent GM Data:")
            print(f"{'Date':<12} {'EV/EBITDA':<10} {'Enterprise Value':<18} {'LTM EBITDA':<15} {'Price':<8} {'Market Cap':<15}")
            print("-" * 80)
            
            for record in gm_analytics.data:
                ev = record.get('enterprise_value', 'N/A')
                ebitda = record.get('ltm_ebitda_pit', 'N/A')
                price = record.get('price_usd', 'N/A')
                market_cap = record.get('market_cap_usd', 'N/A')
                
                ev_str = str(ev) if ev != 'N/A' else 'N/A'
                ebitda_str = str(ebitda) if ebitda != 'N/A' else 'N/A'
                price_str = f"{price:.2f}" if price != 'N/A' else 'N/A'
                market_cap_str = str(market_cap) if market_cap != 'N/A' else 'N/A'
                
                print(f"{record['date']:<12} {record['ev_ebitda']:<10.2f} {ev_str:<18} {ebitda_str:<15} {price_str:<8} {market_cap_str:<15}")
        
        # Check for other automotive companies with different tickers
        print(f"\n🔍 SEARCHING FOR MORE AUTOMOTIVE PEERS")
        print("-" * 50)
        
        # Try some alternative ticker formats
        alternative_tickers = ['TOYOTA', 'HONDA', 'BMW', 'MERCEDES', 'VOLKSWAGEN', 'STELLANTIS', 'RENAULT', 'PEUGEOT']
        
        for alt_ticker in alternative_tickers:
            # Search in companies table
            company = self.supabase.table('companies').select('ticker, name').ilike('name', f'%{alt_ticker}%').execute()
            if company.data:
                print(f"  Found: {company.data[0]['ticker']} - {company.data[0]['name']}")
                
                # Check if they have analytics
                analytics = self.supabase.table('company_financials_analytics_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', company.data[0]['ticker']).execute()
                
                if analytics.count > 0:
                    print(f"    ✅ Has analytics data: {analytics.count} records")
                else:
                    print(f"    ⚠️ No analytics data")
        
        # Check for companies with "Motor" or "Automotive" in name
        print(f"\n🔍 SEARCHING FOR MOTOR/AUTOMOTIVE COMPANIES")
        print("-" * 50)
        
        motor_companies = self.supabase.table('companies').select('ticker, name').or_('name.ilike.%Motor%,name.ilike.%Automotive%').limit(20).execute()
        
        if motor_companies.data:
            print("Companies with 'Motor' or 'Automotive' in name:")
            for company in motor_companies.data:
                print(f"  {company['ticker']}: {company['name']}")
                
                # Check analytics coverage
                analytics = self.supabase.table('company_financials_analytics_daily').select(
                    'ticker', count='exact'
                ).eq('ticker', company['ticker']).execute()
                
                if analytics.count > 0:
                    print(f"    ✅ Analytics: {analytics.count} records")
                else:
                    print(f"    ⚠️ No analytics")
    
    def check_gm_financials(self):
        """Check GM's underlying financial data"""
        print(f"\n💰 CHECKING GM'S UNDERLYING FINANCIAL DATA")
        print("-" * 50)
        
        # Get GM's company ID
        gm_company = self.supabase.table('companies').select('id, ticker, name').eq('ticker', 'GM').execute()
        
        if gm_company.data:
            company_id = gm_company.data[0]['id']
            print(f"GM Company ID: {company_id}")
            
            # Get recent financial statements
            financials = self.supabase.table('financial_statements').select(
                'statement_type, period_type, period_end, data'
            ).eq('company_id', company_id).order('period_end', desc=True).limit(10).execute()
            
            if financials.data:
                print(f"\nRecent Financial Statements:")
                for record in financials.data:
                    print(f"  {record['statement_type']} ({record['period_type']}) - {record['period_end']}")
                    
                    # Look at key metrics
                    data = record['data']
                    if isinstance(data, dict):
                        revenue = data.get('revenue')
                        ebitda = data.get('ebitda')
                        net_income = data.get('netIncome') or data.get('net_income')
                        
                        if revenue:
                            print(f"    Revenue: {revenue}")
                        if ebitda:
                            print(f"    EBITDA: {ebitda}")
                        if net_income:
                            print(f"    Net Income: {net_income}")
    
    def run_investigation(self):
        """Run the complete investigation"""
        self.investigate_gm_data()
        self.check_gm_financials()
        
        print(f"\n🎉 INVESTIGATION COMPLETED")

if __name__ == "__main__":
    investigator = GMAnomalyInvestigator()
    investigator.run_investigation()
