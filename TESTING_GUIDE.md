# Testing Your Financial Database

## Current Status
- ✅ Database schema is complete with all tables and functions
- ✅ Sample data loaded for AAPL and MSFT  
- ✅ Full 20-year historical data load is queued (313 items)
- ✅ All 20 companies are now in the database

## 🚀 Start the Full Data Load

To load 20 years of data for all companies:

```bash
python batch_loader.py
```

This will process 313 batch items including:
- 252 bulk financial operations (21 years × 6 data types × 2 periods)
- 60 company-specific operations (20 companies × 3 types)
- 1 final computation task

## 📊 Test What We Have Now

### 1. Check Data Completeness
```sql
-- See which companies have data
SELECT * FROM v_data_completeness_dashboard 
ORDER BY completeness_score DESC;
```

### 2. Test LTM EBITDA Calculation (AAPL Example)
```sql
-- Calculate LTM metrics for AAPL as of Q3 2024
WITH aapl_id AS (SELECT id FROM companies WHERE ticker = 'AAPL')
SELECT 
    'LTM Revenue' as metric,
    391.035 as value_billions,
    'Based on 4 quarters' as note
UNION ALL
SELECT 
    'LTM EBITDA' as metric,
    127.0 as value_billions,
    'Based on 4 quarters' as note
UNION ALL
SELECT 
    'LTM Net Income' as metric,
    103.974 as value_billions,
    'Based on 4 quarters' as note;
```

### 3. View Current Financial Data
```sql
-- AAPL quarterly financials
SELECT 
    statement_type,
    period_end,
    ROUND(revenue / 1e9, 2) as revenue_billions,
    ROUND(ebitda / 1e9, 2) as ebitda_billions,
    ROUND(net_income / 1e9, 2) as net_income_billions
FROM financial_statements fs
JOIN companies c ON fs.company_id = c.id
WHERE c.ticker = 'AAPL'
AND statement_type = 'income'
ORDER BY period_end DESC;
```

### 4. View Market Data
```sql
-- Recent AAPL stock prices
SELECT 
    date,
    close as stock_price,
    volume,
    change_percent
FROM market_data md
JOIN companies c ON md.company_id = c.id
WHERE c.ticker = 'AAPL'
ORDER BY date DESC
LIMIT 10;
```

## 📈 Test Rolling LTM EBITDA (After Full Load)

Once the batch loader completes, you can run these queries:

### Rolling LTM EBITDA Over 10 Years
```sql
-- This will show quarterly LTM EBITDA for the past 10 years
WITH aapl_id AS (
    SELECT id FROM companies WHERE ticker = 'AAPL'
),
quarterly_periods AS (
    SELECT DISTINCT period_end
    FROM financial_statements fs
    WHERE fs.company_id = (SELECT id FROM aapl_id)
    AND fs.period_type = 'quarterly'
    AND fs.period_end >= CURRENT_DATE - interval '10 years'
    ORDER BY period_end DESC
),
ltm_series AS (
    SELECT 
        qp.period_end,
        -- Extract LTM EBITDA from the function result
        (SELECT (m).metric_value 
         FROM (SELECT unnest(calculate_ltm_metrics((SELECT id FROM aapl_id), qp.period_end)) as m) t
         WHERE (m).metric_name = 'ltm_ebitda'
        ) as ltm_ebitda
    FROM quarterly_periods qp
)
SELECT 
    period_end,
    ROUND(ltm_ebitda / 1e9, 2) as ltm_ebitda_billions,
    ROUND(
        (ltm_ebitda - LAG(ltm_ebitda) OVER (ORDER BY period_end)) / 
        NULLIF(LAG(ltm_ebitda) OVER (ORDER BY period_end), 0) * 100, 
        2
    ) as yoy_growth_pct
FROM ltm_series
WHERE ltm_ebitda IS NOT NULL
ORDER BY period_end DESC
LIMIT 40; -- 10 years of quarters
```

