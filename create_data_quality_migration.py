from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔧 IMPLEMENTING DATA QUALITY IMPROVEMENTS")
print("=" * 60)

# Migration 1: Create validation layer
print("\n1️⃣ CREATING VALIDATION LAYER")
print("-" * 40)

validation_migration = """
-- Create data quality schema
CREATE SCHEMA IF NOT EXISTS data_quality;

-- Create validation rules table
CREATE TABLE IF NOT EXISTS data_quality.validation_rules (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    rule_name VARCHAR(100) UNIQUE NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    column_name VARCHAR(100),
    rule_type VARCHAR(50) NOT NULL,
    min_value NUMERIC,
    max_value NUMERIC,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create validation log table
CREATE TABLE IF NOT EXISTS data_quality.validation_log (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id UUID REFERENCES companies(id),
    table_name VARCHAR(100),
    record_id UUID,
    rule_name VARCHAR(100),
    validation_status VARCHAR(20),
    actual_value NUMERIC,
    expected_range TEXT,
    message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insert validation rules
INSERT INTO data_quality.validation_rules (rule_name, table_name, column_name, rule_type, min_value, max_value, description) VALUES
    ('revenue_range', 'financial_statements', 'revenue', 'range', 0, 10000000000000, 'Revenue should be between 0 and $10T'),
    ('eps_range', 'financial_statements', 'eps', 'range', -100, 1000, 'EPS should be between -$100 and $1000'),
    ('pe_ratio_range', 'computed', 'pe_ratio', 'ratio', 0, 200, 'P/E ratio should be between 0 and 200'),
    ('market_cap_range', 'companies', 'mkt_cap', 'range', 1000000, 10000000000000, 'Market cap between $1M and $10T')
ON CONFLICT (rule_name) DO NOTHING;

-- Create validation function
CREATE OR REPLACE FUNCTION data_quality.validate_financial_data()
RETURNS TRIGGER AS $$
DECLARE
    v_revenue NUMERIC;
    v_eps NUMERIC;
    v_company_ticker VARCHAR;
BEGIN
    -- Get company ticker for logging
    SELECT ticker INTO v_company_ticker FROM companies WHERE id = NEW.company_id;
    
    -- Only validate income statements
    IF NEW.statement_type = 'income' THEN
        -- Extract values from JSONB
        v_revenue := (NEW.data->>'revenue')::NUMERIC;
        v_eps := (NEW.data->>'eps')::NUMERIC;
        
        -- Revenue validation
        IF v_revenue IS NOT NULL AND v_revenue > 10000000000000 THEN
            INSERT INTO data_quality.validation_log 
            (company_id, table_name, record_id, rule_name, validation_status, actual_value, expected_range, message)
            VALUES 
            (NEW.company_id, 'financial_statements', NEW.id, 'revenue_range', 'warning', 
             v_revenue, '0 to $10T', 'Revenue unusually high for ' || v_company_ticker || ' - possible currency issue');
        END IF;
        
        -- EPS validation
        IF v_eps IS NOT NULL AND (v_eps > 1000 OR v_eps < -100) THEN
            INSERT INTO data_quality.validation_log 
            (company_id, table_name, record_id, rule_name, validation_status, actual_value, expected_range, message)
            VALUES 
            (NEW.company_id, 'financial_statements', NEW.id, 'eps_range', 'warning', 
             v_eps, '-$100 to $1000', 'EPS outside normal range for ' || v_company_ticker);
        END IF;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger
DROP TRIGGER IF EXISTS validate_financial_data_trigger ON financial_statements;
CREATE TRIGGER validate_financial_data_trigger
    AFTER INSERT OR UPDATE ON financial_statements
    FOR EACH ROW
    EXECUTE FUNCTION data_quality.validate_financial_data();
"""

# Apply migration
try:
    result = supabase.rpc('apply_migration', {
        'name': 'create_data_quality_validation',
        'query': validation_migration
    }).execute()
    print("✅ Validation layer created successfully")
except Exception as e:
    print(f"❌ Error: {e}")

# Migration 2: Create USD-normalized views
print("\n2️⃣ CREATING USD-NORMALIZED VIEWS")
print("-" * 40)

