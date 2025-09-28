# TDB Database Implementation Plan
## Step-by-Step Migration to Lightning-Fast Architecture

---

## 🎯 **IMPLEMENTATION STRATEGY**

### **Phase 1: Schema Enhancement (Safe Changes)**
- Add new columns to existing tables
- No data loss, backward compatible

### **Phase 2: New Speed Tables**  
- Create optimized analytics tables
- Parallel to existing structure

### **Phase 3: Data Population**
- ETL processes to populate analytics tables
- Validation and testing

### **Phase 4: Performance Optimization**
- Indexes and query optimization
- API endpoint updates

---

## 📋 **DETAILED IMPLEMENTATION STEPS**

### **STEP 1: Enhance Companies Table**
```sql
-- Add new columns to companies table
ALTER TABLE companies 
ADD COLUMN IF NOT EXISTS fiscal_year_end_month INTEGER,
ADD COLUMN IF NOT EXISTS primary_peer_group VARCHAR(50),
ADD COLUMN IF NOT EXISTS secondary_peer_groups JSONB;

-- Update companies with fiscal year data
UPDATE companies SET fiscal_year_end_month = CASE
  WHEN ticker = 'AAPL' THEN 9   -- September
  WHEN ticker = 'MSFT' THEN 6   -- June  
  WHEN ticker = 'WMT' THEN 1    -- January
  WHEN ticker = 'TSLA' THEN 12  -- December
  -- Default to December for most companies
  ELSE 12
END;

-- Update companies with peer groups
UPDATE companies SET primary_peer_group = CASE
  WHEN ticker IN ('JPM', 'BAC', 'WFC', 'C', 'GS') THEN 'mega-banks'
  WHEN ticker IN ('AAPL', 'MSFT', 'GOOGL', 'AMZN', 'META', 'NVDA') THEN 'big-tech'
  WHEN ticker IN ('CVX', 'XOM') THEN 'oil-majors'
  WHEN ticker IN ('HD', 'WMT') THEN 'retail-giants'
  WHEN ticker IN ('JNJ', 'PFE', 'UNH') THEN 'healthcare-large-cap'
  WHEN ticker IN ('DIS', 'NFLX') THEN 'media-entertainment'
  WHEN ticker IN ('BA', 'CAT') THEN 'industrials'
  WHEN ticker IN ('KO', 'PG') THEN 'consumer-staples'
  WHEN ticker IN ('MA', 'V') THEN 'payment-networks'
  ELSE 'diversified'
END;
```

### **STEP 2: Create FX Rates Table**
```sql
-- Create FX rates table
CREATE TABLE fx_rates_current (
  from_currency CHAR(3) NOT NULL,
  to_currency CHAR(3) NOT NULL DEFAULT 'USD',
  rate DECIMAL(10,6) NOT NULL,
  last_updated TIMESTAMP DEFAULT NOW(),
  PRIMARY KEY (from_currency, to_currency)
);

-- Insert initial FX rates
INSERT INTO fx_rates_current (from_currency, to_currency, rate) VALUES
('USD', 'USD', 1.0000),
('EUR', 'USD', 1.0742),
('TWD', 'USD', 0.0333), 
('GBP', 'USD', 1.2654),
('JPY', 'USD', 0.0067),
('CAD', 'USD', 0.7385),
('CHF', 'USD', 1.0891);
```

### **STEP 3: Create Market Data Daily (Speed Table)**
```sql
-- Create ticker-optimized market data table
CREATE TABLE market_data_daily (
  ticker VARCHAR(10) NOT NULL,
  date DATE NOT NULL,
  open_usd DECIMAL(12,4),
  high_usd DECIMAL(12,4),
  low_usd DECIMAL(12,4),
  close_usd DECIMAL(12,4),
  volume BIGINT,
  market_cap_usd DECIMAL(18,2),
  shares_outstanding BIGINT,
  created_at TIMESTAMP DEFAULT NOW(),
  PRIMARY KEY (ticker, date)
);

-- Create indexes for performance
CREATE INDEX idx_market_daily_date ON market_data_daily(date);
CREATE INDEX idx_market_daily_ticker ON market_data_daily(ticker);
```

