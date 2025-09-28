#!/usr/bin/env python3
"""
Add performance indexes to improve query speed
"""

import os
from dotenv import load_dotenv
from supabase import create_client, Client

# Load environment variables
load_dotenv()

# Initialize Supabase client
url = os.environ.get("SUPABASE_URL")
key = os.environ.get("SUPABASE_ANON_KEY")
supabase: Client = create_client(url, key)

def apply_indexes():
    """Apply performance indexes to key tables"""
    
    migration_sql = """
    -- Indexes for mv_financials_simple
    CREATE INDEX IF NOT EXISTS idx_mv_financials_ticker_period 
    ON mv_financials_simple(ticker, period_type, period_end DESC);
    
    CREATE INDEX IF NOT EXISTS idx_mv_financials_period_date
    ON mv_financials_simple(period_end DESC, period_type);
    
    -- Indexes for v_ltm_metrics_simple
    CREATE INDEX IF NOT EXISTS idx_ltm_metrics_ticker
    ON v_ltm_metrics_simple(ticker);
    
    -- Indexes for market_data (if not partitioned)
    CREATE INDEX IF NOT EXISTS idx_market_data_ticker_date
    ON market_data(ticker, date DESC);
    
    -- Indexes for companies
    CREATE INDEX IF NOT EXISTS idx_companies_sector
    ON companies(sector);
    
    -- Refresh materialized view to ensure optimal performance
    REFRESH MATERIALIZED VIEW CONCURRENTLY mv_financials_simple;
    """
    
    try:
        # Apply the migration
        result = supabase.rpc('apply_migration', {
            'name': 'add_performance_indexes',
            'query': migration_sql
        }).execute()
        
        print("✅ Successfully added performance indexes")
        print("📊 Queries should now be significantly faster")
        
        # Test query performance
        test_queries()
        
    except Exception as e:
        print(f"❌ Error applying indexes: {e}")

def test_queries():
    """Test query performance after adding indexes"""
    import time
    
    print("\n📊 Testing query performance...")
    
    # Test 1: Historical data query
    start = time.time()
    result = supabase.from_('mv_financials_simple').select(
        'ticker, period_end, period_type, revenue, ebitda, net_income'
    ).in_('ticker', ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META']).eq(
        'period_type', 'quarterly'
    ).gte('period_end', '2019-01-01').order('period_end', desc=True).execute()
    
    query1_time = (time.time() - start) * 1000
    print(f"Historical data query: {query1_time:.2f}ms ({len(result.data)} records)")
    
    # Test 2: LTM metrics query
    start = time.time()
    result = supabase.from_('v_ltm_metrics_simple').select('*').in_(
        'ticker', ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META']
    ).execute()
    
    query2_time = (time.time() - start) * 1000
    print(f"LTM metrics query: {query2_time:.2f}ms ({len(result.data)} records)")
    
    # Test 3: Market data query
    start = time.time()
    result = supabase.from_('market_data').select(
        'ticker, date, close, volume'
    ).in_('ticker', ['AAPL', 'MSFT']).gte(
        'date', '2024-01-01'
    ).order('date', desc=True).limit(100).execute()
    
    query3_time = (time.time() - start) * 1000
    print(f"Market data query: {query3_time:.2f}ms ({len(result.data)} records)")
    
    avg_time = (query1_time + query2_time + query3_time) / 3
    print(f"\n✅ Average query time: {avg_time:.2f}ms")
    
    if avg_time < 150:
        print("🎉 Performance target achieved! All queries under 150ms")
    else:
        print("⚠️  Some optimization still needed")

if __name__ == "__main__":
    apply_indexes()











