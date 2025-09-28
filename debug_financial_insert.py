#!/usr/bin/env python3
"""
Debug financial data insertion issues
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import requests
from datetime import datetime

def debug_insertion():
    print("🔍 DEBUGGING FINANCIAL DATA INSERTION")
    print("="*50)
    
    supabase = get_supabase()
    
    # Test with simple AAPL data
    ticker = 'AAPL'
    company_id = '2a3912e3-9752-4b2b-8a7d-c48232a71bad'
    
    # Get one FMP record to test
    fmp_api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
    url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}"
    params = {
        'period': 'annual',
        'from': '2014-01-01',
        'to': '2014-12-31',
        'limit': 1,
        'apikey': fmp_api_key
    }
    
    response = requests.get(url, params=params, timeout=30)
    data = response.json()
    
    if data and isinstance(data, list):
        sample_record = data[0]
        print(f"Sample FMP record keys: {list(sample_record.keys())}")
        
        # Test financial_statements insert
        print("\n1. Testing financial_statements insert...")
        try:
            financial_record = {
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
            
            result = supabase.table('financial_statements').insert(financial_record).execute()
            print(f"✅ financial_statements insert successful")
            
        except Exception as e:
            print(f"❌ financial_statements error: {e}")
            
        # Test mv_financials_simple insert
        print("\n2. Testing mv_financials_simple insert...")
        try:
            mv_record = {
                'company_id': company_id,
                'ticker': ticker,
                'period_end': sample_record.get('date'),
                'period_type': 'annual',
                'statement_type': 'income',
                'calendar_year': sample_record.get('calendarYear'),
                'reporting_currency': sample_record.get('reportedCurrency', 'USD'),
                'data': sample_record,
                'revenue': sample_record.get('revenue'),
                'gross_profit': sample_record.get('grossProfit'),
                'operating_income': sample_record.get('operatingIncome'),
                'ebitda': sample_record.get('ebitda'),
                'net_income': sample_record.get('netIncome'),
                'eps': sample_record.get('eps'),
                'shares_outstanding': sample_record.get('sharesOutstanding')
            }
            
            print(f"Attempting insert with keys: {list(mv_record.keys())}")
            result = supabase.table('mv_financials_simple').insert(mv_record).execute()
            print(f"✅ mv_financials_simple insert successful")
            
        except Exception as e:
            print(f"❌ mv_financials_simple error: {e}")
            
            # Try with minimal data
            print("\n3. Testing minimal mv_financials_simple insert...")
            try:
                minimal_record = {
                    'company_id': company_id,
                    'ticker': ticker,
                    'period_end': sample_record.get('date'),
                    'period_type': 'annual',
                    'statement_type': 'income',
                    'data': sample_record
                }
                
                result = supabase.table('mv_financials_simple').insert(minimal_record).execute()
                print(f"✅ Minimal insert successful")
                
            except Exception as e:
                print(f"❌ Even minimal insert failed: {e}")
    
if __name__ == "__main__":
    debug_insertion()