### **STEP 4: Create Analytics Tables**
```sql
-- Daily analytics table (everything pre-computed)
CREATE TABLE company_financials_analytics_daily (
  ticker VARCHAR(10) NOT NULL,
  date DATE NOT NULL,
  
  -- Point-in-time financials
  financial_data_as_of_date DATE,
  ltm_revenue_pit DECIMAL(15,2),
  ltm_ebitda_pit DECIMAL(15,2),
  ltm_net_income_pit DECIMAL(15,2),
  total_debt_pit DECIMAL(15,2),
  cash_pit DECIMAL(15,2),
  net_debt_pit DECIMAL(15,2),
  
  -- Market data
  price_usd DECIMAL(12,4),
  market_cap_usd DECIMAL(18,2),
  volume BIGINT,
  shares_outstanding BIGINT,
  
  -- Pre-computed ratios
  enterprise_value DECIMAL(18,2),
  ev_ebitda DECIMAL(8,4),
  pe_ratio DECIMAL(8,4),
  price_to_sales DECIMAL(8,4),
  
  -- Stock performance
  stock_return_1d DECIMAL(8,6),
  stock_return_ytd DECIMAL(8,6),
  stock_return_1y DECIMAL(8,6),
  volatility_30d DECIMAL(8,6),
  
  PRIMARY KEY (ticker, date)
);

-- Quarterly analytics table (fiscal + calendar aligned)
CREATE TABLE company_financials_analytics_quarterly (
  ticker VARCHAR(10) NOT NULL,
  period_end DATE NOT NULL,
  
  -- Dual time dimensions
  fiscal_quarter VARCHAR(10),
  fiscal_period VARCHAR(20),
  calendar_quarter VARCHAR(10),
  
  -- Financial metrics (dual currency)
  revenue_original DECIMAL(15,2),
  revenue_usd DECIMAL(15,2),
  ebitda_original DECIMAL(15,2),
  ebitda_usd DECIMAL(15,2),
  net_income_original DECIMAL(15,2),
  net_income_usd DECIMAL(15,2),
  eps_original DECIMAL(8,4),
  eps_usd DECIMAL(8,4),
  reporting_currency CHAR(3),
  
  -- Pre-computed margins
  ebitda_margin DECIMAL(6,4),
  net_margin DECIMAL(6,4),
  gross_margin DECIMAL(6,4),
  
  -- Pre-computed growth rates
  revenue_growth_yoy DECIMAL(8,6),
  revenue_growth_qoq DECIMAL(8,6),
  ebitda_growth_yoy DECIMAL(8,6),
  ebitda_growth_qoq DECIMAL(8,6),
  
  -- LTM calculations
  ltm_revenue_usd DECIMAL(15,2),
  ltm_ebitda_usd DECIMAL(15,2),
  ltm_net_income_usd DECIMAL(15,2),
  ltm_eps_usd DECIMAL(8,4),
  
  -- Segment data
  segment_type VARCHAR(20),
  segment_name VARCHAR(100),
  segment_revenue_usd DECIMAL(15,2),
  segment_percentage DECIMAL(5,2),
  
  -- Market context
  period_end_price_usd DECIMAL(12,4),
  period_end_market_cap_usd DECIMAL(18,2),
  
  PRIMARY KEY (ticker, period_end)
);

-- Annual analytics table (strategic view)
CREATE TABLE company_financials_analytics_annual (
  ticker VARCHAR(10) NOT NULL,
  fiscal_year INTEGER,
  calendar_year INTEGER,
  
  -- Annual financials
  annual_revenue_usd DECIMAL(15,2),
  annual_ebitda_usd DECIMAL(15,2),
  annual_net_income_usd DECIMAL(15,2),
  annual_free_cash_flow_usd DECIMAL(15,2),
  
  -- Annual growth metrics
  revenue_growth_yoy DECIMAL(8,6),
  ebitda_growth_yoy DECIMAL(8,6),
  revenue_cagr_3y DECIMAL(8,6),
  revenue_cagr_5y DECIMAL(8,6),
  revenue_cagr_10y DECIMAL(8,6),
  ebitda_cagr_3y DECIMAL(8,6),
  ebitda_cagr_5y DECIMAL(8,6),
  ebitda_cagr_10y DECIMAL(8,6),
  
  -- Annual averages
  avg_ebitda_margin DECIMAL(6,4),
  avg_net_margin DECIMAL(6,4),
  avg_market_cap_usd DECIMAL(18,2),
  avg_ev_ebitda DECIMAL(8,4),
  min_stock_price_usd DECIMAL(12,4),
  max_stock_price_usd DECIMAL(12,4),
  
  -- Annual stock performance
  stock_return_annual DECIMAL(8,6),
  dividend_yield_annual DECIMAL(6,4),
  total_return_annual DECIMAL(8,6),
  max_drawdown_annual DECIMAL(8,6),
  volatility_annual DECIMAL(8,6),
  
  PRIMARY KEY (ticker, calendar_year)
);

-- Create performance indexes
CREATE INDEX idx_daily_analytics_date ON company_financials_analytics_daily(date);
CREATE INDEX idx_daily_analytics_ticker ON company_financials_analytics_daily(ticker);

CREATE INDEX idx_quarterly_ticker_calendar ON company_financials_analytics_quarterly(ticker, calendar_quarter);
CREATE INDEX idx_quarterly_ticker_fiscal ON company_financials_analytics_quarterly(ticker, fiscal_period);
CREATE INDEX idx_quarterly_calendar_ticker ON company_financials_analytics_quarterly(calendar_quarter, ticker);

CREATE INDEX idx_annual_ticker_year ON company_financials_analytics_annual(ticker, calendar_year);
CREATE INDEX idx_annual_year_ticker ON company_financials_analytics_annual(calendar_year, ticker);
```