normalized_views_migration = """
-- Create materialized view for USD-normalized financials
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_financials_normalized AS
SELECT 
    fs.id,
    fs.company_id,
    fs.period_end,
    fs.period_type,
    fs.statement_type,
    fs.data,
    c.ticker,
    c.name,
    c.market_currency,
    c.reporting_currency,
    -- Normalize revenue to USD
    CASE 
        WHEN c.reporting_currency != 'USD' AND fs.statement_type = 'income' 
             AND (fs.data->>'revenue')::numeric IS NOT NULL THEN
            convert_currency(
                (fs.data->>'revenue')::numeric,
                c.reporting_currency,
                'USD',
                fs.period_end
            )
        ELSE (fs.data->>'revenue')::numeric
    END as revenue_usd,
    -- Normalize net income to USD
    CASE 
        WHEN c.reporting_currency != 'USD' AND fs.statement_type = 'income' 
             AND (fs.data->>'netIncome')::numeric IS NOT NULL THEN
            convert_currency(
                (fs.data->>'netIncome')::numeric,
                c.reporting_currency,
                'USD',
                fs.period_end
            )
        ELSE (fs.data->>'netIncome')::numeric
    END as net_income_usd,
    -- Normalize EBITDA to USD
    CASE 
        WHEN c.reporting_currency != 'USD' AND fs.statement_type = 'income' 
             AND (fs.data->>'ebitda')::numeric IS NOT NULL THEN
            convert_currency(
                (fs.data->>'ebitda')::numeric,
                c.reporting_currency,
                'USD',
                fs.period_end
            )
        ELSE (fs.data->>'ebitda')::numeric
    END as ebitda_usd,
    -- Store FX rate for transparency
    CASE 
        WHEN c.reporting_currency != 'USD' THEN
            get_fx_rate(c.reporting_currency, 'USD', fs.period_end)
        ELSE 1.0
    END as fx_rate_to_usd
FROM financial_statements fs
JOIN companies c ON fs.company_id = c.id;

-- Create index for performance
CREATE INDEX idx_mv_financials_normalized_lookup 
ON mv_financials_normalized(company_id, statement_type, period_type, period_end DESC);

-- Create LTM metrics view
CREATE OR REPLACE VIEW v_company_ltm_metrics AS
WITH latest_four_quarters AS (
    SELECT 
        company_id,
        ticker,
        name,
        SUM(revenue_usd) as ltm_revenue_usd,
        SUM(net_income_usd) as ltm_net_income_usd,
        SUM(ebitda_usd) as ltm_ebitda_usd,
        COUNT(*) as quarters_available
    FROM (
        SELECT DISTINCT ON (company_id, EXTRACT(YEAR FROM period_end), EXTRACT(QUARTER FROM period_end))
            company_id, ticker, name, revenue_usd, net_income_usd, ebitda_usd, period_end
        FROM mv_financials_normalized
        WHERE statement_type = 'income' 
        AND period_type = 'quarter'
        AND period_end > CURRENT_DATE - INTERVAL '15 months'
        ORDER BY company_id, EXTRACT(YEAR FROM period_end) DESC, EXTRACT(QUARTER FROM period_end) DESC, period_end DESC
    ) quarterly_data
    GROUP BY company_id, ticker, name
)
SELECT 
    lfq.*,
    c.price,
    c.mkt_cap,
    -- Calculate P/E ratio
    CASE 
        WHEN lfq.ltm_net_income_usd > 0 THEN 
            c.mkt_cap / lfq.ltm_net_income_usd
        ELSE NULL 
    END as pe_ratio_ltm,
    -- Calculate EV/EBITDA (simplified - assuming zero net debt for now)
    CASE 
        WHEN lfq.ltm_ebitda_usd > 0 THEN 
            c.mkt_cap / lfq.ltm_ebitda_usd
        ELSE NULL 
    END as ev_ebitda_ltm
FROM latest_four_quarters lfq
JOIN companies c ON lfq.company_id = c.id
WHERE lfq.quarters_available >= 4;

-- Refresh materialized view
REFRESH MATERIALIZED VIEW mv_financials_normalized;
"""

