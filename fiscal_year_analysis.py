#!/usr/bin/env python3
"""
Analyze fiscal year information and period alignment issues
"""

from supabase import create_client, Client
import pandas as pd
from datetime import datetime
import numpy as np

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

def check_fiscal_year_metadata(supabase):
    """Check if fiscal year information exists in company metadata"""
    
    print("=" * 80)
    print("FISCAL YEAR METADATA ANALYSIS")
    print("=" * 80)
    
    try:
        # Get all company data to see fiscal year fields
        result = supabase.table('companies').select("*").limit(1).execute()
        
        if result.data:
            sample = result.data[0]
            columns = list(sample.keys())
            
            # Look for fiscal year related fields
            fiscal_fields = [col for col in columns if 'fiscal' in col.lower() or 'year' in col.lower()]
            
            print(f"📊 Total company metadata fields: {len(columns)}")
            print(f"🗓️ Potential fiscal year fields: {fiscal_fields}")
            
            if fiscal_fields:
                print("\n🔍 Fiscal year field values:")
                all_companies = supabase.table('companies').select(f"ticker, name, {', '.join(fiscal_fields)}").execute()
                df = pd.DataFrame(all_companies.data)
                
                for field in fiscal_fields:
                    if field in df.columns:
                        unique_values = df[field].unique()
                        print(f"   • {field}: {unique_values[:10]}...")  # First 10 values
            else:
                print("\n⚠️ No obvious fiscal year fields found in company metadata")
                
        else:
            print("❌ Could not retrieve company data")
            
    except Exception as e:
        print(f"❌ Error checking fiscal year metadata: {e}")

def analyze_period_alignment(supabase):
    """Analyze how financial periods align across companies"""
    
    print("\n" + "=" * 80)
    print("PERIOD ALIGNMENT ANALYSIS")
    print("=" * 80)
    
    try:
        # Get recent financial data to see period alignment
        result = supabase.table('mv_financials_simple').select("ticker, period_end, period_type, revenue").order('period_end', desc=True).limit(100).execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            df['period_end'] = pd.to_datetime(df['period_end'])
            
            # Focus on quarterly data for alignment analysis
            quarterly = df[df['period_type'] == 'quarterly'].copy()
            
            print(f"📊 Analyzing {len(quarterly)} quarterly records")
            
            # Group by quarter to see alignment
            quarterly['quarter'] = quarterly['period_end'].dt.to_period('Q')
            quarterly['month'] = quarterly['period_end'].dt.month
            
            print("\n🗓️ QUARTER END MONTHS:")
            month_counts = quarterly['month'].value_counts().sort_index()
            for month, count in month_counts.items():
                month_name = pd.Timestamp(2024, month, 1).strftime('%B')
                print(f"   • {month_name} ({month}): {count} companies")
            
            print("\n📅 RECENT QUARTER ALIGNMENT:")
            # Show latest quarters by company
            latest_by_company = quarterly.groupby('ticker')['period_end'].max().reset_index()
            latest_by_company['quarter'] = latest_by_company['period_end'].dt.to_period('Q')
            
            quarter_alignment = latest_by_company['quarter'].value_counts().sort_index()
            print("Latest quarters reported:")
            for quarter, count in quarter_alignment.items():
                print(f"   • {quarter}: {count} companies")
            
            # Show specific examples of misalignment
            print("\n🔍 EXAMPLES OF PERIOD MISALIGNMENT:")
            sample_companies = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'WMT']
            
            for ticker in sample_companies:
                company_data = quarterly[quarterly['ticker'] == ticker].sort_values('period_end', ascending=False).head(4)
                if not company_data.empty:
                    latest_periods = company_data['period_end'].dt.strftime('%Y-%m-%d').tolist()
                    print(f"   • {ticker}: {', '.join(latest_periods)}")
        
    except Exception as e:
        print(f"❌ Error analyzing period alignment: {e}")

