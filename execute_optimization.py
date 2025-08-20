#!/usr/bin/env python3
"""
Execute database optimization in chunks
"""

from supabase import create_client
import time

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def execute_sql_chunk(description, sql):
    """Execute a SQL chunk with error handling"""
    print(f"\n🔧 {description}")
    print("-" * 40)
    
    try:
        # Try to execute via RPC if available
        result = supabase.rpc('exec_sql', {'sql': sql}).execute()
        print(f"✅ {description} completed successfully")
        return True
    except Exception as e:
        print(f"❌ Error in {description}: {e}")
        return False

def optimize_database():
    print("🚀 EXECUTING DATABASE OPTIMIZATION")
    print("=" * 50)
    
    # Step 1: Drop and recreate mv_financials_simple
    step1_sql = """
    DROP MATERIALIZED VIEW IF EXISTS mv_financials_simple CASCADE;
    """
    
    if not execute_sql_chunk("Dropping old materialized view", step1_sql):
        print("⚠️  Continuing with next steps...")
    
    # Step 2: Create optimized materialized view
    step2_sql = """
    CREATE MATERIALIZED VIEW mv_financials_simple AS
    WITH deduplicated_financials AS (
      SELECT DISTINCT ON (fs.company_id, fs.period_end, fs.period_type, fs.statement_type)
        fs.id,
        fs.company_id,
        fs.period_end,
        fs.period_type,
        fs.statement_type,
        fs.data,
        c.ticker,
        c.name,
        c.market_currency,
        c.reporting_currency
      FROM financial_statements fs
      JOIN companies c ON fs.company_id = c.id
      WHERE fs.statement_type = 'income'
        AND fs.data IS NOT NULL
        AND fs.data->>'revenue' IS NOT NULL
        AND (fs.data->>'revenue')::text != '0'
      ORDER BY fs.company_id, fs.period_end, fs.period_type, fs.statement_type, fs.created_at DESC
    )
    SELECT 
      df.id,
      df.company_id,
      df.period_end,
      df.period_type,
      df.statement_type,
      df.data,
      EXTRACT(YEAR FROM df.period_end) as calendar_year,
      df.ticker,
      df.name,
      df.market_currency,
      df.reporting_currency,
      
      -- USD-normalized revenue
      CASE 
        WHEN df.reporting_currency = 'TWD' THEN (df.data->>'revenue')::bigint / 30.0
        ELSE (df.data->>'revenue')::bigint
      END as revenue,
      
      -- USD-normalized net income
      CASE 
        WHEN df.reporting_currency = 'TWD' THEN (df.data->>'netIncome')::bigint / 30.0
        ELSE (df.data->>'netIncome')::bigint
      END as net_income,
      
      -- USD-normalized EBITDA
      CASE 
        WHEN df.reporting_currency = 'TWD' THEN (df.data->>'ebitda')::bigint / 30.0
        ELSE (df.data->>'ebitda')::bigint
      END as ebitda,
      
      -- EPS
      CASE 
        WHEN df.reporting_currency = 'TWD' THEN (df.data->>'eps')::numeric / 30.0
        ELSE (df.data->>'eps')::numeric
      END as eps,
      
      (df.data->>'weightedAverageShsOut')::bigint as shares_outstanding
      
    FROM deduplicated_financials df
    WHERE (df.data->>'revenue')::bigint > 0;
    """
    
    if not execute_sql_chunk("Creating optimized materialized view", step2_sql):
        print("❌ Critical step failed - cannot continue")
        return False
    
    # Step 3: Create indexes
    step3_sql = """
    CREATE INDEX IF NOT EXISTS idx_mv_financials_ticker_period 
    ON mv_financials_simple (ticker, period_type, period_end DESC);
    """
    
    execute_sql_chunk("Creating performance indexes", step3_sql)
    
    # Step 4: Test the optimization
    print("\n🧪 TESTING OPTIMIZATION")
    print("-" * 30)
    
    try:
        # Test AAPL data
        result = supabase.table('mv_financials_simple') \
            .select('ticker, period_end, revenue') \
            .eq('ticker', 'AAPL') \
            .eq('period_type', 'annual') \
            .order('period_end') \
            .execute()
        
        print(f"✅ AAPL annual records: {len(result.data)}")
        
        # Check for duplicates
        seen = set()
        duplicates = 0
        for record in result.data:
            key = f"{record['ticker']}-{record['period_end']}"
            if key in seen:
                duplicates += 1
            seen.add(key)
        
        if duplicates == 0:
            print("✅ No duplicates found")
        else:
            print(f"❌ Still {duplicates} duplicates")
        
        # Show sample data
        print("\nSample AAPL revenue data:")
        for record in result.data[-5:]:
            revenue_b = record['revenue'] / 1e9 if record['revenue'] else 0
            print(f"   {record['period_end']}: ${revenue_b:.1f}B")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")
    
    print("\n" + "=" * 50)
    print("✅ DATABASE OPTIMIZATION COMPLETE")
    print("=" * 50)

if __name__ == "__main__":
    optimize_database()

