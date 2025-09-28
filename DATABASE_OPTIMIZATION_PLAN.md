# Database Optimization Plan for TDB Financial Analytics

## 🔍 Current Performance Analysis

### Query Performance Results:
1. **Historical Trends Query** (5 companies, 2 years quarterly)
   - Average: **276ms** ❌ (Target: <150ms)
   - Min: 98ms, Max: 628ms
   - Records: 86
   - **Issue**: High variance suggests missing indexes

2. **LTM Metrics Query** (10 companies)
   - Average: **101ms** ✅
   - Records: 10
   - **Status**: Acceptable performance

3. **Market Data Query** 
   - **Error**: Column structure mismatch
   - **Issue**: Schema inconsistency

4. **Segment Data Query** (1 company, 3 years)
   - Average: **124ms** ✅
   - Records: 10
   - **Status**: Good performance

5. **Complex Join Query**
   - **Error**: Missing view `v_ltm_metrics_with_ratios`
   - **Issue**: Incomplete view creation

## 🎯 Key Database Issues Identified

1. **Missing Indexes**: The historical trends query shows high variance (98ms-628ms), indicating the query planner is not using optimal execution paths
2. **Schema Inconsistencies**: Market data table has different column names than expected
3. **Missing Views**: Some expected views don't exist
4. **No Query Caching**: First query takes 600ms+, subsequent queries ~100ms

## 💡 Optimization Strategy

### Phase 1: Critical Index Creation
```sql
-- 1. Composite index for historical data queries (MOST CRITICAL)
CREATE INDEX CONCURRENTLY idx_mv_financials_composite 
ON mv_financials_simple(ticker, period_type, period_end DESC)
WHERE ticker IS NOT NULL;

-- 2. Partial indexes for common filter patterns
CREATE INDEX CONCURRENTLY idx_mv_financials_quarterly 
ON mv_financials_simple(ticker, period_end DESC)
WHERE period_type = 'quarterly';

CREATE INDEX CONCURRENTLY idx_mv_financials_annual 
ON mv_financials_simple(ticker, period_end DESC)
WHERE period_type = 'annual';
```

### Phase 2: Market Data Optimization
```sql
-- Check actual column names first
SELECT column_name 
FROM information_schema.columns 
WHERE table_name = 'market_data';

-- Then create appropriate index (adjust column names as needed)
CREATE INDEX CONCURRENTLY idx_market_data_lookup 
ON market_data(symbol, date DESC) -- or (ticker, date) depending on schema
INCLUDE (close, volume);
```

### Phase 3: Materialized View Optimization
```sql
-- Refresh materialized view with concurrency
REFRESH MATERIALIZED VIEW CONCURRENTLY mv_financials_simple;

-- Create unique index to enable concurrent refresh
CREATE UNIQUE INDEX idx_mv_financials_unique 
ON mv_financials_simple(ticker, period_type, period_end);

-- Schedule automatic refresh (using pg_cron if available)
SELECT cron.schedule('refresh-financials-mv', '0 */6 * * *', 
  'REFRESH MATERIALIZED VIEW CONCURRENTLY mv_financials_simple;');
```

### Phase 4: Query Statistics & Optimization
```sql
-- Update table statistics for query planner
ANALYZE mv_financials_simple;
ANALYZE market_data;
ANALYZE segment_data;
ANALYZE companies;

-- Enable query performance tracking
ALTER SYSTEM SET track_activities = on;
ALTER SYSTEM SET track_counts = on;
ALTER SYSTEM SET track_functions = on;
ALTER SYSTEM SET track_io_timing = on;

-- Check slow queries
SELECT query, mean_exec_time, calls
FROM pg_stat_statements
WHERE mean_exec_time > 150
ORDER BY mean_exec_time DESC
LIMIT 10;
```

### Phase 5: Connection Pooling & Caching
1. **Enable Connection Pooling in Supabase**:
   - Go to Supabase Dashboard > Settings > Database
   - Enable Connection Pooling
   - Use pooled connection string for better performance

2. **Consider Partitioning for Large Tables**:
```sql
-- If market_data has millions of rows, partition by date
CREATE TABLE market_data_new (LIKE market_data) 
PARTITION BY RANGE (date);

CREATE TABLE market_data_2024 
PARTITION OF market_data_new 
FOR VALUES FROM ('2024-01-01') TO ('2025-01-01');

-- Migrate data and swap tables
```

## 📊 Expected Performance Improvements

After implementing these optimizations:
- Historical queries: 276ms → **<100ms** (73% improvement)
- First-query latency: 600ms → **<150ms** (75% improvement)
- Overall average response: ~200ms → **<100ms** (50% improvement)

## 🚀 Implementation Priority

1. **IMMEDIATE** (Do now):
   - Create composite indexes on mv_financials_simple
   - Analyze all tables

2. **HIGH** (Within 24 hours):
   - Fix market_data schema issues
   - Create missing views
   - Enable connection pooling

3. **MEDIUM** (Within 1 week):
   - Implement partitioning for large tables
   - Set up automated maintenance
   - Configure query monitoring

## 📈 Monitoring & Validation

Use this query to monitor performance improvements:
```sql
-- Create performance tracking table
CREATE TABLE IF NOT EXISTS query_performance_log (
    id SERIAL PRIMARY KEY,
    query_name TEXT,
    execution_time_ms INTEGER,
    record_count INTEGER,
    tested_at TIMESTAMP DEFAULT NOW()
);

-- Log performance after each optimization
INSERT INTO query_performance_log (query_name, execution_time_ms, record_count)
VALUES ('historical_trends_5companies_2years', [actual_time], [count]);
```

## 🔧 Next Steps

1. Run the index creation SQL in Phase 1 immediately
2. Verify column names in market_data table
3. Monitor query performance using the dashboard app
4. Consider upgrading to Supabase Pro for better performance limits











