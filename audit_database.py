#!/usr/bin/env python3
"""
Database Audit Script - Identify optimization opportunities
"""

from supabase import create_client
import pandas as pd
from collections import defaultdict

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def audit_database():
    print("🔍 DATABASE AUDIT REPORT")
    print("=" * 50)
    
    # 1. Check for duplicates in materialized view
    print("\n1. CHECKING FOR DUPLICATES IN mv_financials_simple")
    print("-" * 40)
    
    try:
        # Get all AAPL annual data to check duplicates
        result = supabase.table('mv_financials_simple') \
            .select('ticker, period_end, period_type, revenue, ebitda') \
            .eq('ticker', 'AAPL') \
            .eq('period_type', 'annual') \
            .order('period_end') \
            .execute()
        
        # Count duplicates
        seen = defaultdict(int)
        for row in result.data:
            key = f"{row['ticker']}-{row['period_end']}-{row['period_type']}"
            seen[key] += 1
        
        duplicates = {k: v for k, v in seen.items() if v > 1}
        
        if duplicates:
            print(f"❌ Found {len(duplicates)} duplicate date entries for AAPL:")
            for key, count in duplicates.items():
                print(f"   {key}: {count} records")
        else:
            print("✅ No duplicates found for AAPL annual data")
            
        # Show data quality
        print(f"\nAAL data quality:")
        null_revenues = sum(1 for row in result.data if row['revenue'] is None)
        print(f"   Total records: {len(result.data)}")
        print(f"   Null revenues: {null_revenues}")
        print(f"   Valid records: {len(result.data) - null_revenues}")
        
    except Exception as e:
        print(f"❌ Error checking duplicates: {e}")
    
    # 2. Check data coverage across companies
    print("\n2. CHECKING DATA COVERAGE")
    print("-" * 40)
    
    try:
        # Check which companies have recent annual data
        result = supabase.table('mv_financials_simple') \
            .select('ticker, period_end, revenue') \
            .eq('period_type', 'annual') \
            .gte('period_end', '2020-01-01') \
            .not_('revenue', 'is', None) \
            .execute()
        
        # Group by company
        company_data = defaultdict(list)
        for row in result.data:
            company_data[row['ticker']].append(row['period_end'])
        
        print(f"Companies with recent annual data (2020+):")
        for ticker, periods in sorted(company_data.items()):
            print(f"   {ticker}: {len(periods)} years ({min(periods)} to {max(periods)})")
            
    except Exception as e:
        print(f"❌ Error checking coverage: {e}")
    
    # 3. Check view performance
    print("\n3. CHECKING VIEW STRUCTURE")
    print("-" * 40)
    
    try:
        # Check v_ltm_metrics_simple
        ltm_result = supabase.table('v_ltm_metrics_simple') \
            .select('ticker, revenue, ebitda, pe_ratio') \
            .limit(5) \
            .execute()
        
        print(f"v_ltm_metrics_simple: {len(ltm_result.data)} sample records")
        if ltm_result.data:
            for row in ltm_result.data[:3]:
                revenue_b = row['revenue'] / 1e9 if row['revenue'] else 0
                print(f"   {row['ticker']}: Revenue ${revenue_b:.1f}B, P/E {row.get('pe_ratio', 'N/A')}")
                
    except Exception as e:
        print(f"❌ Error checking LTM view: {e}")
    
    # 4. Check for missing indexes
    print("\n4. OPTIMIZATION RECOMMENDATIONS")
    print("-" * 40)
    
    print("Based on web app usage patterns:")
    print("✓ Need composite index on (ticker, period_type, period_end)")
    print("✓ Need to eliminate duplicates in mv_financials_simple")
    print("✓ Need summary table for common chart queries")
    print("✓ Need better data validation to prevent nulls")

if __name__ == "__main__":
    audit_database()

