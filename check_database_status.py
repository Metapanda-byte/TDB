#!/usr/bin/env python3
"""
Database Status Check Script
Checks connection and displays available data in TDB database
"""

import os
from supabase import create_client, Client
import pandas as pd
from datetime import datetime
import json

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

def connect_to_database():
    """Establish connection to Supabase database"""
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("✅ Successfully connected to Supabase database")
        return supabase
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        return None

def check_companies(supabase):
    """Check companies table"""
    print("\n📊 COMPANIES TABLE:")
    print("-" * 50)
    try:
        result = supabase.table('companies').select("*").execute()
        companies = pd.DataFrame(result.data)
        
        if not companies.empty:
            print(f"Total companies: {len(companies)}")
            print("\nCompany List:")
            for _, row in companies.iterrows():
                print(f"  • {row['ticker']}: {row['name']} ({row['sector']})")
        else:
            print("No companies found in database")
        
        return companies
    except Exception as e:
        print(f"Error fetching companies: {e}")
        return pd.DataFrame()

def check_financial_data(supabase):
    """Check financial data availability"""
    print("\n💰 FINANCIAL DATA SUMMARY:")
    print("-" * 50)
    
    # Check financials table
    try:
        # Get count and date range
        result = supabase.rpc('get_financials_summary', {}).execute()
        if result.data:
            print("Financials table statistics:")
            for stat in result.data:
                print(f"  • {stat}")
    except:
        # Alternative approach if RPC doesn't exist
        try:
            result = supabase.table('financials').select("ticker, period_end").execute()
            df = pd.DataFrame(result.data)
            if not df.empty:
                print(f"Total financial records: {len(df)}")
                print(f"Unique companies with financials: {df['ticker'].nunique()}")
                
                # Get date range
                df['period_end'] = pd.to_datetime(df['period_end'])
                print(f"Date range: {df['period_end'].min().date()} to {df['period_end'].max().date()}")
                
                # Records per company
                print("\nRecords per company:")
                company_counts = df['ticker'].value_counts().head(10)
                for ticker, count in company_counts.items():
                    print(f"  • {ticker}: {count} quarters")
        except Exception as e:
            print(f"Error checking financials: {e}")

def check_market_data(supabase):
    """Check market data availability"""
    print("\n📈 MARKET DATA SUMMARY:")
    print("-" * 50)
    
    try:
        result = supabase.table('market_data').select("ticker, date").execute()
        df = pd.DataFrame(result.data)
        
        if not df.empty:
            print(f"Total market data records: {len(df)}")
            print(f"Companies with market data: {df['ticker'].nunique()}")
            
            # Get date range
            df['date'] = pd.to_datetime(df['date'])
            print(f"Date range: {df['date'].min().date()} to {df['date'].max().date()}")
            
            # Recent data check
            latest_dates = df.groupby('ticker')['date'].max().sort_values(ascending=False)
            print("\nLatest market data by company (top 10):")
            for ticker, date in latest_dates.head(10).items():
                days_ago = (datetime.now() - date).days
                print(f"  • {ticker}: {date.date()} ({days_ago} days ago)")
        else:
            print("No market data found")
    except Exception as e:
        print(f"Error checking market data: {e}")

def check_views(supabase):
    """Check materialized views"""
    print("\n🔍 VIEWS AND CALCULATED METRICS:")
    print("-" * 50)
    
    # Check LTM metrics view
    try:
        result = supabase.table('v_ltm_metrics_simple').select("ticker").limit(1).execute()
        if result.data:
            print("✅ v_ltm_metrics_simple view is accessible")
            
            # Get sample metrics
            result = supabase.table('v_ltm_metrics_simple').select("*").limit(5).execute()
            if result.data and len(result.data) > 0:
                print("\nSample metrics available:")
                sample = result.data[0]
                metrics = [k for k in sample.keys() if k not in ['ticker', 'company_name', 'sector']]
                for i in range(0, len(metrics), 3):
                    print(f"  • {', '.join(metrics[i:i+3])}")
        else:
            print("❌ v_ltm_metrics_simple view not accessible")
    except Exception as e:
        print(f"Error checking LTM metrics view: {e}")
    
    # Check financials simple view
    try:
        result = supabase.table('mv_financials_simple').select("ticker").limit(1).execute()
        if result.data:
            print("\n✅ mv_financials_simple view is accessible")
        else:
            print("❌ mv_financials_simple view not accessible")
    except Exception as e:
        print(f"Error checking financials view: {e}")

def check_segment_data(supabase):
    """Check segment data availability"""
    print("\n📊 SEGMENT DATA:")
    print("-" * 50)
    
    try:
        result = supabase.table('segment_data').select("ticker, segment_name").execute()
        df = pd.DataFrame(result.data)
        
        if not df.empty:
            print(f"Total segment records: {len(df)}")
            companies_with_segments = df['ticker'].nunique()
            print(f"Companies with segment data: {companies_with_segments}")
            
            # Show companies with segments
            print("\nCompanies with segment breakdowns:")
            segment_counts = df.groupby('ticker')['segment_name'].nunique().sort_values(ascending=False)
            for ticker, count in segment_counts.head(10).items():
                print(f"  • {ticker}: {count} segments")
        else:
            print("No segment data found")
    except Exception as e:
        print(f"Error checking segment data: {e}")

def check_analyst_estimates(supabase):
    """Check analyst estimates data"""
    print("\n🎯 ANALYST ESTIMATES:")
    print("-" * 50)
    
    try:
        result = supabase.table('analyst_estimates').select("ticker, estimate_date").execute()
        df = pd.DataFrame(result.data)
        
        if not df.empty:
            print(f"Total estimate records: {len(df)}")
            print(f"Companies with estimates: {df['ticker'].nunique()}")
            
            # Get date range
            df['estimate_date'] = pd.to_datetime(df['estimate_date'])
            print(f"Estimate dates: {df['estimate_date'].min().date()} to {df['estimate_date'].max().date()}")
        else:
            print("No analyst estimates found")
    except Exception as e:
        print(f"Error checking analyst estimates: {e}")

def main():
    """Main function to run all checks"""
    print("=" * 60)
    print("TDB DATABASE STATUS CHECK")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Connect to database
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Run all checks
    companies = check_companies(supabase)
    check_financial_data(supabase)
    check_market_data(supabase)
    check_views(supabase)
    check_segment_data(supabase)
    check_analyst_estimates(supabase)
    
    print("\n" + "=" * 60)
    print("DATABASE CHECK COMPLETE")
    print("=" * 60)

if __name__ == "__main__":
    main()