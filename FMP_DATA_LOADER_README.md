# FMP Data Loader for Supabase

## Overview

This system loads 20 years of comprehensive financial data for 20 companies from Financial Modeling Prep (FMP) API into your Supabase database. It includes:

- **Financial Statements**: Income statements, balance sheets, cash flows (annual & quarterly)
- **Market Data**: Daily stock prices going back 20 years
- **Metrics**: Financial ratios, key metrics
- **Segment Data**: Product and geographic revenue breakdowns
- **Computed Metrics**: Rolling LTM EBITDA, EV/EBITDA ratios over time

## Architecture

The system uses:
- **Batch Loading**: Efficient bulk endpoints for financial statements by year
- **Rate Limiting**: Built-in rate limit management to respect FMP API limits
- **Queue System**: Database-backed queue for reliable processing
- **Edge Functions**: Secure FMP API proxy to protect your API key

## Data Loading Process

### 1. Start the Full Data Load

The data load has already been initiated with job ID: `1bbf84c4-58e7-41cd-8be8-e665fa5aba80`

To start a new load in the future:
```sql
SELECT start_full_data_load();
```

### 2. Process Batch Items

Run the Python script to process all pending items:

```bash
# Install dependencies
pip install requests

# Run the batch processor
python batch_loader.py
```

The script will:
- Continuously process pending items from the queue
- Handle rate limiting automatically
- Show progress for each processed item
- Stop when all items are complete

### 3. Monitor Progress

Use the SQL queries in `monitor_load_progress.sql` to check status:

```sql
-- Overall progress
SELECT * FROM v_batch_load_progress;

-- Data completeness by year
SELECT * FROM v_data_loading_by_year;

-- Rate limit status
SELECT * FROM v_rate_limit_status;
```

## Processing Order

The system prioritizes efficiency:
1. **Bulk Financial Data** (by year) - Most efficient
2. **Company Profiles** - Basic company data
3. **Historical Prices** - Daily market data
4. **Segment Data** - Revenue breakdowns
5. **Metric Computation** - LTM calculations

## Expected Timeline

For 20 companies × 20 years:
- ~126 bulk operations (financial statements by year)
- ~60 company-specific operations
- ~1 final computation task

Total: ~187 API calls, which should take approximately 10-15 minutes depending on rate limits.

## Rate Limits

The system respects FMP rate limits:
- Bulk endpoints: 30/min, 600/hour, 10,000/day
- Regular endpoints: 300/min, 3,000/hour, 25,000/day

## Troubleshooting

### If Processing Stops

1. Check for failed items:
```sql
SELECT * FROM batch_load_items 
WHERE status = 'failed' 
ORDER BY created_at DESC;
```

2. Check rate limit status:
```sql
SELECT * FROM v_rate_limit_status;
```

3. Restart the Python script - it will pick up where it left off

### Manual Processing

To manually process a specific type:
```bash
curl -X POST https://oszqfdvozfojbvunerdw.supabase.co/functions/v1/fmp-batch-loader \
  -H "Authorization: Bearer YOUR_ANON_KEY" \
  -H "Content-Type: application/json" \
  -d '{"action": "fetch_historical_prices", "ticker": "AAPL"}'
```

## Data Validation

After loading completes, verify data:

```sql
-- Check all companies have data
SELECT * FROM v_sample_companies_status;

-- Verify historical coverage
SELECT * FROM v_data_loading_by_year;

-- Sample some computed metrics
SELECT * FROM v_metric_time_series 
WHERE ticker = 'AAPL' 
ORDER BY date DESC 
LIMIT 10;
```

## Next Steps

Once data is loaded:
1. Set up automated daily updates using pg_cron
2. Build your web application to query the data
3. Add more companies as needed
4. Configure alerts for data freshness
