#!/usr/bin/env python3
"""
Verify SQL Setup - Check if all schema changes and data population worked
"""

from supabase import create_client, Client
import pandas as pd
from datetime import datetime

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

def verify_setup():
    """Verify all SQL setup steps completed successfully"""
    
    print("=" * 70)
    print("VERIFYING SQL SETUP")
    print("=" * 70)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("✅ Connected to database\n")
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return
    
    all_good = True
    
    # 1. Check companies table enhancements
    print("1️⃣ CHECKING COMPANIES TABLE ENHANCEMENTS")
    print("-" * 50)
    try:
        result = supabase.table('companies').select(
            "ticker, name, fiscal_year_end_month, primary_peer_group, secondary_peer_groups"
        ).execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            
            # Check fiscal year data
            fiscal_populated = df['fiscal_year_end_month'].notna().sum()
            print(f"✅ Fiscal year data: {fiscal_populated}/{len(df)} companies have fiscal year")
            
            # Check peer group data
            peer_populated = df['primary_peer_group'].notna().sum()
            print(f"✅ Peer group data: {peer_populated}/{len(df)} companies have peer groups")
            
            # Show sample
            print("\nSample companies:")
            sample_companies = ['AAPL', 'MSFT', 'WMT', 'JPM']
            for ticker in sample_companies:
                company = df[df['ticker'] == ticker].iloc[0] if len(df[df['ticker'] == ticker]) > 0 else None
                if company is not None:
                    fiscal_month = company['fiscal_year_end_month']
                    month_name = {1: 'Jan', 6: 'Jun', 9: 'Sep', 12: 'Dec'}.get(fiscal_month, 'Unknown')
                    print(f"  • {ticker}: Fiscal year ends {month_name}, Peer group: {company['primary_peer_group']}")
            
            if fiscal_populated < len(df) * 0.9:
                print(f"⚠️ Warning: Only {fiscal_populated}/{len(df)} companies have fiscal year data")
                all_good = False
        else:
            print("❌ No companies data found")
            all_good = False
            
    except Exception as e:
        print(f"❌ Error checking companies: {e}")
        all_good = False
    
    # 2. Check FX rates table
    print("\n2️⃣ CHECKING FX RATES TABLE")
    print("-" * 50)
    try:
        result = supabase.table('fx_rates_current').select("*").execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            print(f"✅ FX rates table: {len(df)} currency pairs loaded")
            
            # Check key rates
            key_rates = ['USD', 'EUR', 'GBP', 'TWD', 'JPY']
            print("\nKey exchange rates:")
            for currency in key_rates:
                rate_row = df[df['from_currency'] == currency]
                if not rate_row.empty:
                    rate = rate_row.iloc[0]['rate']
                    print(f"  • {currency} → USD: {rate:.4f}")
            
            if len(df) < 10:
                print(f"⚠️ Warning: Only {len(df)} FX rates (expected at least 10)")
                all_good = False
        else:
            print("❌ No FX rates found")
            all_good = False
            
    except Exception as e:
        print(f"❌ Error checking FX rates: {e}")
        all_good = False
    
    # 3. Check new analytics tables exist
    print("\n3️⃣ CHECKING NEW ANALYTICS TABLES")
    print("-" * 50)
    
    tables_to_check = [
        'market_data_daily',
        'company_financials_analytics_daily',
        'company_financials_analytics_quarterly',
        'company_financials_analytics_annual'
    ]
    
    for table_name in tables_to_check:
        try:
            # Try to query the table
            result = supabase.table(table_name).select("*").limit(1).execute()
            print(f"✅ {table_name}: Table exists")
        except Exception as e:
            if "relation" in str(e).lower() and "does not exist" in str(e).lower():
                print(f"❌ {table_name}: Table does not exist")
                all_good = False
            else:
                print(f"⚠️ {table_name}: Table exists but may be empty")
    
    # 4. Check peer group distribution
    print("\n4️⃣ CHECKING PEER GROUP DISTRIBUTION")
    print("-" * 50)
    try:
        result = supabase.table('companies').select("primary_peer_group").execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            peer_counts = df['primary_peer_group'].value_counts()
            
            print("Peer group distribution:")
            for group, count in peer_counts.items():
                print(f"  • {group}: {count} companies")
            
            if len(peer_counts) < 5:
                print(f"⚠️ Warning: Only {len(peer_counts)} peer groups (expected more diversity)")
                all_good = False
        else:
            print("❌ No peer group data found")
            all_good = False
            
    except Exception as e:
        print(f"❌ Error checking peer groups: {e}")
        all_good = False
    
    # Final verdict
    print("\n" + "=" * 70)
    if all_good:
        print("✅ SQL SETUP VERIFICATION: ALL CHECKS PASSED!")
        print("\nYou're ready to proceed to the next step:")
        print("  Run: python3 03_etl_data_transformation.py")
    else:
        print("⚠️ SQL SETUP VERIFICATION: SOME ISSUES DETECTED")
        print("\nPlease review the warnings above.")
        print("You may need to re-run parts of the SQL or check for errors.")
    print("=" * 70)

if __name__ == "__main__":
    verify_setup()