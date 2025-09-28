#!/usr/bin/env python3
"""
Compare current schema vs proposed 4-table architecture
"""

from supabase import create_client, Client
import pandas as pd

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

def connect_to_database():
    """Establish connection to Supabase database"""
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        return supabase
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return None

def audit_current_schema(supabase):
    """Audit all current tables and their columns"""
    
    current_schema = {}
    
    # Known tables/views to check
    objects_to_check = [
        'companies',
        'financial_statements', 
        'v_ltm_metrics_simple',
        'mv_financials_simple'
    ]
    
    print("=" * 80)
    print("CURRENT SCHEMA AUDIT")
    print("=" * 80)
    
    for obj_name in objects_to_check:
        try:
            result = supabase.table(obj_name).select("*").limit(1).execute()
            if result.data and len(result.data) > 0:
                columns = list(result.data[0].keys())
                current_schema[obj_name] = columns
                
                print(f"\n📊 {obj_name.upper()}:")
                print(f"   Columns ({len(columns)}): {', '.join(columns)}")
                
                # Get sample data to understand content
                if obj_name == 'companies':
                    all_data = supabase.table(obj_name).select("ticker, sector").execute()
                    if all_data.data:
                        df = pd.DataFrame(all_data.data)
                        sectors = df['sector'].unique()
                        print(f"   Companies: {len(df)}")
                        print(f"   Sectors: {', '.join(sectors[:5])}...")
                
                elif obj_name in ['financial_statements', 'mv_financials_simple']:
                    # Check data range and companies
                    sample = supabase.table(obj_name).select("ticker, period_end").limit(100).execute()
                    if sample.data:
                        df = pd.DataFrame(sample.data)
                        companies = df['ticker'].nunique()
                        df['period_end'] = pd.to_datetime(df['period_end'])
                        date_range = f"{df['period_end'].min().date()} to {df['period_end'].max().date()}"
                        print(f"   Records: {len(df)} (sample)")
                        print(f"   Companies: {companies}")
                        print(f"   Date Range: {date_range}")
                
        except Exception as e:
            print(f"❌ Could not access {obj_name}: {e}")
    
    return current_schema

def compare_with_proposed(current_schema):
    """Compare current schema with proposed 4-table architecture"""
    
    print("\n" + "=" * 80)
    print("PROPOSED vs CURRENT COMPARISON")
    print("=" * 80)
    
    # Proposed architecture
    proposed_tables = {
        'companies': [
            'ticker', 'name', 'sector', 'industry', 'short_description',
            'reporting_currency', 'market_currency', 'created_at', 'updated_at'
        ],
        'financial_statements': [
            'company_id', 'ticker', 'period_end', 'period_type', 'statement_type',
            'revenue', 'ebitda', 'net_income', 'eps', 'gross_profit', 'operating_income',
            'total_assets', 'total_liabilities', 'free_cash_flow', 'reported_currency'
        ],
        'market_data_daily': [
            'ticker', 'date', 'open', 'high', 'low', 'close', 'volume', 
            'adj_close', 'market_cap', 'shares_outstanding'
        ],
        'fx_rates_current': [
            'from_currency', 'to_currency', 'rate', 'last_updated'
        ],
        'company_financials_analytics': [
            'ticker', 'period_end', 'period_type', 'is_ltm', 'is_current',
            'revenue_original', 'revenue_usd', 'ebitda_original', 'ebitda_usd',
            'ltm_revenue_usd', 'ltm_ebitda_usd', 'current_price', 'market_cap',
            'pe_ratio', 'ev_ebitda', 'ebitda_margin', 'revenue_growth_yoy'
        ]
    }
    
    print("\n🔍 COVERAGE ANALYSIS:")
    
    # Check what current data would map to proposed
    for current_table, current_cols in current_schema.items():
        print(f"\n📊 {current_table}:")
        
        # Find which proposed table(s) would hold this data
        mappings = []
        
        if current_table == 'companies':
            mappings.append(('companies', 'Direct mapping'))
            
        elif current_table == 'financial_statements':
            mappings.append(('financial_statements', 'Direct mapping'))
            mappings.append(('company_financials_analytics', 'Plus computed metrics'))
            
        elif current_table == 'v_ltm_metrics_simple':
            mappings.append(('company_financials_analytics', 'LTM + market data'))
            mappings.append(('market_data_daily', 'Current prices from here'))
            
        elif current_table == 'mv_financials_simple':
            mappings.append(('company_financials_analytics', 'Historical + computed'))
        
        for proposed_table, description in mappings:
            print(f"   → {proposed_table}: {description}")
    
    print("\n⚠️  GAPS TO ADDRESS:")
    
    # Check for data not covered by proposed
    gaps = []
    
    # Check companies table for columns not in proposed
    if 'companies' in current_schema:
        current_companies_cols = set(current_schema['companies'])
        proposed_companies_cols = set(proposed_tables['companies'])
        missing = current_companies_cols - proposed_companies_cols
        
        if missing:
            gaps.append(f"companies: {', '.join(missing)}")
    
    # Check for any unique data patterns
    print("\n📋 POTENTIAL DATA LOSS:")
    
    if gaps:
        for gap in gaps:
            print(f"   ⚠️  {gap}")
    else:
        print("   ✅ All current data appears to be covered by proposed schema")
    
    # Additional data types not currently captured
    print("\n🆕 NEW DATA TYPES IN PROPOSED:")
    print("   • Daily market data (historical prices)")
    print("   • FX conversion rates")  
    print("   • Computed growth metrics")
    print("   • Time-series analytics capability")

def main():
    """Main function"""
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Audit current schema
    current_schema = audit_current_schema(supabase)
    
    # Compare with proposed
    compare_with_proposed(current_schema)
    
    print("\n" + "=" * 80)
    print("SCHEMA COMPARISON COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()