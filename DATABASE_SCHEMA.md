# TDB Database Schema & Data Inventory

## Database Overview
- **Database**: Supabase PostgreSQL
- **URL**: oszqfdvozfojbvunerdw.supabase.co
- **Total Companies**: 27
- **Data Range**: 2015-2025
- **Latest Data**: June 30, 2025

## 📊 Database Structure

```
┌─────────────────────────────────────────────────────────┐
│                    TDB DATABASE                          │
├─────────────────────────────────────────────────────────┤
│                                                          │
│  ┌──────────────────┐    ┌─────────────────────────┐   │
│  │   COMPANIES      │───>│  FINANCIAL_STATEMENTS   │   │
│  │   (Table)        │    │      (Table)            │   │
│  └──────────────────┘    └─────────────────────────┘   │
│           │                          │                   │
│           │                          │                   │
│           ▼                          ▼                   │
│  ┌──────────────────────────────────────────────────┐   │
│  │         V_LTM_METRICS_SIMPLE (View)              │   │
│  │     Last Twelve Months Calculated Metrics        │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
│  ┌──────────────────────────────────────────────────┐   │
│  │        MV_FINANCIALS_SIMPLE (Materialized View)  │   │
│  │          Historical Financial Data               │   │
│  └──────────────────────────────────────────────────┘   │
│                                                          │
└─────────────────────────────────────────────────────────┘
```

## 📁 Tables & Views

### 1. **COMPANIES** (Base Table)
Primary company information and metadata

| Column | Type | Description |
|--------|------|-------------|
| **id** | string | Unique identifier |
| **ticker** | string | Stock ticker symbol |
| **name** | string | Company full name |
| **sector** | string | Business sector |
| **industry** | string | Specific industry |
| **price** | float | Current stock price |
| **market_currency** | string | Trading currency |
| **reporting_currency** | string | Financial reporting currency |
| **description** | string | Company description |
| **is_actively_trading** | boolean | Trading status |
| **created_at** | timestamp | Record creation date |
| **updated_at** | timestamp | Last update date |

### 2. **FINANCIAL_STATEMENTS** (Table)
Quarterly and annual financial data

| Column | Type | Description |
|--------|------|-------------|
| **id** | string | Unique identifier |
| **company_id** | string | Links to companies.id |
| **period_end** | date | Financial period end date |
| **period_type** | string | 'Q' (quarterly) or 'Y' (yearly) |
| **statement_type** | string | Type of statement |
| **revenue** | float | Total revenue |
| **net_income** | float | Net income |
| **ebitda** | float | EBITDA |
| **eps** | float | Earnings per share |
| **calendar_year** | integer | Calendar year |
| **reported_currency** | string | Original currency |
| **usd_conversion_rate** | float | USD conversion rate |
| **data** | jsonb | Complete financial data |

### 3. **V_LTM_METRICS_SIMPLE** (View)
Real-time calculated Last Twelve Months metrics

| Column | Type | Description |
|--------|------|-------------|
| **ticker** | string | Stock ticker |
| **name** | string | Company name |
| **price** | float | Current stock price |
| **mkt_cap** | float | Market capitalization |
| **ltm_revenue** | float | LTM total revenue |
| **ltm_net_income** | float | LTM net income |
| **ltm_ebitda** | float | LTM EBITDA |
| **ltm_eps** | float | LTM earnings per share |
| **pe_ratio_ltm** | float | Price/Earnings ratio |
| **price_to_sales_ltm** | float | Price/Sales ratio |
| **ebitda_margin_ltm** | float | EBITDA margin % |
| **net_margin_ltm** | float | Net profit margin % |
| **quarters_count** | integer | Quarters in calculation |
| **latest_period** | date | Most recent data date |

### 4. **MV_FINANCIALS_SIMPLE** (Materialized View)
Pre-aggregated historical financial data for performance

| Column | Type | Description |
|--------|------|-------------|
| **ticker** | string | Stock ticker |
| **period_end** | date | Period end date |
| **revenue** | float | Period revenue |
| **net_income** | float | Period net income |
| **ebitda** | float | Period EBITDA |
| **eps** | float | Period EPS |
| **gross_profit** | float | Gross profit |
| **operating_income** | float | Operating income |
| **shares_outstanding** | float | Share count |
| Additional balance sheet and cash flow items when available |

