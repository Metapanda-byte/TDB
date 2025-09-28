#!/usr/bin/env python3
"""
Database Schema Explorer - Complete schema and data inventory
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
        print("✅ Connected to database\n")
        return supabase
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return None

def explore_companies_table(supabase):
    """Get full schema of companies table"""
    print("=" * 80)
    print("TABLE: companies")
    print("=" * 80)
    
    try:
        # Get all data to understand schema
        result = supabase.table('companies').select("*").limit(1).execute()
        
        if result.data:
            columns = list(result.data[0].keys())
            print("Columns:")
            for col in columns:
                value = result.data[0][col]
                data_type = type(value).__name__
                print(f"  • {col}: {data_type}")
            
            # Get all companies
            result = supabase.table('companies').select("*").execute()
            df = pd.DataFrame(result.data)
            
            print(f"\nTotal Records: {len(df)}")
            print("\nSample Data:")
            print(df[['ticker', 'name', 'sector']].head(5).to_string())
            
            # Unique sectors
            print(f"\nUnique Sectors: {df['sector'].nunique()}")
            for sector in df['sector'].unique():
                count = len(df[df['sector'] == sector])
                print(f"  • {sector}: {count} companies")
                
        else:
            print("No data found")
            
    except Exception as e:
        print(f"Error: {e}")

def explore_ltm_metrics_view(supabase):
    """Get full schema of LTM metrics view"""
    print("\n" + "=" * 80)
    print("VIEW: v_ltm_metrics_simple (Last Twelve Months Metrics)")
    print("=" * 80)
    
    try:
        # Get sample to understand schema
        result = supabase.table('v_ltm_metrics_simple').select("*").limit(1).execute()
        
        if result.data:
            sample = result.data[0]
            
            # Categorize columns
            print("IDENTIFIERS:")
            for col in ['ticker', 'company_id', 'name', 'sector', 'reporting_currency']:
                if col in sample:
                    print(f"  • {col}: {type(sample[col]).__name__}")
            
            print("\nMARKET DATA:")
            market_cols = ['price', 'mkt_cap', 'vol_avg']
            for col in market_cols:
                if col in sample:
                    print(f"  • {col}: {type(sample[col]).__name__}")
            
            print("\nFINANCIAL METRICS (LTM):")
            financial_cols = [c for c in sample.keys() if 'ltm_' in c]
            for col in sorted(financial_cols):
                print(f"  • {col}: {type(sample[col]).__name__}")
            
            print("\nRATIOS & MARGINS:")
            ratio_cols = [c for c in sample.keys() if 'ratio' in c or 'margin' in c]
            for col in sorted(ratio_cols):
                print(f"  • {col}: {type(sample[col]).__name__}")
            
            print("\nDATA QUALITY INDICATORS:")
            quality_cols = ['quarters_count', 'latest_period']
            for col in quality_cols:
                if col in sample:
                    print(f"  • {col}: {type(sample[col]).__name__}")
            
            # Get data for all companies
            result = supabase.table('v_ltm_metrics_simple').select("ticker, ltm_revenue, ltm_ebitda, pe_ratio_ltm").execute()
            df = pd.DataFrame(result.data)
            
            print(f"\nTotal Companies with LTM Data: {len(df)}")
            
        else:
            print("No data found")
            
    except Exception as e:
        print(f"Error: {e}")

def explore_financials_view(supabase):
    """Get schema of financials materialized view"""
    print("\n" + "=" * 80)
    print("MATERIALIZED VIEW: mv_financials_simple (Historical Financials)")
    print("=" * 80)
    
    try:
        # Get sample to understand schema
        result = supabase.table('mv_financials_simple').select("*").limit(1).execute()
        
        if result.data:
            sample = result.data[0]
            
            print("Columns:")
            for col, value in sample.items():
                data_type = type(value).__name__
                print(f"  • {col}: {data_type}")
            
            # Get date range and record count
            result = supabase.table('mv_financials_simple').select("ticker, period_end").execute()
            df = pd.DataFrame(result.data)
            
            if not df.empty:
                df['period_end'] = pd.to_datetime(df['period_end'])
                
                print(f"\nTotal Records: {len(df)}")
                print(f"Date Range: {df['period_end'].min().date()} to {df['period_end'].max().date()}")
                
                # Records per company
                records_per_company = df['ticker'].value_counts()
                print(f"Average Quarters per Company: {records_per_company.mean():.1f}")
                print(f"Max Quarters Available: {records_per_company.max()}")
                
        else:
            print("No data found")
            
    except Exception as e:
        print(f"Error: {e}")

def explore_financial_statements(supabase):
    """Try to explore financial_statements table"""
    print("\n" + "=" * 80)
    print("TABLE: financial_statements (if exists)")
    print("=" * 80)
    
    try:
        # Try different possible table names
        possible_names = ['financial_statements', 'financials', 'financial_data']
        
        for table_name in possible_names:
            try:
                result = supabase.table(table_name).select("*").limit(1).execute()
                if result.data:
                    print(f"✅ Found table: {table_name}")
                    sample = result.data[0]
                    
                    print("\nColumns:")
                    for col, value in sample.items():
                        data_type = type(value).__name__
                        print(f"  • {col}: {data_type}")
                    
                    break
            except:
                continue
        else:
            print("❌ Financial statements table not found or not accessible")
            
    except Exception as e:
        print(f"Error: {e}")

def create_data_inventory(supabase):
    """Create comprehensive data inventory for each company"""
    print("\n" + "=" * 80)
    print("COMPLETE DATA INVENTORY BY COMPANY")
    print("=" * 80)
    
    try:
        # Get all companies with their LTM metrics
        result = supabase.table('v_ltm_metrics_simple').select("*").execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            
            # Create inventory for each company
            for _, company in df.iterrows():
                print(f"\n{'='*60}")
                print(f"{company['ticker']} - {company['name']}")
                print(f"Sector: {company.get('sector', 'N/A')}")
                print(f"{'='*60}")
                
                print("\n📊 CURRENT METRICS (LTM):")
                print(f"  Latest Period: {company.get('latest_period', 'N/A')}")
                print(f"  Quarters Count: {company.get('quarters_count', 'N/A')}")
                
                print("\n💰 FINANCIAL DATA:")
                if company.get('ltm_revenue'):
                    print(f"  • Revenue: ${company['ltm_revenue']/1e9:.2f}B")
                if company.get('ltm_ebitda'):
                    print(f"  • EBITDA: ${company['ltm_ebitda']/1e9:.2f}B")
                if company.get('ltm_net_income'):
                    print(f"  • Net Income: ${company['ltm_net_income']/1e9:.2f}B")
                if company.get('ltm_eps'):
                    print(f"  • EPS: ${company['ltm_eps']:.2f}")
                
                print("\n📈 MARKET DATA:")
                if company.get('price'):
                    print(f"  • Stock Price: ${company['price']:.2f}")
                if company.get('mkt_cap'):
                    print(f"  • Market Cap: ${company['mkt_cap']/1e9:.2f}B")
                if company.get('vol_avg'):
                    print(f"  • Avg Volume: {company['vol_avg']:,.0f}")
                
                print("\n📊 VALUATION RATIOS:")
                if company.get('pe_ratio_ltm'):
                    print(f"  • P/E Ratio: {company['pe_ratio_ltm']:.2f}")
                if company.get('price_to_sales_ltm'):
                    print(f"  • Price/Sales: {company['price_to_sales_ltm']:.2f}")
                
                print("\n📉 MARGINS:")
                if company.get('ebitda_margin_ltm'):
                    print(f"  • EBITDA Margin: {company['ebitda_margin_ltm']*100:.1f}%")
                if company.get('net_margin_ltm'):
                    print(f"  • Net Margin: {company['net_margin_ltm']*100:.1f}%")
                
                # Check historical data availability
                hist_result = supabase.table('mv_financials_simple').select("period_end").eq('ticker', company['ticker']).execute()
                if hist_result.data:
                    hist_df = pd.DataFrame(hist_result.data)
                    hist_df['period_end'] = pd.to_datetime(hist_df['period_end'])
                    
                    print("\n📅 HISTORICAL DATA:")
                    print(f"  • Quarters Available: {len(hist_df)}")
                    print(f"  • Date Range: {hist_df['period_end'].min().date()} to {hist_df['period_end'].max().date()}")
                
        else:
            print("No data found")
            
    except Exception as e:
        print(f"Error creating inventory: {e}")

def create_schema_summary(supabase):
    """Create a summary of all accessible data"""
    print("\n" + "=" * 80)
    print("DATABASE SCHEMA SUMMARY")
    print("=" * 80)
    
    summary = {
        "tables": [],
        "views": [],
        "data_types": {}
    }
    
    # Known accessible objects
    accessible_objects = [
        ("companies", "table"),
        ("v_ltm_metrics_simple", "view"),
        ("mv_financials_simple", "materialized_view")
    ]
    
    for obj_name, obj_type in accessible_objects:
        try:
            result = supabase.table(obj_name).select("*").limit(1).execute()
            if result.data:
                columns = list(result.data[0].keys())
                
                obj_info = {
                    "name": obj_name,
                    "type": obj_type,
                    "columns": len(columns),
                    "column_list": columns
                }
                
                if obj_type == "table":
                    summary["tables"].append(obj_info)
                else:
                    summary["views"].append(obj_info)
                    
                print(f"\n{obj_type.upper()}: {obj_name}")
                print(f"  Columns: {len(columns)}")
                print(f"  Fields: {', '.join(columns[:5])}..." if len(columns) > 5 else f"  Fields: {', '.join(columns)}")
                
        except Exception as e:
            print(f"  ❌ Could not access {obj_name}: {e}")
    
    # Save schema to file
    with open('database_schema.json', 'w') as f:
        json.dump(summary, f, indent=2)
    
    print("\n✅ Schema saved to database_schema.json")

def main():
    """Main function"""
    print("=" * 80)
    print("TDB DATABASE - COMPLETE SCHEMA AND DATA INVENTORY")
    print("=" * 80)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Connect to database
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Explore all tables and views
    explore_companies_table(supabase)
    explore_ltm_metrics_view(supabase)
    explore_financials_view(supabase)
    explore_financial_statements(supabase)
    
    # Create data inventory
    create_data_inventory(supabase)
    
    # Create schema summary
    create_schema_summary(supabase)
    
    print("\n" + "=" * 80)
    print("SCHEMA EXPLORATION COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()