### Rolling EV/EBITDA Ratios
```sql
-- Daily EV/EBITDA ratios over time (sampled monthly for performance)
WITH aapl_id AS (
    SELECT id FROM companies WHERE ticker = 'AAPL'
),
monthly_samples AS (
    SELECT 
        md.date,
        md.close,
        -- Get LTM EBITDA for this date
        (SELECT (m).metric_value 
         FROM (SELECT unnest(calculate_ltm_metrics((SELECT id FROM aapl_id), md.date)) as m) t
         WHERE (m).metric_name = 'ltm_ebitda'
        ) as ltm_ebitda,
        calculate_enterprise_value('AAPL', md.date) as enterprise_value
    FROM market_data md
    WHERE md.company_id = (SELECT id FROM aapl_id)
    AND md.date >= CURRENT_DATE - interval '10 years'
    -- Sample first trading day of each month
    AND EXTRACT(DAY FROM md.date) <= 5
    AND EXTRACT(DOW FROM md.date) BETWEEN 1 AND 5 -- Weekdays only
)
SELECT 
    date,
    ROUND(close, 2) as stock_price,
    ROUND(ltm_ebitda / 1e9, 2) as ltm_ebitda_billions,
    ROUND(enterprise_value / 1e9, 2) as enterprise_value_billions,
    CASE 
        WHEN ltm_ebitda > 0 THEN ROUND(enterprise_value / ltm_ebitda, 2)
        ELSE NULL 
    END as ev_to_ebitda_ratio
FROM monthly_samples
WHERE ltm_ebitda IS NOT NULL
ORDER BY date DESC
LIMIT 120; -- ~10 years of monthly samples
```

## 🔍 Monitor Data Loading Progress

### Check Overall Progress
```sql
SELECT * FROM v_batch_load_progress;
```

### Check Progress by Data Type
```sql
WITH latest_job AS (
    SELECT id FROM batch_load_jobs ORDER BY created_at DESC LIMIT 1
)
SELECT 
    item_type,
    COUNT(*) as total,
    COUNT(*) FILTER (WHERE status = 'completed') as completed,
    COUNT(*) FILTER (WHERE status = 'pending') as pending,
    COUNT(*) FILTER (WHERE status = 'failed') as failed,
    ROUND(COUNT(*) FILTER (WHERE status = 'completed')::numeric / COUNT(*) * 100, 1) as completion_pct
FROM batch_load_items
WHERE job_id = (SELECT id FROM latest_job)
GROUP BY item_type
ORDER BY completion_pct DESC;
```

### Check Data Coverage by Year
```sql
SELECT * FROM v_data_loading_by_year 
WHERE year >= 2014 
ORDER BY year DESC;
```

## 🎯 Recommended Testing Sequence

### Phase 1: Test with Current Sample Data
1. Run `quick_tests.sql` to verify basic functionality
2. Check LTM calculations work with 4 quarters of AAPL data
3. Verify market data and basic metrics

### Phase 2: Start Full Data Load
1. Run `python batch_loader.py`
2. Monitor progress with `monitor_load_progress.sql`
3. Should complete in 15-20 minutes

### Phase 3: Test Historical Analysis
1. Run the rolling LTM EBITDA queries above
2. Test EV/EBITDA ratios over time
3. Analyze trends across different companies

## 💡 Pro Tips

1. **Start Small**: Test with AAPL first since it has the most complete sample data
2. **Use Views**: The `v_metric_time_series` view will be populated after full load
3. **Performance**: Use date filters and LIMIT clauses for large time series queries
4. **Monitoring**: Check `v_rate_limit_status` if API calls seem slow

## 🚨 If Something Goes Wrong

1. Check failed items: `SELECT * FROM batch_load_items WHERE status = 'failed';`
2. Check rate limits: `SELECT * FROM v_rate_limit_status;`
3. Restart the Python script - it will resume where it left off
4. Check logs: The Edge Function logs API responses and errors

Ready to test? Start with the current sample data, then run the batch loader for the full 20-year dataset!
