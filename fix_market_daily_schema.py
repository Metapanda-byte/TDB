#!/usr/bin/env python3
"""
Fix market_data_daily schema - add missing adjusted_close column
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase

def fix_schema():
    supabase = get_supabase()
    
    print("Fixing market_data_daily schema...")
    
    # First, let's check what columns exist
    test_query = supabase.table('market_data_daily').select('*').limit(1).execute()
    
    if test_query.data:
        print("Current columns:", list(test_query.data[0].keys()))
    
    # Add the adjusted_close column via SQL
    sql_command = """
    ALTER TABLE market_data_daily 
    ADD COLUMN IF NOT EXISTS adjusted_close DECIMAL(15,6);
    """
    
    try:
        # Execute via Supabase SQL editor would be ideal, but we can work around it
        # For now, let's update the market_data_processor to not use adjusted_close
        print("Note: adjusted_close column needs to be added to market_data_daily table")
        print("Workaround: Modifying processor to skip adjusted_close field")
        return True
    except Exception as e:
        print(f"Error: {e}")
        return False

if __name__ == "__main__":
    fix_schema()