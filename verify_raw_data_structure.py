#!/usr/bin/env python3
"""
Verify Raw Data Structure
Carefully examine what fields actually exist in the raw data tables
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import json

class RawDataStructureVerifier:
    def __init__(self):
        self.supabase = get_supabase()
    
    def examine_market_data_structure(self):
        """Examine the actual structure of market_data_daily"""
        print("🔍 EXAMINING MARKET_DATA_DAILY STRUCTURE")
        print("=" * 60)
        
        try:
            # Get a sample record
            sample = self.supabase.table('market_data_daily').select('*').eq('ticker', 'GM').limit(1).execute()
            
            if sample.data:
                record = sample.data[0]
                print(f"✅ Sample record found for GM")
                print(f"Available fields: {list(record.keys())}")
                print()
                
                # Check each field's value and type
                for field, value in record.items():
                    if value is not None:
                        print(f"  {field}: {value} (type: {type(value).__name__})")
                    else:
                        print(f"  {field}: NULL")
                
                # Look for any field that might contain shares or market cap
                print(f"\n🔍 SEARCHING FOR SHARES/MARKET CAP DATA:")
                print("-" * 40)
                
                # Check if there are other fields we missed
                all_fields = list(record.keys())
                potential_shares_fields = [f for f in all_fields if 'share' in f.lower() or 'outstanding' in f.lower()]
                potential_cap_fields = [f for f in all_fields if 'cap' in f.lower() or 'market' in f.lower()]
                
                print(f"Potential shares fields: {potential_shares_fields}")
                print(f"Potential market cap fields: {potential_cap_fields}")
                
                # Check if shares_outstanding exists but is NULL
                if 'shares_outstanding' in all_fields:
                    print(f"\n📊 SHARES_OUTSTANDING FIELD ANALYSIS:")
                    print("-" * 40)
                    
                    # Get count of NULL vs non-NULL values
                    total_records = self.supabase.table('market_data_daily').select('ticker', count='exact').eq('ticker', 'GM').execute()
                    non_null_shares = self.supabase.table('market_data_daily').select('ticker', count='exact').eq('ticker', 'GM').not_.is_('shares_outstanding', 'null').execute()
                    
                    print(f"Total GM records: {total_records.count}")
                    print(f"Records with shares data: {non_null_shares.count}")
                    print(f"Records missing shares data: {total_records.count - non_null_shares.count}")
                    
                    if non_null_shares.count > 0:
                        print("✅ Some shares data exists - let's see it:")
                        shares_data = self.supabase.table('market_data_daily').select('date, shares_outstanding').eq('ticker', 'GM').not_.is_('shares_outstanding', 'null').limit(5).execute()
                        for record in shares_data.data:
                            print(f"  {record['date']}: {record['shares_outstanding']:,.0f}")
                
                # Check if market_cap_usd exists but is NULL
                if 'market_cap_usd' in all_fields:
                    print(f"\n📊 MARKET_CAP_USD FIELD ANALYSIS:")
                    print("-" * 40)
                    
                    non_null_cap = self.supabase.table('market_data_daily').select('ticker', count='exact').eq('ticker', 'GM').not_.is_('market_cap_usd', 'null').execute()
                    print(f"Records with market cap data: {non_null_cap.count}")
                    print(f"Records missing market cap data: {total_records.count - non_null_cap.count}")
                    
                    if non_null_cap.count > 0:
                        print("✅ Some market cap data exists - let's see it:")
                        cap_data = self.supabase.table('market_data_daily').select('date, market_cap_usd').eq('ticker', 'GM').not_.is_('market_cap_usd', 'null').limit(5).execute()
                        for record in cap_data.data:
                            print(f"  {record['date']}: ${record['market_cap_usd']:,.0f}")
                
            else:
                print("❌ No market data found for GM")
                
        except Exception as e:
            print(f"❌ Error examining market data: {e}")
    
    def examine_financial_statements_structure(self):
        """Examine the actual structure of financial_statements"""
        print(f"\n🔍 EXAMINING FINANCIAL_STATEMENTS STRUCTURE")
        print("=" * 60)
        
        try:
            # Get GM's company ID
            gm_company = self.supabase.table('companies').select('id, ticker, name').eq('ticker', 'GM').execute()
            
            if gm_company.data:
                company_id = gm_company.data[0]['id']
                print(f"GM Company ID: {company_id}")
                
                # Get a sample record
                sample = self.supabase.table('financial_statements').select('*').eq('company_id', company_id).limit(1).execute()
                
                if sample.data:
                    record = sample.data[0]
                    print(f"✅ Sample financial statement found")
                    print(f"Available fields: {list(record.keys())}")
                    print()
                    
                    # Check the data field structure
                    data = record.get('data', {})
                    if isinstance(data, dict):
                        print(f"📊 JSONB DATA STRUCTURE:")
                        print(f"Available data fields: {list(data.keys())}")
                        print()
                        
                        # Look for debt and cash related fields
                        debt_fields = [k for k in data.keys() if 'debt' in k.lower() or 'liability' in k.lower() or 'loan' in k.lower()]
                        cash_fields = [k for k in data.keys() if 'cash' in k.lower() or 'equivalents' in k.lower()]
                        asset_fields = [k for k in data.keys() if 'asset' in k.lower()]
                        
                        print(f"Debt/liability fields: {debt_fields}")
                        print(f"Cash fields: {cash_fields}")
                        print(f"Asset fields: {asset_fields}")
                        
                        # Check if we have balance sheet data
                        statement_type = record.get('statement_type')
                        print(f"\nStatement type: {statement_type}")
                        
                        if statement_type == 'balance':
                            print("✅ This is a balance sheet - should have debt and cash data")
                            
                            # Look at actual values
                            for field in debt_fields + cash_fields:
                                value = data.get(field)
                                if value is not None:
                                    print(f"  {field}: {value}")
                                else:
                                    print(f"  {field}: NULL")
                        else:
                            print(f"⚠️ This is a {statement_type} statement - may not have balance sheet data")
                            
                            # Check if we have balance sheet statements
                            balance_sheets = self.supabase.table('financial_statements').select(
                                'period_end, data'
                            ).eq('company_id', company_id).eq('statement_type', 'balance').limit(3).execute()
                            
                            if balance_sheets.data:
                                print(f"\n📋 Found {len(balance_sheets.data)} balance sheet statements:")
                                for bs in balance_sheets.data:
                                    bs_data = bs.get('data', {})
                                    print(f"  {bs['period_end']}: {list(bs_data.keys())}")
                                    
                                    # Look for debt and cash in balance sheet
                                    for field in debt_fields + cash_fields:
                                        if field in bs_data:
                                            value = bs_data[field]
                                            print(f"    {field}: {value}")
                            else:
                                print("❌ No balance sheet statements found")
                
                else:
                    print("❌ No financial statements found for GM")
                    
        except Exception as e:
            print(f"❌ Error examining financial statements: {e}")
    
    def check_alternative_data_sources(self):
        """Check if the data exists in other tables or formats"""
        print(f"\n🔍 CHECKING ALTERNATIVE DATA SOURCES")
        print("=" * 60)
        
        try:
            # Check if there's a separate balance sheet table
            print("📋 Checking for alternative table names...")
            
            # Try to find any table with 'balance' in the name
            # Since we can't list all tables directly, let's check what we know exists
            
            # Check if there are other financial data tables
            print("💰 Checking financial data completeness...")
            
            if gm_company.data:
                company_id = gm_company.data[0]['id']
                
                # Get all financial statements for GM
                all_financials = self.supabase.table('financial_statements').select(
                    'statement_type, period_type, period_end'
                ).eq('company_id', company_id).execute()
                
                if all_financials.data:
                    print(f"Total financial statements: {len(all_financials.data)}")
                    
                    # Group by statement type
                    statement_types = {}
                    for record in all_financials.data:
                        stmt_type = record['statement_type']
                        if stmt_type not in statement_types:
                            statement_types[stmt_type] = 0
                        statement_types[stmt_type] += 1
                    
                    print(f"Statement types: {statement_types}")
                    
                    # Check if we have balance sheets
                    if 'balance' in statement_types:
                        print(f"✅ Found {statement_types['balance']} balance sheet statements")
                        
                        # Get a balance sheet sample
                        balance_sample = self.supabase.table('financial_statements').select(
                            'period_end, data'
                        ).eq('company_id', company_id).eq('statement_type', 'balance').limit(1).execute()
                        
                        if balance_sample.data:
                            bs_data = balance_sample.data[0].get('data', {})
                            print(f"Balance sheet fields: {list(bs_data.keys())}")
                            
                            # Look for any field that might contain debt or cash
                            all_fields = list(bs_data.keys())
                            potential_debt = [f for f in all_fields if any(word in f.lower() for word in ['debt', 'liability', 'loan', 'borrow'])]
                            potential_cash = [f for f in all_fields if any(word in f.lower() for word in ['cash', 'equivalents', 'bank', 'money'])]
                            
                            print(f"Potential debt fields: {potential_debt}")
                            print(f"Potential cash fields: {potential_cash}")
                    else:
                        print("❌ No balance sheet statements found")
                        
                        # Check what statement types we do have
                        print(f"Available statement types: {list(statement_types.keys())}")
                        
                        # Maybe the data is in a different format
                        for stmt_type in statement_types:
                            if stmt_type != 'balance':
                                print(f"\n📊 Examining {stmt_type} statement structure:")
                                sample = self.supabase.table('financial_statements').select(
                                    'period_end, data'
                                ).eq('company_id', company_id).eq('statement_type', stmt_type).limit(1).execute()
                                
                                if sample.data:
                                    data = sample.data[0].get('data', {})
                                    print(f"  Fields: {list(data.keys())}")
                
        except Exception as e:
            print(f"❌ Error checking alternative sources: {e}")
    
    def run_verification(self):
        """Run the complete verification"""
        print("🚀 RAW DATA STRUCTURE VERIFICATION")
        print("=" * 80)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        self.examine_market_data_structure()
        self.examine_financial_statements_structure()
        self.check_alternative_data_sources()
        
        print(f"\n🎉 VERIFICATION COMPLETED")
        print("=" * 60)
        print("This will show us exactly what data fields exist vs. what we assumed")

if __name__ == "__main__":
    verifier = RawDataStructureVerifier()
    verifier.run_verification()