## 📈 Available Data by Company

### Complete Data Available for All 27 Companies:

#### **Technology Sector** (7 companies)
- **AAPL** (Apple Inc.)
- **MSFT** (Microsoft Corporation)
- **GOOGL** (Alphabet Inc.)
- **NVDA** (NVIDIA Corporation)
- **META** (Meta Platforms Inc.)
- **CRM** (Salesforce Inc.)
- **TSM** (Taiwan Semiconductor)

#### **Financial Services** (5 companies)
- **JPM** (JPMorgan Chase)
- **BRK.B** (Berkshire Hathaway)
- **MA** (Mastercard)
- **V** (Visa Inc.)
- **GS** (Goldman Sachs)

#### **Consumer** (6 companies)
- **AMZN** (Amazon.com Inc.)
- **HD** (The Home Depot)
- **WMT** (Walmart Inc.)
- **TSLA** (Tesla Inc.)
- **KO** (Coca-Cola Company)
- **PG** (Procter & Gamble)

#### **Healthcare** (3 companies)
- **JNJ** (Johnson & Johnson)
- **UNH** (UnitedHealth Group)
- **PFE** (Pfizer Inc.)

#### **Energy** (2 companies)
- **CVX** (Chevron Corporation)
- **XOM** (Exxon Mobil)

#### **Industrials** (2 companies)
- **BA** (Boeing Company)
- **CAT** (Caterpillar Inc.)

#### **Communication Services** (2 companies)
- **DIS** (Walt Disney Company)
- **NFLX** (Netflix Inc.)

## 📊 Data Points Available Per Company

### Financial Metrics (Quarterly & LTM)
- Revenue
- Net Income
- EBITDA
- Earnings Per Share (EPS)
- Gross Profit
- Operating Income

### Market Data
- Stock Price (current)
- Market Capitalization
- Trading Volume (average)
- Price/Earnings Ratio
- Price/Sales Ratio

### Financial Ratios & Margins
- EBITDA Margin
- Net Profit Margin
- Gross Margin
- Operating Margin

### Balance Sheet Items (when available)
- Total Assets
- Total Liabilities
- Total Debt
- Cash & Equivalents
- Shareholders' Equity

### Cash Flow Items (when available)
- Operating Cash Flow
- Free Cash Flow
- Capital Expenditures

## 🔄 Data Freshness

| Metric | Status |
|--------|--------|
| **Latest Financial Data** | Q2 2025 (June 30, 2025) |
| **Historical Data Range** | 2015 - 2025 |
| **Average Quarters per Company** | 83 quarters |
| **Maximum Historical Quarters** | 116 quarters |
| **Data Completeness** | 100% (all companies have 4 quarters for LTM) |

## 🔍 Key Features

1. **Multi-Currency Support**
   - Automatic USD conversion for international companies
   - TSM data converted from TWD to USD

2. **Real-time LTM Calculations**
   - Dynamic calculation of trailing twelve months metrics
   - Automatic handling of missing quarters

3. **Performance Optimization**
   - Materialized views for fast historical queries
   - Indexed on ticker and period_end

4. **Data Quality**
   - Validated financial data
   - Consistent period alignment
   - Automated data quality checks

## 📝 Sample Queries

### Get current metrics for a company:
```sql
SELECT * FROM v_ltm_metrics_simple 
WHERE ticker = 'AAPL';
```

### Get historical quarterly data:
```sql
SELECT * FROM mv_financials_simple 
WHERE ticker = 'MSFT' 
ORDER BY period_end DESC;
```

### Compare companies by sector:
```sql
SELECT ticker, name, ltm_revenue, ebitda_margin_ltm 
FROM v_ltm_metrics_simple 
WHERE sector = 'Technology' 
ORDER BY ltm_revenue DESC;
```

## 🚀 API Endpoints

The data is accessible via:
1. **Supabase REST API** (Direct database access)
2. **Express Server** (localhost:3001)
   - `/api/companies` - List all companies
   - `/api/charts/peer-comparison` - Compare multiple companies
   - `/api/charts/historical-trends` - Historical data charts

## 📖 Notes

- All financial data is in USD (millions)
- Quarters are aligned to calendar periods
- LTM metrics require 4 complete quarters
- Some balance sheet items may be null for certain companies
- Data is refreshed periodically from financial APIs