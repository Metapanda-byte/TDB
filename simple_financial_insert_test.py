#!/usr/bin/env python3
"""
Simple test to understand the financial insertion error
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests

def test_simple_insert():
    print("🔍 TESTING SIMPLE FINANCIAL INSERTION")
    print("="*50)
    
    supabase = get_supabase()
    
    # Get one real FMP record
    fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
    url = f"https://financialmodelingprep.com/api/v3/income-statement/AAPL"
    params = {
        'period': 'annual',
        'from': '2010-01-01',
        'to': '2014-12-31',
        'limit': 1,
        'apikey': fmp_api_key
    }
    
    response = requests.get(url, params=params, timeout=30)
    data = response.json()
    
    if data and isinstance(data, list):
        sample_record = data[0]
        company_id = '2a3912e3-9752-4b2b-8a7d-c48232a71bad'  # AAPL
        
        # Attempt basic insert
        test_record = {
            'company_id': company_id,
            'period_end': sample_record.get('date'),
            'period_type': 'annual',
            'statement_type': 'income',
            'data': sample_record,
            'reported_currency': sample_record.get('reportedCurrency', 'USD'),
            'calendar_year': sample_record.get('calendarYear'),
            'accepted_date': sample_record.get('acceptedDate'),
            'filing_date': sample_record.get('fillingDate')
        }
        
        print(f"Attempting to insert record for {sample_record.get('date')}")
        print(f"Record keys: {list(test_record.keys())}")
        
        try:
            result = supabase.table('financial_statements').upsert(
                test_record,
                on_conflict='company_id,period_end,period_type,statement_type'
            ).execute()
            print(f"✅ Insert successful!")
            print(f"Result: {result}")
            
        except Exception as e:
            print(f"❌ Insert failed: {e}")
            
            # Try without some fields
            try:
                minimal_record = {
                    'company_id': company_id,
                    'period_end': sample_record.get('date'),
                    'period_type': 'annual', 
                    'statement_type': 'income',
                    'data': sample_record
                }
                
                print(f"\nTrying minimal record...")
                result = supabase.table('financial_statements').upsert(
                    minimal_record,
                    on_conflict='company_id,period_end,period_type,statement_type'
                ).execute()
                print(f"✅ Minimal insert successful!")
                
            except Exception as e2:
                print(f"❌ Even minimal insert failed: {e2}")
    
    # Check current record count
    try:
        current_count = supabase.table('financial_statements').select('*', count='exact').execute()
        print(f"\nCurrent financial_statements record count: {current_count.count}")
    except Exception as e:
        print(f"Error getting count: {e}")

if __name__ == "__main__":
    test_simple_insert()