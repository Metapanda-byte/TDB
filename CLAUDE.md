# TDB Database Documentation & Context

## 🎯 Quick Data Location Guide

### Where to Find What
| Data Type | Table | Key Info |
|-----------|-------|----------|
| **Segment Revenue** | `segment_data` | Annual only, requires company_id not ticker |
| **EV/EBITDA Daily** | `company_financials_analytics_daily` | 1257 AAPL records (2020-2024) |
| **EV/EBITDA Weekly** | `company_financials_analytics_weekly` | Use for 2-5Y queries |
| **EV/EBITDA Monthly** | `company_financials_analytics_monthly` | Use for 5Y+ queries |
| **Market Prices** | `market_data_daily` | Ticker-based, USD normalized |
| **Raw Financials** | `mv_financials_simple` | Source data, requires transformations |
| **Company Metadata** | `companies` | Contains company_id for segment joins |

### Critical IDs
- **AAPL company_id**: `2a3912e3-9752-4b2b-8a7d-c48232a71bad`
- **Fiscal Year End**: AAPL = September (month 9)

## 🏗️ Data Architecture

### Three-Tier System
```
RAW DATA → ETL PROCESSING → ANALYTICS TABLES → AGGREGATION TABLES
  ↓           ↓                ↓                  ↓
mv_financials  Point-in-Time   Daily/Quarter    Weekly/Monthly
market_data    Calculations     /Annual          Aggregates
segment_data   FX Conversion    No JOINs         Fast Queries
```

### Data Flow Rules
1. **Raw Data** (`mv_financials_simple`, `market_data`, `segment_data`)
   - Never modify directly
   - All data enters here first
   - May contain nulls, duplicates, inconsistencies

2. **Staged Data** (market_data_daily)
   - First transformation: company_id → ticker
   - Currency conversion to USD
   - Data validation applied

3. **Analytics Layer** (`company_financials_analytics_*`)
   - Point-in-time accuracy enforced
   - Pre-calculated ratios (EV/EBITDA, P/E)
   - LTM calculations using historical data only
   - No JOINs required for queries

4. **Aggregation Layer** (weekly/monthly)
   - Pre-aggregated for long timeframes
   - Optimized for chart queries
   - Auto-selected by smart router

## 📊 ETL Pipeline Documentation

### Current ETL Pipelines

#### 1. Daily Analytics ETL (`03_etl_data_transformation_point_in_time.py`)
- **Purpose**: Create point-in-time accurate daily metrics
- **Schedule**: Run daily after market close
- **Key Logic**:
  ```python
  For each market_date:
    1. Find 4 most recent quarters ≤ market_date
    2. Calculate LTM metrics (sum of 4 quarters)
    3. Calculate ratios using market_date price
    4. Store with financial_data_as_of_date
  ```
- **Critical**: Must maintain point-in-time accuracy

#### 2. Aggregation ETL (`07_aggregation_etl.py`)
- **Purpose**: Create weekly/monthly aggregates
- **Schedule**: Run after daily ETL completes
- **Dependencies**: Requires daily data to be complete
- **NaN Handling**: Uses safe_float() to handle infinity/NaN

### Adding New Data - Checklist

When adding new columns or data sources:

1. **Raw Data Stage**
   ```sql
   -- Add to appropriate raw table or create new one
   ALTER TABLE mv_financials_simple ADD COLUMN new_metric DECIMAL(15,2);
   ```

2. **Update Data Catalog**
   ```sql
   UPDATE data_catalog 
   SET key_metrics = array_append(key_metrics, 'new_metric'),
       all_columns = array_append(all_columns, 'new_metric')
   WHERE table_name = 'mv_financials_simple';
   ```

3. **Document Column**
   ```sql
   INSERT INTO column_metadata (table_name, column_name, description, calculation_logic)
   VALUES ('mv_financials_simple', 'new_metric', 'Description here', 'Calculation if any');
   ```

4. **Update ETL Pipeline**
   ```python
   # In ETL, add transformation logic
   analytics_df['new_metric_ratio'] = analytics_df['new_metric'] / analytics_df['revenue']
   ```

5. **Add Data Quality Rules**
   ```sql
   INSERT INTO data_quality_rules (rule_name, table_name, rule_sql, severity)
   VALUES ('new_metric_not_null', 'company_financials_analytics_daily',
           'SELECT COUNT(*) FROM company_financials_analytics_daily WHERE new_metric IS NULL',
           'warning');
   ```

6. **Update Lineage**
   ```sql
   INSERT INTO data_lineage (pipeline_name, source_table, destination_table, transformation_logic)
   VALUES ('daily_analytics', 'mv_financials_simple', 'company_financials_analytics_daily',
           'new_metric transformed with formula X');
   ```

## 🔍 Common Query Patterns

### Get Segment Revenue
```python
# WRONG - segment_data uses company_id not ticker
result = supabase.table('segment_data').select('*').eq('ticker', 'AAPL')  # ❌

# RIGHT
result = supabase.table('segment_data').select('*').eq('company_id', '2a3912e3-9752-4b2b-8a7d-c48232a71bad')  # ✅
```

### Query by Timeframe (Smart Router)
```python
timeframe_to_table = {
    '≤1Y': 'company_financials_analytics_daily',
    '2-5Y': 'company_financials_analytics_weekly',  
    '5Y+': 'company_financials_analytics_monthly'
}
```

### Point-in-Time Accuracy
```python
# For historical P/E on 2020-08-20, only use financials available by that date
# The ETL handles this automatically in ltm_revenue_pit, ltm_ebitda_pit fields
```

## 🚨 Critical Business Rules

