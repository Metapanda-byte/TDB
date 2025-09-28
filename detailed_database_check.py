#!/usr/bin/env python3
"""
Detailed Database Check - Query actual tables and views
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

def check_ltm_metrics(supabase):
    """Check LTM metrics view with actual data"""
    print("\n📊 LTM METRICS (Last Twelve Months):")
    print("-" * 60)
    
    try:
        # Get sample of LTM metrics
        result = supabase.table('v_ltm_metrics_simple').select("*").limit(10).execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            print(f"✅ Found {len(df)} companies with LTM metrics")
            
            # Display key metrics for each company
            for _, row in df.iterrows():
                print(f"\n{row['ticker']} - {row['name']}:")
                print(f"  • Price: ${row.get('price', 'N/A')}")
                print(f"  • Market Cap: ${row.get('mkt_cap', 0)/1e9:.1f}B" if row.get('mkt_cap') else "  • Market Cap: N/A")
                print(f"  • LTM Revenue: ${row.get('ltm_revenue', 0)/1e9:.1f}B" if row.get('ltm_revenue') else "  • LTM Revenue: N/A")
                print(f"  • LTM EBITDA: ${row.get('ltm_ebitda', 0)/1e9:.1f}B" if row.get('ltm_ebitda') else "  • LTM EBITDA: N/A")
                print(f"  • P/E Ratio: {row.get('pe_ratio_ltm', 'N/A'):.1f}" if row.get('pe_ratio_ltm') else "  • P/E Ratio: N/A")
                print(f"  • EBITDA Margin: {row.get('ebitda_margin_ltm', 0)*100:.1f}%" if row.get('ebitda_margin_ltm') else "  • EBITDA Margin: N/A")
        else:
            print("❌ No LTM metrics found")
            
    except Exception as e:
        print(f"Error fetching LTM metrics: {e}")

def check_financial_statements(supabase):
    """Check financial statements data"""
    print("\n💰 FINANCIAL STATEMENTS:")
    print("-" * 60)
    
    try:
        # Get recent financial statements
        result = supabase.table('financial_statements').select("ticker, period_end, revenue, net_income, ebitda").order('period_end', desc=True).limit(20).execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            print(f"✅ Found {len(df)} recent financial statement records")
            
            # Group by ticker and show latest
            latest_by_ticker = df.groupby('ticker').first()
            print("\nLatest financial data by company:")
            for ticker, row in latest_by_ticker.iterrows():
                print(f"\n{ticker} (Period: {row['period_end']}):")
                print(f"  • Revenue: ${row.get('revenue', 0)/1e9:.1f}B" if row.get('revenue') else "  • Revenue: N/A")
                print(f"  • Net Income: ${row.get('net_income', 0)/1e9:.1f}B" if row.get('net_income') else "  • Net Income: N/A")
                print(f"  • EBITDA: ${row.get('ebitda', 0)/1e9:.1f}B" if row.get('ebitda') else "  • EBITDA: N/A")
        else:
            print("❌ No financial statements found")
            
    except Exception as e:
        print(f"Error fetching financial statements: {e}")

def check_materialized_view(supabase):
    """Check materialized view for simplified financials"""
    print("\n📈 MATERIALIZED VIEW (mv_financials_simple):")
    print("-" * 60)
    
    try:
        # Get sample data
        result = supabase.table('mv_financials_simple').select("ticker, period_end, revenue, ebitda, net_income").order('period_end', desc=True).limit(10).execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            print(f"✅ Materialized view accessible with {len(df)} sample records")
            
            # Show date range
            df['period_end'] = pd.to_datetime(df['period_end'])
            print(f"Sample date range: {df['period_end'].min().date()} to {df['period_end'].max().date()}")
            
            # Show companies in sample
            companies = df['ticker'].unique()
            print(f"Companies in sample: {', '.join(companies)}")
        else:
            print("❌ No data in materialized view")
            
    except Exception as e:
        print(f"Error fetching from materialized view: {e}")

def check_data_quality(supabase):
    """Check data quality and completeness"""
    print("\n✅ DATA QUALITY CHECK:")
    print("-" * 60)
    
    try:
        # Check for companies with complete LTM data
        result = supabase.table('v_ltm_metrics_simple').select("ticker, quarters_count, latest_period").execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            
            # Companies with full 4 quarters
            full_data = df[df['quarters_count'] == 4]
            partial_data = df[df['quarters_count'] < 4]
            
            print(f"Companies with complete LTM data (4 quarters): {len(full_data)}")
            print(f"Companies with partial data: {len(partial_data)}")
            
            if not partial_data.empty:
                print("\nCompanies with incomplete quarters:")
                for _, row in partial_data.iterrows():
                    print(f"  • {row['ticker']}: {row['quarters_count']} quarters")
            
            # Check data recency
            df['latest_period'] = pd.to_datetime(df['latest_period'])
            latest_date = df['latest_period'].max()
            print(f"\nMost recent data: {latest_date.date()}")
            
            # Companies with stale data (>6 months old)
            six_months_ago = datetime.now() - pd.Timedelta(days=180)
            stale_data = df[df['latest_period'] < six_months_ago]
            
            if not stale_data.empty:
                print(f"\n⚠️ Companies with data older than 6 months: {len(stale_data)}")
                for _, row in stale_data.iterrows():
                    days_old = (datetime.now() - row['latest_period']).days
                    print(f"  • {row['ticker']}: {row['latest_period'].date()} ({days_old} days old)")
            else:
                print("\n✅ All companies have recent data (within 6 months)")
                
        else:
            print("❌ Could not check data quality")
            
    except Exception as e:
        print(f"Error checking data quality: {e}")

def check_available_metrics(supabase):
    """List all available metrics in the LTM view"""
    print("\n📋 AVAILABLE METRICS IN DATABASE:")
    print("-" * 60)
    
    try:
        # Get one record to see all columns
        result = supabase.table('v_ltm_metrics_simple').select("*").limit(1).execute()
        
        if result.data and len(result.data) > 0:
            columns = list(result.data[0].keys())
            
            # Categorize metrics
            identifiers = ['ticker', 'company_id', 'name', 'sector', 'reporting_currency']
            price_metrics = [c for c in columns if 'price' in c.lower() or 'mkt_cap' in c or 'vol' in c]
            financial_metrics = [c for c in columns if 'ltm_' in c or 'margin' in c or 'ratio' in c]
            meta_info = [c for c in columns if c not in identifiers + price_metrics + financial_metrics]
            
            print("Identifiers:")
            for col in identifiers:
                if col in columns:
                    print(f"  • {col}")
            
            print("\nPrice & Market Metrics:")
            for col in price_metrics:
                print(f"  • {col}")
            
            print("\nFinancial Metrics (LTM):")
            for col in financial_metrics:
                print(f"  • {col}")
            
            if meta_info:
                print("\nMeta Information:")
                for col in meta_info:
                    print(f"  • {col}")
                    
        else:
            print("❌ Could not retrieve metric list")
            
    except Exception as e:
        print(f"Error fetching metrics: {e}")

def main():
    """Main function to run all checks"""
    print("=" * 70)
    print("TDB DATABASE - DETAILED STATUS CHECK")
    print("=" * 70)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Connect to database
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Run detailed checks
    check_ltm_metrics(supabase)
    check_financial_statements(supabase)
    check_materialized_view(supabase)
    check_data_quality(supabase)
    check_available_metrics(supabase)
    
    print("\n" + "=" * 70)
    print("DETAILED CHECK COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    main()