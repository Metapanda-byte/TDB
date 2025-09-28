#!/usr/bin/env python3
"""
Investigate Market Cap Calculation
Figure out how market cap is being calculated when shares data is corrupted
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import json

class MarketCapCalculationInvestigator:
    def __init__(self):
        self.supabase = get_supabase()
    
    def investigate_bby_market_cap_source(self):
        """Investigate how BBY's market cap is calculated"""
        print("🔍 INVESTIGATING BBY MARKET CAP CALCULATION")
        print("=" * 80)
        
        try:
            # Get BBY's market data with shares and market cap
            bby_data = self.supabase.table('market_data_daily').select(
                'date, close_usd, shares_outstanding, market_cap_usd'
            ).eq('ticker', 'BBY').not_.is_('market_cap_usd', 'null').limit(10).execute()
            
            if bby_data.data:
                print("📊 BBY Market Data (with market cap):")
                for record in bby_data.data:
                    price = record.get('close_usd')
                    shares = record.get('shares_outstanding')
                    market_cap = record.get('market_cap_usd')
                    
                    print(f"  {record['date']}:")
                    print(f"    Price: ${price:.2f}")
                    print(f"    Shares: {shares:,.0f}" if shares else "    Shares: NULL")
                    print(f"    Market Cap: ${market_cap:,.0f}")
                    
                    # Calculate expected market cap if we had real shares
                    if price and shares and shares > 0:
                        expected_cap = price * shares
                        print(f"    Expected Market Cap: ${expected_cap:,.0f}")
                    else:
                        print(f"    Cannot calculate expected cap (shares = {shares})")
            
            # Check if there are other sources of shares data
            print(f"\n🔍 CHECKING FOR ALTERNATIVE SHARES DATA SOURCES")
            print("-" * 60)
            
            # Check financial statements for shares data
            bby_company = self.supabase.table('companies').select('id, ticker, name').eq('ticker', 'BBY').execute()
            
            if bby_company.data:
                company_id = bby_company.data[0]['id']
                print(f"BBY Company ID: {company_id}")
                
                # Check financial statements for shares-related fields
                financials = self.supabase.table('financial_statements').select(
                    'statement_type, period_end, data'
                ).eq('company_id', company_id).limit(5).execute()
                
                if financials.data:
                    print(f"\n📊 Financial Statements Analysis:")
                    for record in financials.data:
                        data = record.get('data', {})
                        statement_type = record.get('statement_type')
                        
                        # Look for shares-related fields
                        shares_fields = [k for k in data.keys() if 'share' in k.lower() or 'outstanding' in k.lower()]
                        
                        if shares_fields:
                            print(f"  {statement_type} statement ({record['period_end']}):")
                            for field in shares_fields:
                                value = data.get(field)
                                print(f"    {field}: {value}")
                        else:
                            print(f"  {statement_type} statement ({record['period_end']}): No shares fields")
                
                # Check if there's a separate shares table or view
                print(f"\n🔍 CHECKING FOR SEPARATE SHARES DATA")
                print("-" * 60)
                
                # Check if analytics table has different shares data
                analytics_shares = self.supabase.table('company_financials_analytics_daily').select(
                    'ticker, shares_outstanding, market_cap_usd'
                ).eq('ticker', 'BBY').not_.is_('shares_outstanding', 'null').limit(5).execute()
                
                if analytics_shares.data:
                    print(f"Analytics table shares data:")
                    for record in analytics_shares.data:
                        shares = record.get('shares_outstanding')
                        market_cap = record.get('market_cap_usd')
                        print(f"  Shares: {shares:,.0f}, Market Cap: ${market_cap:,.0f}")
                        
                        # Check if this matches the market data
                        if market_cap:
                            print(f"    Market cap matches: {'Yes' if abs(market_cap - 15933450330.0) < 1000000 else 'No'}")
                else:
                    print("No shares data in analytics table")
                    
        except Exception as e:
            print(f"❌ Error investigating BBY: {e}")
    
    def investigate_etl_data_flow(self):
        """Investigate the ETL data flow to find shares data source"""
        print(f"\n🔍 INVESTIGATING ETL DATA FLOW")
        print("=" * 80)
        
        try:
            # Check if there are any companies with REAL shares data (not 0)
            print("Looking for companies with real shares data...")
            
            # Search for companies with shares > 0
            real_shares_companies = self.supabase.table('market_data_daily').select(
                'ticker, shares_outstanding, market_cap_usd'
            ).gt('shares_outstanding', 0).limit(10).execute()
            
            if real_shares_companies.data:
                print(f"✅ Found {len(real_shares_companies.data)} records with real shares data:")
                for record in real_shares_companies.data:
                    print(f"  {record['ticker']}: Shares={record['shares_outstanding']:,.0f}, Market Cap=${record['market_cap_usd']:,.0f}")
                    
                    # Validate the calculation
                    if record['shares_outstanding'] and record['market_cap_usd']:
                        # Get price for this record
                        price_data = self.supabase.table('market_data_daily').select(
                            'close_usd'
                        ).eq('ticker', record['ticker']).eq('shares_outstanding', record['shares_outstanding']).limit(1).execute()
                        
                        if price_data.data:
                            price = price_data.data[0]['close_usd']
                            expected_cap = price * record['shares_outstanding']
                            difference = abs(expected_cap - record['market_cap_usd'])
                            percentage_diff = (difference / record['market_cap_usd'] * 100) if record['market_cap_usd'] != 0 else 0
                            
                            print(f"    Price: ${price:.2f}, Expected Cap: ${expected_cap:,.0f}, Difference: {percentage_diff:.2f}%")
            else:
                print("❌ No companies found with real shares data (> 0)")
                
                # Check if there are any shares data at all (including 0s)
                any_shares = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).not_.is_('shares_outstanding', 'null').execute()
                
                print(f"Total records with any shares data (including 0s): {any_shares.count}")
                
                # Check for NULL vs 0 pattern
                null_shares = self.supabase.table('market_data_daily').select(
                    'ticker', count='exact'
                ).is_('shares_outstanding', 'null').execute()
                
                print(f"Total records with NULL shares: {null_shares.count}")
                
        except Exception as e:
            print(f"❌ Error investigating ETL flow: {e}")
    
    def check_alternative_data_sources(self):
        """Check for alternative sources of shares data"""
        print(f"\n🔍 CHECKING ALTERNATIVE DATA SOURCES")
        print("=" * 80)
        
        try:
            # Check if there are other tables that might contain shares data
            print("Looking for alternative shares data sources...")
            
            # Check if there's a separate shares table
            print("Checking for shares-specific tables...")
            
            # Since we can't list all tables, let's check what we know exists
            print("Known tables to check:")
            print("  1. market_data_daily (shares_outstanding: mostly 0s)")
            print("  2. company_financials_analytics_daily (shares_outstanding: some data)")
            print("  3. financial_statements (JSONB data with some shares fields)")
            
            # Check if analytics table has shares data that market_data_daily doesn't
            print(f"\n📊 COMPARING SHARES DATA BETWEEN TABLES")
            print("-" * 60)
            
            # Get a sample company
            sample_ticker = 'BBY'
            
            # Check market_data_daily
            market_shares = self.supabase.table('market_data_daily').select(
                'shares_outstanding', count='exact'
            ).eq('ticker', sample_ticker).not_.is_('shares_outstanding', 'null').execute()
            
            market_shares_nonzero = self.supabase.table('market_data_daily').select(
                'shares_outstanding', count='exact'
            ).eq('ticker', sample_ticker).gt('shares_outstanding', 0).execute()
            
            print(f"{sample_ticker} in market_data_daily:")
            print(f"  Records with shares data: {market_shares.count}")
            print(f"  Records with shares > 0: {market_shares_nonzero.count}")
            
            # Check analytics table
            analytics_shares = self.supabase.table('company_financials_analytics_daily').select(
                'shares_outstanding', count='exact'
            ).eq('ticker', sample_ticker).not_.is_('shares_outstanding', 'null').execute()
            
            analytics_shares_nonzero = self.supabase.table('company_financials_analytics_daily').select(
                'shares_outstanding', count='exact'
            ).eq('ticker', sample_ticker).gt('shares_outstanding', 0).execute()
            
            print(f"{sample_ticker} in analytics table:")
            print(f"  Records with shares data: {analytics_shares.count}")
            print(f"  Records with shares > 0: {analytics_shares_nonzero.count}")
            
            # Check if analytics table has different shares values
            if analytics_shares.count > 0:
                analytics_sample = self.supabase.table('company_financials_analytics_daily').select(
                    'date, shares_outstanding, market_cap_usd'
                ).eq('ticker', sample_ticker).not_.is_('shares_outstanding', 'null').limit(3).execute()
                
                print(f"\nAnalytics table shares sample:")
                for record in analytics_sample.data:
                    print(f"  {record['date']}: Shares={record['shares_outstanding']:,.0f}, Market Cap=${record['market_cap_usd']:,.0f}")
                    
        except Exception as e:
            print(f"❌ Error checking alternative sources: {e}")
    
    def investigate_market_cap_calculation_logic(self):
        """Investigate the actual market cap calculation logic"""
        print(f"\n🧮 INVESTIGATING MARKET CAP CALCULATION LOGIC")
        print("=" * 80)
        
        try:
            # Look for patterns in how market cap is calculated
            print("Analyzing market cap calculation patterns...")
            
            # Get companies with market cap data
            companies_with_cap = self.supabase.table('market_data_daily').select(
                'ticker, market_cap_usd'
            ).not_.is_('market_cap_usd', 'null').limit(20).execute()
            
            if companies_with_cap.data:
                print(f"Companies with market cap data:")
                for record in companies_with_cap.data:
                    ticker = record['ticker']
                    market_cap = record['market_cap_usd']
                    
                    # Check if this company has shares data
                    shares_data = self.supabase.table('market_data_daily').select(
                        'shares_outstanding'
                    ).eq('ticker', ticker).not_.is_('shares_outstanding', 'null').limit(1).execute()
                    
                    if shares_data.data:
                        shares = shares_data.data[0]['shares_outstanding']
                        print(f"  {ticker}: Market Cap=${market_cap:,.0f}, Shares={shares:,.0f}")
                        
                        if shares == 0:
                            print(f"    ⚠️ Shares = 0 but market cap exists!")
                        else:
                            print(f"    ✅ Shares > 0, can validate calculation")
                    else:
                        print(f"  {ticker}: Market Cap=${market_cap:,.0f}, No shares data")
            
            # Check if market cap is being calculated from a different source
            print(f"\n🔍 CHECKING FOR MARKET CAP SOURCE")
            print("-" * 60)
            
            # Look for companies where market cap exists but shares don't
            sample_ticker = 'AAPL'
            
            # Check if AAPL has market cap
            aapl_cap = self.supabase.table('market_data_daily').select(
                'date, close_usd, shares_outstanding, market_cap_usd'
            ).eq('ticker', sample_ticker).not_.is_('market_cap_usd', 'null').limit(3).execute()
            
            if aapl_cap.data:
                print(f"{sample_ticker} market cap data:")
                for record in aapl_cap.data:
                    print(f"  {record['date']}: Price=${record['close_usd']:.2f}, Shares={record['shares_outstanding']}, Market Cap=${record['market_cap_usd']:,.0f}")
                    
                    # Check if shares data exists elsewhere
                    if not record['shares_outstanding'] or record['shares_outstanding'] == 0:
                        print(f"    ⚠️ No shares data in market_data_daily")
                        
                        # Check analytics table
                        analytics_shares = self.supabase.table('company_financials_analytics_daily').select(
                            'shares_outstanding'
                        ).eq('ticker', sample_ticker).not_.is_('shares_outstanding', 'null').limit(1).execute()
                        
                        if analytics_shares.data:
                            print(f"    ✅ But shares data exists in analytics table: {analytics_shares.data[0]['shares_outstanding']:,.0f}")
                        else:
                            print(f"    ❌ No shares data in analytics table either")
                            
        except Exception as e:
            print(f"❌ Error investigating calculation logic: {e}")
    
    def run_investigation(self):
        """Run the complete investigation"""
        print("🚀 MARKET CAP CALCULATION INVESTIGATION")
        print("=" * 80)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        self.investigate_bby_market_cap_source()
        self.investigate_etl_data_flow()
        self.check_alternative_data_sources()
        self.investigate_market_cap_calculation_logic()
        
        print(f"\n🎉 INVESTIGATION COMPLETED")
        print("=" * 60)
        print("This investigation will reveal:")
        print("  1. Where the real shares data is coming from")
        print("  2. How market cap is being calculated")
        print("  3. The ETL data flow for shares data")
        print("  4. Why shares data is corrupted in market_data_daily")

if __name__ == "__main__":
        investigator = MarketCapCalculationInvestigator()
        investigator.run_investigation()