1. **Fiscal Year Alignment**: Companies have different fiscal year ends
   - AAPL: September (Q4 = Jul-Sep)
   - MSFT: June (Q4 = Apr-Jun)
   - Must normalize for peer comparisons

2. **Currency Normalization**: All values converted to USD using fx_rates_current

3. **Point-in-Time Accuracy**: Never use future data for historical calculations
   - Each daily record has `financial_data_as_of_date` showing which quarter was used

4. **Statement Type Filtering**: Income statements only for revenue/profit metrics
   ```python
   .eq('statement_type', 'income')  # Critical for avoiding duplicates
   ```

5. **Pagination Handling**: Supabase returns max 1000 records by default
   ```python
   # Must paginate for full dataset
   while True:
       result = supabase.table('table').select('*').range(offset, offset + 1000)
       if len(result.data) < 1000: break
       offset += 1000
   ```

## 🛠️ Maintenance Tasks

### Daily
- Run daily analytics ETL after market close
- Run aggregation ETL after daily completes
- Check data quality dashboard

### Weekly  
- Update data catalog statistics: `SELECT update_catalog_stats();`
- Review ETL run history for failures

### Monthly
- Validate data lineage: `SELECT * FROM validate_lineage('daily_analytics');`
- Review and update column metadata
- Check for deprecated columns

### Quarterly
- Load new segment data when 10-K/10-Q released
- Update fiscal calendar mappings
- Review and optimize slow queries

## 📈 Performance Optimization

### Current Performance
- Daily queries: ~100-200ms
- Weekly queries: ~85-120ms  
- Monthly queries: ~80-100ms

### Optimization Levers
1. **Indexes**: Already on (ticker, date) pairs
2. **Partitioning**: Consider for tables >10M rows
3. **Materialized Views**: For complex calculations
4. **Caching**: Redis for frequently accessed data

## 🔒 Data Quality Monitoring

### Key Metrics to Track
```sql
-- Completeness
SELECT table_name, 
       COUNT(*) as total_records,
       SUM(CASE WHEN ev_ebitda IS NULL THEN 1 ELSE 0 END) as null_ev_ebitda
FROM company_financials_analytics_daily
GROUP BY table_name;

-- Freshness  
SELECT MAX(date) as latest_date,
       CURRENT_DATE - MAX(date) as days_behind
FROM company_financials_analytics_daily;

-- Accuracy (Point-in-time check)
SELECT COUNT(*) as violations
FROM company_financials_analytics_daily
WHERE date < financial_data_as_of_date;  -- Should be 0
```

## 🚀 Scaling Considerations

### Current Scale (Verified 2024-01-22)
- 500 companies (S&P 500 complete)
- 633,089 market data records (499 tickers)
- 259,629 daily analytics records (365 tickers)
- 15,204 financial statements (400 companies)
- 365 companies with complete data pipelines

### Ready for Scale
- ✅ No JOINs in analytics queries
- ✅ Ticker-based lookups (not company_id)
- ✅ Pre-aggregated tables for long timeframes
- ✅ Point-in-time accuracy maintained
- ✅ Data catalog for discovery

### To Scale Further
1. **Partition large tables** by year or ticker
2. **Add read replicas** for analytics queries
3. **Implement CDC** (Change Data Capture) for real-time updates
4. **Use columnar storage** for historical data
5. **Add data versioning** for audit trail

## 📝 Version History

- **v1.0**: Initial schema with daily analytics
- **v2.0**: Added point-in-time accuracy
- **v3.0**: Implemented 3-tier aggregation system
- **v4.0**: Added data governance and catalog (current)

## 🔬 Data Verification Methodology

### Systematic Verification Process
To avoid analytical errors and ensure accurate data audits:

1. **Never Use Assumptions** - Always verify with actual database queries
2. **Handle Pagination Properly** - Supabase limits to 1000 records by default
3. **Cross-Verify Results** - Check analytics against source data linkage
4. **Sample Representative Data** - Don't rely on first N records
5. **Log All Steps** - Document each verification step with timestamps

### Verification Script
```bash
# Use systematic_data_verification.py for comprehensive audits
python3 systematic_data_verification.py
```

### Common Verification Mistakes to Avoid
1. **Incomplete Pagination**: Only getting first 1000 records
2. **Sampling Bias**: Using LIMIT without random sampling  
3. **Logical Inconsistencies**: Not cross-checking related metrics
4. **Assumption-Based Analysis**: Making claims without verification

### Verified Data State (Last Updated: 2024-01-22)
- ✅ 365 companies with complete analytics pipelines
- ✅ 499/500 companies with market data
- ✅ 400/500 companies with financial data
- ✅ 100% source data verification for analytics

## 🆘 Troubleshooting

### Common Issues

1. **"No AAPL data found"**
   - Check ticker vs company_id requirement
   - Verify data exists: `SELECT DISTINCT ticker FROM [table_name]`

2. **"Query too slow"**
   - Check if using correct aggregation tier
   - Verify indexes exist
   - Consider pagination for large results

3. **"NaN/Inf in JSON"**
   - ETL needs safe_float() wrapper
   - Check for division by zero
   - Validate volatility calculations

4. **"Missing segment data"**
   - Currently only 2024 data loaded
   - Need to load historical 10-K data

## 📞 Quick Commands

```bash
# Run daily ETL
python3 03_etl_data_transformation_point_in_time.py

# Run aggregation ETL  
python3 07_aggregation_etl.py

# Test query performance
python3 08_smart_query_router.py

# Update catalog stats
psql -c "SELECT update_catalog_stats();"

# Check data quality
psql -c "SELECT * FROM data_discovery;"
```

---
Last Updated: 2024-01-22
Next Review: Monthly
Owner: TDB Team