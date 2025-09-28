#!/usr/bin/env python3
"""
Find and analyze segment data in the current database
"""

from supabase import create_client, Client
import pandas as pd
import json

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

def connect_to_database():
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("✅ Connected to database")
        return supabase
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return None

def search_for_segment_tables(supabase):
    """Search for any tables that might contain segment data"""
    
    print("=" * 80)
    print("SEARCHING FOR SEGMENT DATA TABLES")
    print("=" * 80)
    
    # Try various possible table names for segment data
    possible_segment_tables = [
        'segment_data',
        'segments',
        'company_segments', 
        'revenue_segments',
        'business_segments',
        'geographic_segments',
        'segment_revenue',
        'segment_financials'
    ]
    
    found_tables = []
    
    for table_name in possible_segment_tables:
        try:
            result = supabase.table(table_name).select("*").limit(3).execute()
            if result.data:
                print(f"\n✅ FOUND: {table_name}")
                found_tables.append(table_name)
                
                # Analyze structure
                sample = result.data[0]
                columns = list(sample.keys())
                print(f"   Columns: {', '.join(columns)}")
                
                # Get total records
                count_result = supabase.table(table_name).select("*", count='exact').execute()
                total_records = count_result.count if hasattr(count_result, 'count') else len(result.data)
                print(f"   Total records: {total_records}+")
                
                # Sample data
                print("   Sample data:")
                for record in result.data[:2]:
                    print(f"     {record}")
                
        except Exception as e:
            # Table doesn't exist, that's fine
            continue
    
    if not found_tables:
        print("\n❌ No dedicated segment tables found")
        
    return found_tables

def check_embedded_segment_data(supabase):
    """Check if segment data is embedded in existing tables"""
    
    print("\n" + "=" * 80)
    print("CHECKING FOR EMBEDDED SEGMENT DATA")
    print("=" * 80)
    
    # Check financial_statements for segment data in jsonb fields
    try:
        print("\n🔍 Checking financial_statements.data field...")
        result = supabase.table('financial_statements').select("ticker, data").limit(5).execute()
        
        if result.data:
            for record in result.data:
                ticker = record.get('ticker', 'Unknown')
                data = record.get('data', {})
                
                if isinstance(data, dict):
                    # Look for segment-related keys
                    segment_keys = []
                    for key in data.keys():
                        if any(segment_word in key.lower() for segment_word in ['segment', 'geographic', 'business', 'region', 'division']):
                            segment_keys.append(key)
                    
                    if segment_keys:
                        print(f"\n   📊 {ticker} has potential segment data:")
                        for key in segment_keys[:3]:  # Show first 3
                            value = data[key]
                            print(f"      • {key}: {str(value)[:100]}...")
                        if len(segment_keys) > 3:
                            print(f"      ... and {len(segment_keys)-3} more segment keys")
        else:
            print("   ❌ Could not access financial_statements data")
            
    except Exception as e:
        print(f"   ❌ Error checking financial_statements: {e}")
    
    # Check if there's a separate segment revenue table pattern
    try:
        print("\n🔍 Checking for Apple segment data pattern...")
        # Look for AAPL as an example
        result = supabase.table('financial_statements').select("data").eq('ticker', 'AAPL').limit(1).execute()
        
        if result.data and result.data[0].get('data'):
            data = result.data[0]['data']
            print(f"   Sample Apple data keys: {list(data.keys())[:10]}...")
            
            # Look specifically for revenue breakdown
            revenue_keys = [k for k in data.keys() if 'revenue' in k.lower()]
            if revenue_keys:
                print(f"   Revenue-related keys: {revenue_keys[:5]}...")
                
    except Exception as e:
        print(f"   ❌ Error checking Apple data: {e}")

def check_chart_data_files(supabase):
    """Check if segment data exists in the file system based on our earlier exploration"""
    
    print("\n" + "=" * 80) 
    print("CHECKING FILE SYSTEM FOR SEGMENT CHARTS")
    print("=" * 80)
    
    # From our earlier exploration, we saw segment-related files
    segment_related_files = [
        "apple_segment_chart_direct.py",
        "load_apple_segment_data.py", 
        "load_segments_fixed.py",
        "check_segment_data.py",
        "AAPL_10yr_segments_verified.png"
    ]
    
    print("\n📁 Found segment-related files in TDB directory:")
    for file in segment_related_files:
        print(f"   • {file}")
    
    print("\n💡 This suggests segment data exists but may be:")
    print("   - Stored in the JSONB data field of financial_statements")
    print("   - Loaded separately and not in a dedicated table")
    print("   - Generated on-demand from raw financial data")

def analyze_financial_statements_data(supabase):
    """Deep dive into financial_statements.data to find segments"""
    
    print("\n" + "=" * 80)
    print("DEEP ANALYSIS OF FINANCIAL_STATEMENTS.DATA")
    print("=" * 80)
    
    try:
        # Get a few companies' latest data
        companies_to_check = ['AAPL', 'MSFT', 'AMZN', 'GOOGL']
        
        for ticker in companies_to_check:
            print(f"\n📊 {ticker} - Latest Financial Data Structure:")
            
            result = supabase.table('financial_statements').select("data, period_end").eq('ticker', ticker).order('period_end', desc=True).limit(1).execute()
            
            if result.data and result.data[0].get('data'):
                data = result.data[0]['data']
                period = result.data[0].get('period_end', 'Unknown')
                
                print(f"   Period: {period}")
                print(f"   Total keys in data: {len(data)}")
                
                # Categorize keys
                segment_keys = []
                revenue_keys = []
                geographic_keys = []
                
                for key in data.keys():
                    key_lower = key.lower()
                    if any(word in key_lower for word in ['segment', 'division', 'business unit']):
                        segment_keys.append(key)
                    elif 'revenue' in key_lower and any(word in key_lower for word in ['product', 'service', 'segment', 'geographic']):
                        revenue_keys.append(key)
                    elif any(word in key_lower for word in ['geographic', 'region', 'country', 'americas', 'europe', 'asia']):
                        geographic_keys.append(key)
                
                if segment_keys:
                    print(f"   🎯 Business segment keys ({len(segment_keys)}): {segment_keys[:3]}...")
                if revenue_keys:
                    print(f"   💰 Revenue segment keys ({len(revenue_keys)}): {revenue_keys[:3]}...")
                if geographic_keys:
                    print(f"   🌍 Geographic keys ({len(geographic_keys)}): {geographic_keys[:3]}...")
                
                if not (segment_keys or revenue_keys or geographic_keys):
                    print("   ❌ No obvious segment data found")
                    # Show some sample keys to understand structure
                    sample_keys = list(data.keys())[:10]
                    print(f"   Sample keys: {sample_keys}")
                    
    except Exception as e:
        print(f"❌ Error analyzing financial data: {e}")

def main():
    print("=" * 80)
    print("SEGMENT DATA DISCOVERY")
    print("=" * 80)
    
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Search for dedicated segment tables
    found_tables = search_for_segment_tables(supabase)
    
    # Check for embedded segment data
    check_embedded_segment_data(supabase)
    
    # Check file system evidence
    check_chart_data_files(supabase)
    
    # Deep analysis of financial_statements data
    analyze_financial_statements_data(supabase)
    
    print("\n" + "=" * 80)
    print("SEGMENT DATA DISCOVERY COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()