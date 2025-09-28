#!/usr/bin/env python3
"""
Analyze the segment_data table structure and coverage
"""

from supabase import create_client, Client
import pandas as pd

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

def connect_to_database():
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        return supabase
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return None

def analyze_segment_data_comprehensive(supabase):
    """Comprehensive analysis of segment_data table"""
    
    print("=" * 80)
    print("SEGMENT_DATA TABLE ANALYSIS")
    print("=" * 80)
    
    try:
        # Get all segment data
        result = supabase.table('segment_data').select("*").execute()
        
        if not result.data:
            print("❌ No segment data found")
            return
            
        df = pd.DataFrame(result.data)
        
        print(f"📊 Total Records: {len(df)}")
        print(f"📅 Date Range: {df['period_end'].min()} to {df['period_end'].max()}")
        
        # Companies with segment data
        companies_with_segments = df['company_id'].nunique()
        print(f"🏢 Companies with segment data: {companies_with_segments}")
        
        # Get company names by joining with companies table
        companies_result = supabase.table('companies').select("id, ticker, name").execute()
        companies_df = pd.DataFrame(companies_result.data)
        
        # Merge to get ticker names
        df_with_tickers = df.merge(companies_df, left_on='company_id', right_on='id', how='left')
        
        print("\n📈 SEGMENT DATA BY COMPANY:")
        company_segment_counts = df_with_tickers['ticker'].value_counts()
        for ticker, count in company_segment_counts.head(10).items():
            company_name = df_with_tickers[df_with_tickers['ticker'] == ticker]['name'].iloc[0]
            print(f"   • {ticker} ({company_name}): {count} segment records")
        
        print("\n🏷️ SEGMENT TYPES:")
        segment_types = df['segment_type'].value_counts()
        for seg_type, count in segment_types.items():
            print(f"   • {seg_type}: {count} records")
        
        print("\n📊 SEGMENT NAMES (Top 20):")
        segment_names = df['segment_name'].value_counts()
        for seg_name, count in segment_names.head(20).items():
            print(f"   • {seg_name}: {count} records")
        
        print("\n💰 REVENUE ANALYSIS:")
        # Revenue statistics
        df['revenue'] = pd.to_numeric(df['revenue'], errors='coerce')
        total_revenue = df['revenue'].sum()
        print(f"   Total segment revenue: ${total_revenue/1e12:.2f}T")
        print(f"   Average segment revenue: ${df['revenue'].mean()/1e9:.2f}B")
        print(f"   Largest segment revenue: ${df['revenue'].max()/1e9:.2f}B")
        
        # Sample detailed records
        print("\n🔍 SAMPLE DETAILED RECORDS:")
        sample_records = df_with_tickers.head(3)
        for _, record in sample_records.iterrows():
            print(f"\n   {record['ticker']} - {record['period_end']}:")
            print(f"      Segment: {record['segment_name']} ({record['segment_type']})")
            print(f"      Revenue: ${record['revenue']/1e9:.2f}B")
            print(f"      Operating Income: ${record['operating_income']/1e9:.2f}B")
            print(f"      % of Total: {record['percentage_of_total']:.1f}%")
        
        # Period analysis
        print(f"\n📅 PERIOD ANALYSIS:")
        df['period_end'] = pd.to_datetime(df['period_end'])
        period_counts = df['period_end'].dt.to_period('Q').value_counts().sort_index()
        print(f"   Quarters covered: {len(period_counts)}")
        print(f"   Latest quarter: {period_counts.index[-1]}")
        print(f"   Records in latest quarter: {period_counts.iloc[-1]}")
        
        # Check data completeness
        print(f"\n✅ DATA COMPLETENESS:")
        print(f"   Revenue populated: {df['revenue'].notna().sum()}/{len(df)} ({df['revenue'].notna().mean()*100:.1f}%)")
        print(f"   Operating Income populated: {df['operating_income'].notna().sum()}/{len(df)} ({df['operating_income'].notna().mean()*100:.1f}%)")
        print(f"   Percentage populated: {df['percentage_of_total'].notna().sum()}/{len(df)} ({df['percentage_of_total'].notna().mean()*100:.1f}%)")
        
        return df_with_tickers
        
    except Exception as e:
        print(f"❌ Error analyzing segment data: {e}")
        return None

def check_segment_relationships(supabase, df):
    """Check relationships and hierarchy in segment data"""
    
    print("\n" + "=" * 80)
    print("SEGMENT RELATIONSHIPS & HIERARCHY")
    print("=" * 80)
    
    if df is None:
        return
    
    try:
        # Check for hierarchical segments (parent_segment)
        has_parent = df['parent_segment'].notna().sum()
        print(f"🔗 Hierarchical segments: {has_parent}/{len(df)} records have parent segments")
        
        if has_parent > 0:
            print("\n📊 PARENT-CHILD RELATIONSHIPS:")
            parent_child = df[df['parent_segment'].notna()][['segment_name', 'parent_segment']].drop_duplicates()
            for _, row in parent_child.head(10).iterrows():
                print(f"   • {row['segment_name']} → {row['parent_segment']}")
        
        # Check segment consistency across periods
        print(f"\n📈 SEGMENT CONSISTENCY:")
        segment_timeline = df.groupby(['ticker', 'segment_name'])['period_end'].agg(['count', 'min', 'max'])
        
        # Companies with most consistent segment reporting
        consistent_segments = segment_timeline[segment_timeline['count'] >= 8].sort_values('count', ascending=False)
        print(f"   Segments with 8+ periods: {len(consistent_segments)}")
        
        if len(consistent_segments) > 0:
            print("   Most consistent segment reporting:")
            for (ticker, segment), data in consistent_segments.head(5).iterrows():
                print(f"      • {ticker}: {segment} ({data['count']} periods)")
        
    except Exception as e:
        print(f"❌ Error checking relationships: {e}")

def main():
    print("=" * 80)
    print("COMPREHENSIVE SEGMENT DATA ANALYSIS")
    print("=" * 80)
    
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Comprehensive analysis
    df = analyze_segment_data_comprehensive(supabase)
    
    # Check relationships
    check_segment_relationships(supabase, df)
    
    print("\n" + "=" * 80)
    print("SEGMENT ANALYSIS COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()