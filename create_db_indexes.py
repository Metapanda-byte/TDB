#!/usr/bin/env python3
"""
Create database indexes to improve query performance
Run this script in echarts-financial-app directory where .env file exists
"""

import os
import sys
from pathlib import Path

# Add parent directory to path to find .env
parent_dir = Path(__file__).parent / 'echarts-financial-app'
if parent_dir.exists():
    os.chdir(parent_dir)

# Load environment variables
try:
    with open('.env', 'r') as f:
        for line in f:
            if '=' in line:
                key, value = line.strip().split('=', 1)
                os.environ[key] = value.strip('"').strip("'")
except FileNotFoundError:
    print("❌ No .env file found. Please create one in echarts-financial-app/")
    sys.exit(1)

import subprocess

# Install required packages if needed
try:
    from supabase import create_client, Client
except ImportError:
    print("Installing required packages...")
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'supabase'])
    from supabase import create_client, Client

# Initialize Supabase client
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_ANON_KEY")

if not url or not key:
    print("❌ Missing SUPABASE_URL or SUPABASE_ANON_KEY in .env file")
    sys.exit(1)

supabase: Client = create_client(url, key)

def create_indexes():
    """Create performance indexes"""
    
    index_queries = [
        # Index for mv_financials_simple - most important for historical queries
        """
        CREATE INDEX IF NOT EXISTS idx_mv_financials_ticker_period_date 
        ON mv_financials_simple(ticker, period_type, period_end DESC)
        """,
        
        # Index for v_ltm_metrics_simple (if it's a table, not a view)
        """
        CREATE INDEX IF NOT EXISTS idx_ltm_metrics_ticker 
        ON v_ltm_metrics_simple(ticker)
        WHERE ticker IS NOT NULL
        """,
        
        # Index for market_data
        """
        CREATE INDEX IF NOT EXISTS idx_market_data_ticker_date 
        ON market_data(ticker, date DESC)
        WHERE ticker IS NOT NULL
        """,
        
        # Index for companies
        """
        CREATE INDEX IF NOT EXISTS idx_companies_ticker 
        ON companies(ticker)
        """,
        
        # Index for companies by sector
        """
        CREATE INDEX IF NOT EXISTS idx_companies_sector 
        ON companies(sector)
        WHERE sector IS NOT NULL
        """
    ]
    
    for i, query in enumerate(index_queries, 1):
        try:
            print(f"Creating index {i}/{len(index_queries)}...")
            # Execute directly as SQL
            result = supabase.rpc('execute_sql', {'query': query}).execute()
            print(f"✅ Index {i} created successfully")
        except Exception as e:
            # Try alternative approach
            if "execute_sql" in str(e):
                try:
                    # Use migration approach
                    result = supabase.rpc('apply_migration', {
                        'name': f'add_performance_index_{i}',
                        'query': query
                    }).execute()
                    print(f"✅ Index {i} created via migration")
                except Exception as e2:
                    print(f"⚠️  Could not create index {i}: {e2}")
            else:
                print(f"⚠️  Error with index {i}: {e}")
    
    # Try to refresh materialized view
    try:
        print("\nRefreshing materialized view...")
        refresh_query = "REFRESH MATERIALIZED VIEW CONCURRENTLY mv_financials_simple"
        supabase.rpc('execute_sql', {'query': refresh_query}).execute()
        print("✅ Materialized view refreshed")
    except Exception as e:
        print(f"⚠️  Could not refresh materialized view: {e}")

def test_performance():
    """Test query performance"""
    import time
    
    print("\n📊 Testing query performance...")
    
    # Test 1: Historical data query
    start = time.time()
    result = supabase.from_('mv_financials_simple').select(
        'ticker, period_end, revenue'
    ).in_('ticker', ['AAPL', 'MSFT', 'GOOGL']).eq(
        'period_type', 'quarterly'
    ).gte('period_end', '2022-01-01').execute()
    
    query1_time = (time.time() - start) * 1000
    print(f"Historical query: {query1_time:.0f}ms ({len(result.data)} records)")
    
    # Test 2: LTM metrics query  
    start = time.time()
    result = supabase.from_('v_ltm_metrics_simple').select(
        'ticker, ltm_revenue, ebitda_margin_ltm'
    ).in_('ticker', ['AAPL', 'MSFT', 'GOOGL']).execute()
    
    query2_time = (time.time() - start) * 1000
    print(f"LTM metrics query: {query2_time:.0f}ms ({len(result.data)} records)")
    
    avg_time = (query1_time + query2_time) / 2
    print(f"\n✅ Average query time: {avg_time:.0f}ms")
    
    if avg_time < 150:
        print("🎉 Performance target achieved!")
    else:
        print("⚠️  Queries still above 150ms target")

if __name__ == "__main__":
    print("🔧 Creating database indexes for better performance...\n")
    create_indexes()
    test_performance()











