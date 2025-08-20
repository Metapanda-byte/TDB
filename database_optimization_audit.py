#!/usr/bin/env python3
"""
Comprehensive Database Optimization Audit
Identifies structural issues and optimization opportunities
"""

from supabase import create_client
import json
from collections import defaultdict, Counter

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def audit_database():
    print("🔍 COMPREHENSIVE DATABASE OPTIMIZATION AUDIT")
    print("=" * 60)
    
    issues = []
    recommendations = []
    
    # 1. AUDIT RAW DATA QUALITY
    print("\n1. RAW DATA QUALITY AUDIT")
    print("-" * 30)
    
    try:
        # Check financial_statements table
        fs_result = supabase.table('financial_statements') \
            .select('company_id, period_end, period_type, statement_type, data') \
            .eq('statement_type', 'income') \
            .execute()
        
        print(f"Total financial_statements records: {len(fs_result.data)}")
        
        # Check for duplicates in source data
        duplicates = defaultdict(int)
        null_data = 0
        invalid_revenue = 0
        
        for record in fs_result.data:
            key = f"{record['company_id']}-{record['period_end']}-{record['period_type']}"
            duplicates[key] += 1
            
            if not record.get('data'):
                null_data += 1
            else:
                try:
                    revenue = record['data'].get('revenue')
                    if revenue is None or revenue == 0:
                        invalid_revenue += 1
                except:
                    invalid_revenue += 1
        
        duplicate_keys = {k: v for k, v in duplicates.items() if v > 1}
        
        if duplicate_keys:
            issues.append(f"SOURCE DATA: {len(duplicate_keys)} duplicate financial statement records")
            print(f"❌ Found {len(duplicate_keys)} duplicate records in source")
            recommendations.append("Add unique constraint on (company_id, period_end, period_type, statement_type)")
        else:
            print("✅ No duplicates in source financial_statements")
            
        print(f"   Null data records: {null_data}")
        print(f"   Invalid revenue records: {invalid_revenue}")
        
        if null_data > 0:
            issues.append(f"DATA QUALITY: {null_data} records with null data")
        if invalid_revenue > 0:
            issues.append(f"DATA QUALITY: {invalid_revenue} records with invalid revenue")
            
    except Exception as e:
        issues.append(f"AUDIT ERROR: Cannot access financial_statements - {e}")
        print(f"❌ Error auditing financial_statements: {e}")
    
    # 2. AUDIT MATERIALIZED VIEW
    print("\n2. MATERIALIZED VIEW AUDIT")
    print("-" * 30)
    
    try:
        # Check mv_financials_simple for duplicates
        mv_result = supabase.table('mv_financials_simple') \
            .select('ticker, period_end, period_type, revenue') \
            .eq('period_type', 'annual') \
            .execute()
        
        print(f"Total mv_financials_simple records: {len(mv_result.data)}")
        
        # Count duplicates
        mv_duplicates = defaultdict(int)
        mv_nulls = 0
        
        for record in mv_result.data:
            key = f"{record['ticker']}-{record['period_end']}-{record['period_type']}"
            mv_duplicates[key] += 1
            if record['revenue'] is None:
                mv_nulls += 1
        
        mv_duplicate_keys = {k: v for k, v in mv_duplicates.items() if v > 1}
        
        if mv_duplicate_keys:
            issues.append(f"MATERIALIZED VIEW: {len(mv_duplicate_keys)} duplicate records")
            print(f"❌ Found {len(mv_duplicate_keys)} duplicates in materialized view")
            print("   Sample duplicates:")
            for key, count in list(mv_duplicate_keys.items())[:5]:
                print(f"     {key}: {count} records")
            recommendations.append("Recreate mv_financials_simple with DISTINCT ON to eliminate duplicates")
        
        if mv_nulls > 0:
            issues.append(f"MATERIALIZED VIEW: {mv_nulls} null revenue records")
            print(f"❌ Found {mv_nulls} null revenue records")
            recommendations.append("Filter out null revenues in materialized view")
            
    except Exception as e:
        issues.append(f"AUDIT ERROR: Cannot access mv_financials_simple - {e}")
        print(f"❌ Error auditing mv_financials_simple: {e}")
    
    # 3. AUDIT LTM VIEW
    print("\n3. LTM VIEW AUDIT")
    print("-" * 30)
    
    try:
        ltm_result = supabase.table('v_ltm_metrics_simple') \
            .select('*') \
            .limit(5) \
            .execute()
        
        if ltm_result.data:
            sample = ltm_result.data[0]
            print("✅ LTM view accessible")
            print(f"   Sample columns: {list(sample.keys())[:8]}...")
            
            # Check for null values in key metrics
            null_counts = defaultdict(int)
            for record in ltm_result.data:
                for key, value in record.items():
                    if value is None and key.startswith('ltm_'):
                        null_counts[key] += 1
            
            if null_counts:
                for col, count in null_counts.items():
                    print(f"   ⚠️  {col}: {count} null values")
        else:
            issues.append("LTM VIEW: No data returned")
            print("❌ LTM view returns no data")
            
    except Exception as e:
        issues.append(f"LTM VIEW ERROR: {e}")
        print(f"❌ Error auditing LTM view: {e}")
    
    # 4. CHECK COMPANIES DATA
    print("\n4. COMPANIES TABLE AUDIT")
    print("-" * 30)
    
    try:
        companies_result = supabase.table('companies') \
            .select('ticker, name, market_currency, reporting_currency, mkt_cap') \
            .execute()
        
        print(f"Total companies: {len(companies_result.data)}")
        
        # Check currency consistency
        currency_issues = 0
        missing_market_cap = 0
        
        for company in companies_result.data:
            if not company.get('market_currency') or not company.get('reporting_currency'):
                currency_issues += 1
            if not company.get('mkt_cap'):
                missing_market_cap += 1
        
        if currency_issues > 0:
            issues.append(f"COMPANIES: {currency_issues} companies missing currency info")
            print(f"❌ {currency_issues} companies missing currency information")
            
        if missing_market_cap > 0:
            issues.append(f"COMPANIES: {missing_market_cap} companies missing market cap")
            print(f"⚠️  {missing_market_cap} companies missing market cap")
            
    except Exception as e:
        issues.append(f"COMPANIES ERROR: {e}")
        print(f"❌ Error auditing companies: {e}")
    
    # 5. PERFORMANCE ANALYSIS
    print("\n5. PERFORMANCE ANALYSIS")
    print("-" * 30)
    
    # Test query performance
    import time
    
    try:
        start_time = time.time()
        test_result = supabase.table('mv_financials_simple') \
            .select('ticker, period_end, revenue') \
            .eq('ticker', 'AAPL') \
            .eq('period_type', 'annual') \
            .execute()
        query_time = time.time() - start_time
        
        print(f"Query performance test: {query_time:.3f}s for AAPL annual data")
        if query_time > 0.5:
            issues.append(f"PERFORMANCE: Slow query ({query_time:.3f}s)")
            recommendations.append("Add indexes on (ticker, period_type, period_end)")
            
    except Exception as e:
        print(f"❌ Performance test failed: {e}")
    
    # SUMMARY
    print("\n" + "=" * 60)
    print("🚨 CRITICAL ISSUES FOUND")
    print("=" * 60)
    
    for i, issue in enumerate(issues, 1):
        print(f"{i}. {issue}")
    
    print("\n" + "=" * 60)
    print("💡 OPTIMIZATION RECOMMENDATIONS")
    print("=" * 60)
    
    for i, rec in enumerate(recommendations, 1):
        print(f"{i}. {rec}")
    
    # Priority fixes
    print("\n" + "=" * 60)
    print("🎯 PRIORITY FIXES")
    print("=" * 60)
    print("1. IMMEDIATE: Recreate mv_financials_simple with proper deduplication")
    print("2. IMMEDIATE: Add composite indexes for query performance")
    print("3. HIGH: Fix currency conversion consistency")
    print("4. HIGH: Add data validation constraints")
    print("5. MEDIUM: Create optimized summary tables for web app")

if __name__ == "__main__":
    audit_database()

