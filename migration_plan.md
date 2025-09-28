# Migration Plan: Delete MVs → Fix ETL → Create New MVs

## Current State
- `mv_financials_simple`: 12/500 companies (bottleneck!)
- `mv_historical_trends`: 1/500 companies (just AAPL)
- ETL incorrectly uses MVs as source data

## Migration Steps

### Phase 1: Delete MVs (NOW)
```sql
-- Run delete_materialized_views.sql in Supabase SQL Editor
DROP MATERIALIZED VIEW IF EXISTS mv_financials_simple CASCADE;
DROP MATERIALIZED VIEW IF EXISTS mv_historical_trends CASCADE;
```

### Phase 2: Fix ETL Scripts
1. **Primary ETL Fix** - Use `complete_analytics_etl.py` which already reads from correct source
2. **Update broken ETLs** (or just ignore them):
   - `03_etl_data_transformation_point_in_time.py` - reads from MV (wrong)
   - `03_etl_data_transformation.py` - reads from MV (wrong)

### Phase 3: Update Web App
The web app queries `mv_financials_simple`. After deletion, update to query from:
- Option A: `financial_statements` directly (slower but works)
- Option B: `company_financials_analytics_daily` (if ETL completed)
- Option C: Create new MV after ETL completes

**Temporary fix for web app:**
```javascript
// In server.js, change:
.from('mv_financials_simple')
// To:
.from('financial_statements')
// Add join for ticker:
.select('*, companies!inner(ticker)')
```

### Phase 4: Run Complete ETL
```bash
python3 complete_analytics_etl.py
```
This will process all 400 companies properly.

### Phase 5: Create NEW Materialized Views (AFTER ETL)
```sql
-- For fast financial queries
CREATE MATERIALIZED VIEW mv_query_cache_financials AS
SELECT 
    fs.*,
    c.ticker,
    c.name,
    c.sector
FROM financial_statements fs
JOIN companies c ON fs.company_id = c.id;

-- For fast analytics queries  
CREATE MATERIALIZED VIEW mv_query_cache_analytics AS
SELECT * FROM company_financials_analytics_daily
WHERE date >= CURRENT_DATE - INTERVAL '2 years';

-- Index them
CREATE INDEX ON mv_query_cache_financials(ticker, period_end DESC);
CREATE INDEX ON mv_query_cache_analytics(ticker, date DESC);
```

## Benefits
1. ✅ Removes confusion about MV purpose
2. ✅ Fixes ETL bottleneck (12 → 400 companies)
3. ✅ Clear naming convention (mv_query_cache_*)
4. ✅ Proper data flow: Raw → ETL → Analytics → MVs

## Risks & Mitigation
- **Risk**: Web app breaks after MV deletion
- **Mitigation**: Update queries to use raw tables temporarily

## Timeline
1. Delete MVs: 5 minutes
2. Update web app: 10 minutes  
3. Run ETL: 30-60 minutes
4. Create new MVs: 10 minutes
5. Total: ~2 hours

## Success Criteria
- [ ] Old MVs deleted
- [ ] ETL processes 400 companies
- [ ] Analytics table has 400 companies
- [ ] Web app still works
- [ ] New MVs created with proper data