from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔧 FIXING DATABASE ISSUES")
print("=" * 40)

# Let's create a clean summary table for web app queries
print("Creating optimized summary table...")

try:
    # First, let's get clean data without duplicates
    query = """
    DROP TABLE IF EXISTS financial_summary CASCADE;
    
    CREATE TABLE financial_summary AS
    WITH clean_financials AS (
      SELECT DISTINCT ON (fs.company_id, fs.period_end, fs.period_type)
        fs.company_id,
        fs.period_end,
        fs.period_type,
        c.ticker,
        c.name,
        c.reporting_currency,
        -- Extract and convert financial metrics
        CASE 
          WHEN c.reporting_currency = 'TWD' THEN (fs.data->>'revenue')::bigint / 30.0
          ELSE (fs.data->>'revenue')::bigint
        END as revenue_usd,
        CASE 
          WHEN c.reporting_currency = 'TWD' THEN (fs.data->>'ebitda')::bigint / 30.0
          ELSE (fs.data->>'ebitda')::bigint
        END as ebitda_usd,
        CASE 
          WHEN c.reporting_currency = 'TWD' THEN (fs.data->>'netIncome')::bigint / 30.0
          ELSE (fs.data->>'netIncome')::bigint
        END as net_income_usd,
        (fs.data->>'eps')::numeric as eps,
        (fs.data->>'weightedAverageShsOut')::bigint as shares_outstanding
      FROM financial_statements fs
      JOIN companies c ON fs.company_id = c.id
      WHERE fs.statement_type = 'income'
        AND fs.data IS NOT NULL
        AND (fs.data->>'revenue') IS NOT NULL
      ORDER BY fs.company_id, fs.period_end, fs.period_type, fs.created_at DESC
    )
    SELECT 
      *,
      -- Calculate margins
      CASE 
        WHEN revenue_usd > 0 THEN (ebitda_usd / revenue_usd * 100)
        ELSE NULL 
      END as ebitda_margin,
      CASE 
        WHEN revenue_usd > 0 THEN (net_income_usd / revenue_usd * 100)
        ELSE NULL 
      END as net_margin
    FROM clean_financials
    WHERE revenue_usd IS NOT NULL;
    
    -- Create indexes
    CREATE INDEX idx_financial_summary_ticker_period ON financial_summary (ticker, period_type, period_end DESC);
    CREATE INDEX idx_financial_summary_period_end ON financial_summary (period_end DESC);
    """
    
    # Execute via raw SQL since apply_migration isn't available
    result = supabase.rpc('exec_sql', {'sql': query}).execute()
    print("✅ Created financial_summary table")
    
except Exception as e:
    print(f"❌ Error creating summary table: {e}")
    print("Will create via direct SQL execution...")

# Test the new table
try:
    result = supabase.table('financial_summary') \
        .select('ticker, period_end, revenue_usd') \
        .eq('ticker', 'AAPL') \
        .eq('period_type', 'annual') \
        .order('period_end') \
        .execute()
    
    print(f"\n✅ AAPL annual data in financial_summary: {len(result.data)} records")
    for row in result.data[-5:]:  # Last 5 years
        revenue_b = row['revenue_usd'] / 1e9 if row['revenue_usd'] else 0
        print(f"   {row['period_end']}: ${revenue_b:.1f}B")
        
except Exception as e:
    print(f"❌ Error testing summary table: {e}")