def identify_fiscal_year_patterns(supabase):
    """Try to identify fiscal year patterns from financial data"""
    
    print("\n" + "=" * 80)
    print("FISCAL YEAR PATTERN DETECTION")  
    print("=" * 80)
    
    try:
        # Get year-end data to identify fiscal year patterns
        result = supabase.table('mv_financials_simple').select("ticker, period_end, period_type, revenue").eq('period_type', 'quarterly').execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            df['period_end'] = pd.to_datetime(df['period_end'])
            df['month'] = df['period_end'].dt.month
            
            # Group by company to find their fiscal year pattern
            print("\n🔍 FISCAL YEAR PATTERNS BY COMPANY:")
            
            company_patterns = {}
            
            for ticker in df['ticker'].unique()[:10]:  # First 10 companies
                company_data = df[df['ticker'] == ticker].copy()
                
                # Find the most common quarter-end months
                month_pattern = company_data['month'].value_counts().sort_index()
                quarters = month_pattern.index.tolist()
                
                # Determine fiscal year end (typically the latest quarter month)
                if len(quarters) >= 4:
                    # Look for the pattern - fiscal year typically ends in specific month
                    fiscal_year_end = max(quarters) if len(set(quarters)) > 1 else quarters[0]
                    
                    company_patterns[ticker] = {
                        'fiscal_year_end_month': fiscal_year_end,
                        'quarter_months': quarters
                    }
                    
                    fy_end_name = pd.Timestamp(2024, fiscal_year_end, 1).strftime('%B')
                    print(f"   • {ticker}: Fiscal year likely ends in {fy_end_name} ({fiscal_year_end})")
                    print(f"     Quarter ends: {quarters}")
            
            # Summary of fiscal year patterns
            print("\n📊 FISCAL YEAR END SUMMARY:")
            fy_ends = [p['fiscal_year_end_month'] for p in company_patterns.values()]
            fy_end_counts = pd.Series(fy_ends).value_counts().sort_index()
            
            for month, count in fy_end_counts.items():
                month_name = pd.Timestamp(2024, month, 1).strftime('%B')
                print(f"   • {month_name}: {count} companies")
                
    except Exception as e:
        print(f"❌ Error detecting fiscal year patterns: {e}")

def demonstrate_alignment_problem(supabase):
    """Show concrete example of how misaligned periods affect comparisons"""
    
    print("\n" + "=" * 80)
    print("DEMONSTRATION: ALIGNMENT PROBLEM")
    print("=" * 80)
    
    try:
        # Get recent data for a few companies to show the problem
        companies = ['AAPL', 'MSFT', 'WMT', 'TSLA']
        
        result = supabase.table('mv_financials_simple').select("ticker, period_end, revenue, ebitda").in_('ticker', companies).eq('period_type', 'quarterly').order('period_end', desc=True).execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            df['period_end'] = pd.to_datetime(df['period_end'])
            
            print("🚨 CURRENT STATE - MISALIGNED PERIODS:")
            print("When you query 'last 4 quarters' you get:")
            
            for ticker in companies:
                company_data = df[df['ticker'] == ticker].head(4)
                if not company_data.empty:
                    periods = company_data['period_end'].dt.strftime('%Y-%m-%d').tolist()
                    revenues = [f"${r/1e9:.1f}B" for r in company_data['revenue'].fillna(0)]
                    print(f"\n   {ticker}:")
                    for period, revenue in zip(periods, revenues):
                        print(f"     {period}: {revenue}")
            
            print("\n💡 THE PROBLEM:")
            print("   • Apple Q1 2025 vs Walmart Q4 2024 - Different time periods!")
            print("   • Can't compare 'Q1' across companies meaningfully")
            print("   • Seasonal trends get mixed up")
            print("   • Growth rates become meaningless")
            
            print("\n✅ SOLUTION NEEDED:")
            print("   • Calendar quarter alignment (Q1 = Jan-Mar for everyone)")
            print("   • Fiscal-to-calendar quarter mapping")
            print("   • Interpolation/estimation for missing calendar quarters")
            
    except Exception as e:
        print(f"❌ Error demonstrating alignment problem: {e}")

def main():
    print("=" * 80)
    print("FISCAL YEAR & PERIOD ALIGNMENT ANALYSIS")
    print("=" * 80)
    
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Check for fiscal year metadata
    check_fiscal_year_metadata(supabase)
    
    # Analyze current period alignment
    analyze_period_alignment(supabase)
    
    # Try to detect fiscal year patterns  
    identify_fiscal_year_patterns(supabase)
    
    # Show the alignment problem
    demonstrate_alignment_problem(supabase)
    
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()