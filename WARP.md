# WARP.md

This file provides guidance to WARP (warp.dev) when working with code in this repository.

## Repository Overview

TDB is a comprehensive financial database and analytics system built on Supabase (PostgreSQL) with a Python ETL pipeline and Node.js web application. It contains financial data for 500+ companies with real-time analytics capabilities.

## Core Development Commands

### Python ETL Pipeline
```bash
# Run daily analytics ETL (point-in-time accuracy)
python3 03_etl_data_transformation_point_in_time.py

# Run aggregation ETL for performance optimization
python3 07_aggregation_etl.py

# Test smart query routing performance
python3 08_smart_query_router.py

# Comprehensive data verification
python3 systematic_data_verification.py

# Run data governance and quality checks
python3 11_data_governance_enforcer.py

# Monitor pipeline status
python3 pipeline_monitor.py
```

### Database Operations
```bash
# Check database status and performance
python3 check_database_status.py

# Run comprehensive database tests
python3 comprehensive_database_test_fixed.py

# Verify data completeness
python3 accurate_data_audit.py

# Update catalog statistics (PostgreSQL)
psql -c "SELECT update_catalog_stats();"
```

### Web Application (ECharts Dashboard)
```bash
# Navigate to web app directory
cd echarts-financial-app

# Install dependencies (if needed)
npm install

# Start development server
npm run dev
# OR
./run_app.sh

# Production server
npm start
```

### Testing Commands
```bash
# Performance testing
python3 comprehensive_performance_tests.py
python3 smart_router_performance_tests.py

# Data validation
python3 05_validation_and_testing.py
python3 test_data_availability.py

# Single company analysis
python3 debug_single_company.py
```

## High-Level Architecture

### Three-Tier Data System
```
RAW DATA → ETL PROCESSING → ANALYTICS TABLES → AGGREGATION TABLES
  ↓           ↓                ↓                  ↓
mv_financials  Point-in-Time   Daily/Quarter    Weekly/Monthly
market_data    Calculations     /Annual          Aggregates
segment_data   FX Conversion    No JOINs         Fast Queries
```

### Core Tables & Views
- **companies**: Base company metadata (27 companies)
- **financial_statements**: Raw quarterly/annual financial data
- **v_ltm_metrics_simple**: Real-time LTM calculations (VIEW)
- **mv_financials_simple**: Historical data (MATERIALIZED VIEW)
- **company_financials_analytics_daily**: Point-in-time daily analytics
- **market_data_daily**: Ticker-based market prices (USD normalized)

### ETL Pipeline Architecture
1. **Raw Data Layer**: Never modify directly, contains source data with potential inconsistencies
2. **Staged Data Layer**: First transformation with currency conversion and validation
3. **Analytics Layer**: Point-in-time accurate metrics with pre-calculated ratios
4. **Aggregation Layer**: Pre-aggregated for performance optimization

### Smart Query Router
Automatically selects optimal table based on timeframe:
- `≤1Y`: `company_financials_analytics_daily`
- `2-5Y`: `company_financials_analytics_weekly`
- `5Y+`: `company_financials_analytics_monthly`

## Critical Business Rules

### Point-in-Time Accuracy
All analytics maintain historical accuracy - never use future data for past calculations. Each daily record includes `financial_data_as_of_date` showing which quarter was used.

### Currency Normalization
All financial values converted to USD using `fx_rates_current` table. TSM data specifically converted from TWD (÷30 rate).

### Fiscal Year Alignment
Companies have different fiscal year ends:
- AAPL: September (Q4 = Jul-Sep)
- MSFT: June (Q4 = Apr-Jun)
Must normalize for peer comparisons.

### Data Quality Rules
- **Statement Type Filtering**: Always use `.eq('statement_type', 'income')` for revenue/profit metrics
- **Pagination**: Supabase returns max 1000 records by default - implement pagination for large datasets
- **Company ID vs Ticker**: `segment_data` uses `company_id`, most other tables use `ticker`

## Key Data Locations

| Data Type | Primary Table | Notes |
|-----------|---------------|-------|
| **EV/EBITDA Daily** | `company_financials_analytics_daily` | 1257 AAPL records (2020-2024) |
| **Market Prices** | `market_data_daily` | Ticker-based, USD normalized |
| **Segment Revenue** | `segment_data` | Annual only, requires company_id |
| **LTM Metrics** | `v_ltm_metrics_simple` | Real-time calculated view |
| **Historical Financials** | `mv_financials_simple` | Source data for transformations |

## Common Query Patterns

### Get Company Financial Data
```python
# For daily analytics (performance optimized)
result = supabase.table('company_financials_analytics_daily').select('*').eq('ticker', 'AAPL')

# For LTM metrics (real-time calculated)  
result = supabase.table('v_ltm_metrics_simple').select('*').eq('ticker', 'AAPL')

# For segment data (requires company_id)
result = supabase.table('segment_data').select('*').eq('company_id', '2a3912e3-9752-4b2b-8a7d-c48232a71bad')
```

### Handle Pagination
```python
def get_all_records(table_name, filters=None):
    all_data = []
    offset = 0
    while True:
        query = supabase.table(table_name).select('*').range(offset, offset + 999)
        if filters:
            for key, value in filters.items():
                query = query.eq(key, value)
        result = query.execute()
        all_data.extend(result.data)
        if len(result.data) < 1000:
            break
        offset += 1000
    return all_data
```

## Development Workflow

### Adding New Data Sources
1. Add to appropriate raw table
2. Update `data_catalog` table
3. Document in `column_metadata`
4. Update ETL pipeline transformation logic
5. Add data quality rules
6. Update data lineage tracking

### Performance Optimization
- Use appropriate aggregation level (daily/weekly/monthly)
- Leverage pre-calculated ratios in analytics tables
- Avoid JOINs by using denormalized analytics tables
- Use ticker-based lookups instead of company_id when possible

### Data Quality Monitoring
- Daily: Check ETL completion and data freshness
- Weekly: Update catalog statistics and review failures
- Monthly: Validate data lineage and review metadata
- Quarterly: Load new segment data from 10-K/10-Q filings

## Environment & Configuration

### Database Connection
- **URL**: `https://oszqfdvozfojbvunerdw.supabase.co`
- **Environment Variables**: Check `.env.governance` for configuration

### Key Company IDs
- **AAPL**: `2a3912e3-9752-4b2b-8a7d-c48232a71bad`
- **Fiscal Year Ends**: AAPL=September (month 9), MSFT=June (month 6)

### Performance Benchmarks
- Daily queries: ~100-200ms
- Weekly queries: ~85-120ms  
- Monthly queries: ~80-100ms

## Troubleshooting

### Common Issues
- **"No AAPL data found"**: Check ticker vs company_id requirement
- **"Query too slow"**: Verify correct aggregation tier usage
- **"NaN/Inf in JSON"**: ETL needs `safe_float()` wrapper
- **"Missing segment data"**: Currently only 2024 data loaded

### Data Verification
Always use systematic verification - never assume data completeness:
```bash
python3 systematic_data_verification.py
```

## Current Scale (Verified 2024-01-22)
- **500 companies** (S&P 500 complete)
- **633,089 market data records** (499 tickers)
- **259,629 daily analytics records** (365 tickers)
- **15,204 financial statements** (400 companies)
- **365 companies** with complete data pipelines

## Web Application Features

The ECharts dashboard (`echarts-financial-app/`) provides:
- Interactive financial charts with natural language queries
- Peer comparison and historical trend analysis
- Database stress testing capabilities
- Real-time performance monitoring
- Export functionality and professional styling

Access at: `http://localhost:3001` after running `./run_app.sh`
