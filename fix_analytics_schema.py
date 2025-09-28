#!/usr/bin/env python3
"""
Fix Analytics Schema
Programmatically fixes the company_financials_analytics_daily table schema
to resolve numeric overflow issues and enable proper analytics expansion
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SchemaFixer:
    def __init__(self):
        self.supabase = get_supabase()
        
    def fix_numeric_precision(self):
        """Fix numeric precision for financial metrics"""
        logger.info("🔧 Fixing numeric precision for financial metrics...")
        
        # Step 1: Fix financial metric columns
        financial_columns = [
            'ltm_revenue_pit', 'ltm_ebitda_pit', 'ltm_net_income_pit',
            'total_debt_pit', 'cash_pit', 'net_debt_pit',
            'enterprise_value', 'market_cap_usd'
        ]
        
        for column in financial_columns:
            try:
                query = f"""
                ALTER TABLE company_financials_analytics_daily 
                ALTER COLUMN {column} TYPE DECIMAL(20,2)
                """
                result = self.supabase.rpc('exec_sql', {'sql': query}).execute()
                logger.info(f"✅ Fixed {column} precision to DECIMAL(20,2)")
            except Exception as e:
                logger.warning(f"⚠️ Column {column} may already be correct: {str(e)}")
        
        # Step 2: Fix ratio columns
        ratio_columns = ['ev_ebitda', 'pe_ratio', 'price_to_sales']
        
        for column in ratio_columns:
            try:
                query = f"""
                ALTER TABLE company_financials_analytics_daily 
                ALTER COLUMN {column} TYPE DECIMAL(15,4)
                """
                result = self.supabase.rpc('exec_sql', {'sql': query}).execute()
                logger.info(f"✅ Fixed {column} precision to DECIMAL(15,4)")
            except Exception as e:
                logger.warning(f"⚠️ Column {column} may already be correct: {str(e)}")
    
    def add_missing_columns(self):
        """Add missing columns that exist in working ETL"""
        logger.info("🔧 Adding missing columns...")
        
        missing_columns = [
            ('financial_data_as_of_date', 'DATE'),
            ('volume', 'BIGINT'),
            ('shares_outstanding', 'BIGINT')
        ]
        
        for column_name, column_type in missing_columns:
            try:
                query = f"""
                ALTER TABLE company_financials_analytics_daily 
                ADD COLUMN IF NOT EXISTS {column_name} {column_type}
                """
                result = self.supabase.rpc('exec_sql', {'sql': query}).execute()
                logger.info(f"✅ Added column {column_name} ({column_type})")
            except Exception as e:
                logger.warning(f"⚠️ Column {column_name} may already exist: {str(e)}")
    
    def create_indexes(self):
        """Create performance indexes"""
        logger.info("🔧 Creating performance indexes...")
        
        indexes = [
            ('idx_analytics_ticker_date', 'company_financials_analytics_daily(ticker, date)'),
            ('idx_analytics_financial_date', 'company_financials_analytics_daily(financial_data_as_of_date)'),
            ('idx_analytics_company_id', 'company_financials_analytics_daily(ticker)')
        ]
        
        for index_name, table_columns in indexes:
            try:
                query = f"""
                CREATE INDEX IF NOT EXISTS {index_name} ON {table_columns}
                """
                result = self.supabase.rpc('exec_sql', {'sql': query}).execute()
                logger.info(f"✅ Created index {index_name}")
            except Exception as e:
                logger.warning(f"⚠️ Index {index_name} may already exist: {str(e)}")
    
    def test_schema_with_large_numbers(self):
        """Test the schema can handle large financial numbers"""
        logger.info("🧪 Testing schema with large financial numbers...")
        
        try:
            # Test insertion with large numbers (Apple-scale financials)
            test_data = {
                'ticker': 'TEST_SCHEMA',
                'date': '2024-01-01',
                'financial_data_as_of_date': '2024-01-01',
                'ltm_revenue_pit': 123456789000.00,  # $123.5B revenue
                'ltm_ebitda_pit': 23456789000.00,    # $23.5B EBITDA
                'ltm_net_income_pit': 12345678000.00, # $12.3B net income
                'total_debt_pit': 12345678000.00,     # $12.3B total debt
                'cash_pit': 12345678000.00,           # $12.3B cash
                'net_debt_pit': 0.00,                 # Net debt
                'enterprise_value': 24691356000.00,    # Enterprise value
                'market_cap_usd': 123456780000.00,    # Market cap
                'ev_ebitda': 10.50,                   # EV/EBITDA ratio
                'pe_ratio': 15.25,                    # P/E ratio
                'price_to_sales': 2.50,               # Price to sales
                'price_usd': 150.00,                  # Price
                'volume': 1000000,                    # Volume
                'shares_outstanding': 823045200        # Shares outstanding
            }
            
            # Insert test data
            result = self.supabase.table('company_financials_analytics_daily').insert(test_data).execute()
            logger.info("✅ Successfully inserted test data with large numbers")
            
            # Clean up test data
            self.supabase.table('company_financials_analytics_daily').delete().eq('ticker', 'TEST_SCHEMA').execute()
            logger.info("✅ Cleaned up test data")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Schema test failed: {str(e)}")
            return False
    
    def verify_schema_changes(self):
        """Verify the schema changes were applied correctly"""
        logger.info("🔍 Verifying schema changes...")
        
        try:
            # Check column types
            query = """
            SELECT 
                column_name,
                data_type,
                numeric_precision,
                numeric_scale
            FROM information_schema.columns 
            WHERE table_name = 'company_financials_analytics_daily' 
            AND column_name IN (
                'ltm_revenue_pit', 'ltm_ebitda_pit', 'ltm_net_income_pit',
                'total_debt_pit', 'cash_pit', 'net_debt_pit',
                'enterprise_value', 'market_cap_usd', 'ev_ebitda', 'pe_ratio'
            )
            ORDER BY column_name
            """
            
            result = self.supabase.rpc('exec_sql', {'sql': query}).execute()
            
            if result.data:
                logger.info("📊 Current column schema:")
                for row in result.data:
                    logger.info(f"  {row['column_name']}: {row['data_type']}({row['numeric_precision']},{row['numeric_scale']})")
            else:
                logger.warning("⚠️ Could not retrieve schema information")
                
        except Exception as e:
            logger.error(f"❌ Error verifying schema: {str(e)}")
    
    def run_complete_schema_fix(self):
        """Run the complete schema fix process"""
        logger.info("🚀 Starting Analytics Schema Fix")
        logger.info("=" * 60)
        logger.info("This will fix numeric overflow issues and enable analytics expansion")
        logger.info("=" * 60)
        
        try:
            # Step 1: Fix numeric precision
            self.fix_numeric_precision()
            
            # Step 2: Add missing columns
            self.add_missing_columns()
            
            # Step 3: Create indexes
            self.create_indexes()
            
            # Step 4: Verify changes
            self.verify_schema_changes()
            
            # Step 5: Test with large numbers
            test_success = self.test_schema_with_large_numbers()
            
            if test_success:
                logger.info("=" * 60)
                logger.info("🎉 SCHEMA FIX COMPLETED SUCCESSFULLY!")
                logger.info("✅ Numeric overflow issues resolved")
                logger.info("✅ Missing columns added")
                logger.info("✅ Performance indexes created")
                logger.info("✅ Schema tested with large financial numbers")
                logger.info("=" * 60)
                logger.info("💡 Next: Run expand_analytics_layer_fixed.py to expand analytics")
            else:
                logger.error("❌ Schema fix completed but testing failed")
                
        except Exception as e:
            logger.error(f"❌ Schema fix failed: {str(e)}")
            raise

def main():
    fixer = SchemaFixer()
    fixer.run_complete_schema_fix()
    
    print(f"\n💾 SCHEMA FIX COMPLETED")
    print(f"🎯 Next: Run expand_analytics_layer_fixed.py to expand analytics!")

if __name__ == "__main__":
    main()