try:
    result = supabase.rpc('apply_migration', {
        'name': 'create_usd_normalized_views',
        'query': normalized_views_migration
    }).execute()
    print("✅ USD-normalized views created successfully")
except Exception as e:
    print(f"❌ Error: {e}")

# Migration 3: Create accuracy checking system
print("\n3️⃣ CREATING ACCURACY CHECKING SYSTEM")
print("-" * 40)

accuracy_migration = """
-- Create accuracy checks table
CREATE TABLE IF NOT EXISTS data_quality.accuracy_checks (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id UUID REFERENCES companies(id),
    check_date DATE DEFAULT CURRENT_DATE,
    check_type VARCHAR(50),
    metric_name VARCHAR(100),
    calculated_value NUMERIC,
    stored_value NUMERIC,
    accuracy_score NUMERIC,
    status VARCHAR(20),
    notes TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create function to check data accuracy
CREATE OR REPLACE FUNCTION data_quality.check_company_accuracy(p_company_id UUID)
RETURNS TABLE (
    metric VARCHAR,
    calculated NUMERIC,
    stored NUMERIC,
    accuracy NUMERIC,
    status VARCHAR
) AS $$
DECLARE
    v_ticker VARCHAR;
    v_price NUMERIC;
    v_shares NUMERIC;
    v_mkt_cap NUMERIC;
    v_calc_mkt_cap NUMERIC;
BEGIN
    -- Get company info
    SELECT ticker, price, mkt_cap 
    INTO v_ticker, v_price, v_mkt_cap 
    FROM companies 
    WHERE id = p_company_id;
    
    -- Get shares outstanding from latest income statement
    SELECT (data->>'weightedAverageShsOut')::NUMERIC 
    INTO v_shares
    FROM financial_statements
    WHERE company_id = p_company_id 
    AND statement_type = 'income'
    AND (data->>'weightedAverageShsOut') IS NOT NULL
    ORDER BY period_end DESC
    LIMIT 1;
    
    -- Check market cap calculation
    IF v_shares IS NOT NULL AND v_price IS NOT NULL THEN
        v_calc_mkt_cap := v_price * v_shares;
        
        RETURN QUERY
        SELECT 
            'market_cap'::VARCHAR,
            v_calc_mkt_cap,
            v_mkt_cap,
            CASE 
                WHEN v_mkt_cap > 0 THEN ABS(1 - v_calc_mkt_cap / v_mkt_cap)
                ELSE NULL
            END,
            CASE 
                WHEN ABS(1 - v_calc_mkt_cap / v_mkt_cap) < 0.05 THEN 'passed'
                WHEN ABS(1 - v_calc_mkt_cap / v_mkt_cap) < 0.10 THEN 'warning'
                ELSE 'failed'
            END::VARCHAR;
    END IF;
    
    -- Additional checks can be added here
    
END;
$$ LANGUAGE plpgsql;

-- Create summary view for data quality
CREATE OR REPLACE VIEW data_quality.v_summary AS
WITH recent_validations AS (
    SELECT 
        c.ticker,
        vl.rule_name,
        vl.validation_status,
        COUNT(*) as count,
        MAX(vl.created_at) as last_occurrence
    FROM data_quality.validation_log vl
    JOIN companies c ON vl.company_id = c.id
    WHERE vl.created_at > NOW() - INTERVAL '7 days'
    GROUP BY c.ticker, vl.rule_name, vl.validation_status
)
SELECT 
    ticker,
    rule_name,
    validation_status,
    count,
    last_occurrence
FROM recent_validations
ORDER BY count DESC, last_occurrence DESC;
"""

try:
    result = supabase.rpc('apply_migration', {
        'name': 'create_accuracy_checking_system',
        'query': accuracy_migration
    }).execute()
    print("✅ Accuracy checking system created successfully")
except Exception as e:
    print(f"❌ Error: {e}")

print("\n" + "=" * 60)
print("✅ DATA QUALITY IMPROVEMENTS IMPLEMENTED")
print("\nCreated:")
print("  • Validation triggers and rules")
print("  • USD-normalized materialized views")
print("  • Accuracy checking framework")
print("  • Data quality monitoring views")
