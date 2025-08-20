from supabase import create_client
import time

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔧 IMPLEMENTING DATA QUALITY IMPROVEMENTS")
print("=" * 60)

# Step 1: Create validation functions
print("\n1️⃣ CREATING VALIDATION LAYER")
print("-" * 40)

validation_sql = """
-- Create data quality schema
CREATE SCHEMA IF NOT EXISTS data_quality;

-- Create validation rules table
CREATE TABLE IF NOT EXISTS data_quality.validation_rules (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    rule_name VARCHAR(100) UNIQUE NOT NULL,
    table_name VARCHAR(100) NOT NULL,
    column_name VARCHAR(100),
    rule_type VARCHAR(50) NOT NULL, -- 'range', 'ratio', 'currency', 'consistency'
    min_value NUMERIC,
    max_value NUMERIC,
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insert validation rules
INSERT INTO data_quality.validation_rules (rule_name, table_name, column_name, rule_type, min_value, max_value, description) VALUES
    ('revenue_range', 'financial_statements', 'revenue', 'range', 0, 10000000000000, 'Revenue should be between 0 and $10T'),
    ('eps_range', 'financial_statements', 'eps', 'range', -100, 1000, 'EPS should be between -$100 and $1000'),
    ('pe_ratio_range', 'computed', 'pe_ratio', 'ratio', 0, 200, 'P/E ratio should be between 0 and 200'),
    ('market_cap_range', 'companies', 'mkt_cap', 'range', 1000000, 10000000000000, 'Market cap between $1M and $10T'),
    ('ev_ebitda_range', 'computed', 'ev_ebitda', 'ratio', -50, 100, 'EV/EBITDA should be between -50 and 100')
ON CONFLICT (rule_name) DO NOTHING;

-- Create validation log table
CREATE TABLE IF NOT EXISTS data_quality.validation_log (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    company_id UUID REFERENCES companies(id),
    table_name VARCHAR(100),
    record_id UUID,
    rule_name VARCHAR(100),
    validation_status VARCHAR(20), -- 'passed', 'failed', 'warning'
    actual_value NUMERIC,
    expected_range TEXT,
    message TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Create validation function
CREATE OR REPLACE FUNCTION data_quality.validate_financial_data()
RETURNS TRIGGER AS $$
DECLARE
    v_revenue NUMERIC;
    v_eps NUMERIC;
    v_pe_ratio NUMERIC;
    v_company_price NUMERIC;
BEGIN
    -- Extract values from JSONB
    v_revenue := (NEW.data->>'revenue')::NUMERIC;
    v_eps := (NEW.data->>'eps')::NUMERIC;
    
    -- Revenue validation
    IF v_revenue IS NOT NULL THEN
        IF v_revenue > 10000000000000 THEN -- $10T
            INSERT INTO data_quality.validation_log 
            (company_id, table_name, record_id, rule_name, validation_status, actual_value, expected_range, message)
            VALUES 
            (NEW.company_id, 'financial_statements', NEW.id, 'revenue_range', 'warning', 
             v_revenue, '0 to $10T', 'Revenue seems unusually high - possible currency mismatch');
        END IF;
    END IF;
    
    -- EPS validation
    IF v_eps IS NOT NULL THEN
        IF v_eps > 1000 OR v_eps < -100 THEN
            INSERT INTO data_quality.validation_log 
            (company_id, table_name, record_id, rule_name, validation_status, actual_value, expected_range, message)
            VALUES 
            (NEW.company_id, 'financial_statements', NEW.id, 'eps_range', 'warning', 
             v_eps, '-$100 to $1000', 'EPS outside normal range');
        END IF;
    END IF;
    
    -- Calculate and validate P/E if possible
    SELECT price INTO v_company_price FROM companies WHERE id = NEW.company_id;
    IF v_company_price IS NOT NULL AND v_eps > 0 THEN
        v_pe_ratio := v_company_price / v_eps;
        IF v_pe_ratio > 200 OR v_pe_ratio < 0 THEN
            INSERT INTO data_quality.validation_log 
            (company_id, table_name, record_id, rule_name, validation_status, actual_value, expected_range, message)
            VALUES 
            (NEW.company_id, 'financial_statements', NEW.id, 'pe_ratio_range', 'warning', 
             v_pe_ratio, '0 to 200', 'P/E ratio outside normal range');
        END IF;
    END IF;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for validation
DROP TRIGGER IF EXISTS validate_financial_data_trigger ON financial_statements;
CREATE TRIGGER validate_financial_data_trigger
    AFTER INSERT OR UPDATE ON financial_statements
    FOR EACH ROW
    EXECUTE FUNCTION data_quality.validate_financial_data();

-- Create data quality summary view
CREATE OR REPLACE VIEW data_quality.v_validation_summary AS
SELECT 
    c.ticker,
    c.name,
    vl.rule_name,
    vl.validation_status,
    COUNT(*) as issue_count,
    MIN(vl.created_at) as first_detected,
    MAX(vl.created_at) as last_detected,
    AVG(vl.actual_value) as avg_value
FROM data_quality.validation_log vl
JOIN companies c ON vl.company_id = c.id
WHERE vl.created_at > NOW() - INTERVAL '30 days'
GROUP BY c.ticker, c.name, vl.rule_name, vl.validation_status
ORDER BY issue_count DESC;
"""

try:
    result = supabase.rpc('exec_sql', {'sql': validation_sql}).execute()
    print("✅ Validation layer created successfully")
except Exception as e:
    print(f"❌ Error creating validation layer: {e}")

# Step 2: Create USD-normalized views
print("\n2️⃣ CREATING USD-NORMALIZED VIEWS")
print("-" * 40)

normalized_views_sql = """
-- Create materialized view for USD-normalized financials
CREATE MATERIALIZED VIEW IF NOT EXISTS mv_financials_normalized AS
WITH latest_statements AS (
    SELECT DISTINCT ON (company_id, statement_type, period_type, EXTRACT(YEAR FROM period_end), EXTRACT(QUARTER FROM period_end))
        fs.*,
        c.market_currency,
        c.reporting_currency,
        c.ticker,
        c.name
    FROM financial_statements fs
    JOIN companies c ON fs.company_id = c.id
    ORDER BY company_id, statement_type, period_type, 
             EXTRACT(YEAR FROM period_end) DESC, 
             EXTRACT(QUARTER FROM period_end) DESC,
             period_end DESC
)
SELECT 
    ls.*,
    -- Normalize key metrics to USD
    CASE 
        WHEN ls.reporting_currency != 'USD' AND ls.statement_type = 'income' THEN
            convert_currency(
                COALESCE((ls.data->>'revenue')::numeric, 0),
                ls.reporting_currency,
                'USD',
                ls.period_end
            )
        ELSE COALESCE((ls.data->>'revenue')::numeric, 0)
    END as revenue_usd,
    
    CASE 
        WHEN ls.reporting_currency != 'USD' AND ls.statement_type = 'income' THEN
            convert_currency(
                COALESCE((ls.data->>'netIncome')::numeric, 0),
                ls.reporting_currency,
                'USD',
                ls.period_end
            )
        ELSE COALESCE((ls.data->>'netIncome')::numeric, 0)
    END as net_income_usd,
    
    CASE 
        WHEN ls.reporting_currency != 'USD' AND ls.statement_type = 'income' THEN
            convert_currency(
                COALESCE((ls.data->>'ebitda')::numeric, 0),
                ls.reporting_currency,
                'USD',
                ls.period_end
            )
        ELSE COALESCE((ls.data->>'ebitda')::numeric, 0)
    END as ebitda_usd,
    
    -- Calculate currency adjustment factor for debugging
    CASE 
        WHEN ls.reporting_currency != 'USD' THEN
            get_fx_rate(ls.reporting_currency, 'USD', ls.period_end)
        ELSE 1.0
    END as fx_adjustment_factor
    
FROM latest_statements ls;

-- Create index on normalized view
CREATE INDEX IF NOT EXISTS idx_mv_financials_normalized_lookup 
ON mv_financials_normalized(company_id, statement_type, period_type, period_end);

-- Create simplified metrics view
CREATE OR REPLACE VIEW v_company_metrics_usd AS
SELECT 
    c.ticker,
    c.name,
    c.price,
    c.mkt_cap as market_cap_usd,
    -- LTM Revenue
    (SELECT SUM(revenue_usd) 
     FROM mv_financials_normalized 
     WHERE company_id = c.id 
       AND statement_type = 'income' 
       AND period_type = 'quarter'
       AND period_end > CURRENT_DATE - INTERVAL '12 months') as ltm_revenue_usd,
    -- LTM Net Income
    (SELECT SUM(net_income_usd) 
     FROM mv_financials_normalized 
     WHERE company_id = c.id 
       AND statement_type = 'income' 
       AND period_type = 'quarter'
       AND period_end > CURRENT_DATE - INTERVAL '12 months') as ltm_net_income_usd,
    -- LTM EBITDA
    (SELECT SUM(ebitda_usd) 
     FROM mv_financials_normalized 
     WHERE company_id = c.id 
       AND statement_type = 'income' 
       AND period_type = 'quarter'
       AND period_end > CURRENT_DATE - INTERVAL '12 months') as ltm_ebitda_usd
FROM companies c;

-- Refresh the materialized view
REFRESH MATERIALIZED VIEW mv_financials_normalized;
"""

try:
    result = supabase.rpc('exec_sql', {'sql': normalized_views_sql}).execute()
    print("✅ USD-normalized views created successfully")
except Exception as e:
    print(f"❌ Error creating normalized views: {e}")

# Step 3: Create accuracy checking framework
print("\n3️⃣ CREATING ACCURACY FRAMEWORK")
print("-" * 40)

accuracy_framework_sql = """
-- Create accuracy checks table
CREATE TABLE IF NOT EXISTS data_quality.accuracy_checks (
    id UUID DEFAULT gen_random_uuid() PRIMARY KEY,
    check_name VARCHAR(100) UNIQUE NOT NULL,
    check_type VARCHAR(50) NOT NULL, -- 'calculation', 'consistency', 'threshold'
    sql_query TEXT NOT NULL,
    expected_accuracy NUMERIC DEFAULT 0.95, -- 95% accuracy threshold
    description TEXT,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Insert standard accuracy checks
INSERT INTO data_quality.accuracy_checks (check_name, check_type, sql_query, description) VALUES
(
    'market_cap_calculation',
    'calculation',
    'SELECT ticker, price * (data->>''weightedAverageShsOut'')::numeric as calc_mcap, mkt_cap as stored_mcap, 
     ABS(1 - (price * (data->>''weightedAverageShsOut'')::numeric) / NULLIF(mkt_cap, 0)) as variance
     FROM companies c
     JOIN financial_statements fs ON c.id = fs.company_id
     WHERE fs.statement_type = ''income'' AND fs.period_type = ''quarter''
     ORDER BY fs.period_end DESC LIMIT 1',
    'Verify market cap = price * shares outstanding'
),
(
    'pe_ratio_sanity',
    'threshold',
    'SELECT ticker, price / NULLIF((data->>''eps'')::numeric, 0) as pe_ratio
     FROM companies c
     JOIN mv_financials_normalized mfn ON c.id = mfn.company_id
     WHERE mfn.statement_type = ''income'' 
     AND price / NULLIF((data->>''eps'')::numeric, 0) NOT BETWEEN 0 AND 100',
    'Check P/E ratios are within reasonable range'
),
(
    'currency_consistency',
    'consistency',
    'SELECT ticker, COUNT(DISTINCT reporting_currency) as currency_count
     FROM companies c
     JOIN financial_statements fs ON c.id = fs.company_id
     GROUP BY ticker
     HAVING COUNT(DISTINCT reporting_currency) > 1',
    'Check for currency consistency within company data'
)
ON CONFLICT (check_name) DO NOTHING;

-- Create function to run accuracy checks
CREATE OR REPLACE FUNCTION data_quality.run_accuracy_checks()
RETURNS TABLE (
    check_name VARCHAR,
    status VARCHAR,
    details JSONB
) AS $$
DECLARE
    check_record RECORD;
    check_result JSONB;
    check_status VARCHAR;
BEGIN
    FOR check_record IN 
        SELECT * FROM data_quality.accuracy_checks WHERE is_active = TRUE
    LOOP
        BEGIN
            -- Execute the check query
            EXECUTE 'SELECT jsonb_agg(row_to_json(t)) FROM (' || check_record.sql_query || ') t'
            INTO check_result;
            
            -- Determine status based on results
            IF check_result IS NULL OR jsonb_array_length(check_result) = 0 THEN
                check_status := 'passed';
            ELSE
                check_status := 'failed';
            END IF;
            
            RETURN QUERY
            SELECT 
                check_record.check_name,
                check_status,
                check_result;
                
        EXCEPTION WHEN OTHERS THEN
            RETURN QUERY
            SELECT 
                check_record.check_name,
                'error'::VARCHAR,
                jsonb_build_object('error', SQLERRM);
        END;
    END LOOP;
END;
$$ LANGUAGE plpgsql;

-- Create data quality dashboard view
CREATE OR REPLACE VIEW data_quality.v_quality_dashboard AS
WITH validation_stats AS (
    SELECT 
        COUNT(*) FILTER (WHERE validation_status = 'passed') as passed,
        COUNT(*) FILTER (WHERE validation_status = 'warning') as warnings,
        COUNT(*) FILTER (WHERE validation_status = 'failed') as failed,
        COUNT(*) as total
    FROM data_quality.validation_log
    WHERE created_at > NOW() - INTERVAL '24 hours'
),
company_coverage AS (
    SELECT 
        COUNT(DISTINCT c.id) as total_companies,
        COUNT(DISTINCT fs.company_id) as companies_with_financials,
        COUNT(DISTINCT md.company_id) as companies_with_market_data
    FROM companies c
    LEFT JOIN financial_statements fs ON c.id = fs.company_id
    LEFT JOIN market_data md ON c.id = md.company_id
)
SELECT 
    vs.*,
    cc.*,
    NOW() as last_updated
FROM validation_stats vs
CROSS JOIN company_coverage cc;
"""

try:
    result = supabase.rpc('exec_sql', {'sql': accuracy_framework_sql}).execute()
    print("✅ Accuracy framework created successfully")
except Exception as e:
    print(f"❌ Error creating accuracy framework: {e}")

print("\n✅ PHASE 1 IMPROVEMENTS COMPLETE")
print("   • Validation layer with triggers")
print("   • USD-normalized views")
print("   • Accuracy checking framework")
print("\nNext: Implementing error handling and performance optimizations...")
