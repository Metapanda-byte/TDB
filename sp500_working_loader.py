#!/usr/bin/env python3
"""
S&P 500 Working Loader - Minimal Data Approach
Only loads essential fields that definitely work
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import requests
import time
from datetime import datetime
from tdb_context import get_supabase

sys.stdout.flush()

print("✅ S&P 500 WORKING LOADER - MINIMAL APPROACH")
print("=" * 55)
print(f"📅 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("🎯 Using only ESSENTIAL fields that work")
sys.stdout.flush()

def load_financial_data_minimal():
    """Load financial data using minimal working approach"""
    
    supabase = get_supabase()
    api_key = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
    
    # Companies that need financial data (from previous analysis)
    companies_needing_data = [
        'BX', 'RTX', 'T', 'PEP', 'UBER', 'TXN', 'VZ', 'TMO', 'NOW', 'INTU',
        'BKNG', 'BLK', 'C', 'SCHW', 'QCOM', 'ISRG', 'SPGI', 'ANET', 'ACN', 'AMGN',
        'BSX', 'NEE', 'ADBE'
    ]
    
    # Get company IDs
    print("📊 Getting company IDs...")
    sys.stdout.flush()
    
    existing_companies = supabase.table('companies').select('ticker, id').execute()
    company_map = {c['ticker']: c['id'] for c in existing_companies.data}
    
    results = {'success': [], 'failed': [], 'total_records': 0}
    
    print(f"🚀 Loading financial data for {len(companies_needing_data)} companies")
    print("Using MINIMAL field approach for guaranteed success")
    sys.stdout.flush()
    
    for i, ticker in enumerate(companies_needing_data, 1):
        if ticker not in company_map:
            print(f"[{i:2}/23] ❌ {ticker}: Not found in companies table")
            sys.stdout.flush()
            results['failed'].append(ticker)
            continue
        
        company_id = company_map[ticker]
        progress = (i / len(companies_needing_data)) * 100
        
        print(f"\\n[{i:2}/23] 📊 {ticker} ({progress:5.1f}%)")
        sys.stdout.flush()
        
        company_records = 0
        
        # Load income statements with minimal data
        try:
            print(f"  📈 Income statements...")
            sys.stdout.flush()
            
            url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?period=quarter&limit=20&apikey={api_key}"
            response = requests.get(url, timeout=15)
            
            if response.ok and response.json():
                data = response.json()
                
                for item in data:
                    try:
                        # MINIMAL data - only what we know works
                        minimal_record = {
                            'company_id': company_id,
                            'period_end': item.get('date'),
                            'period_type': 'quarterly',
                            'statement_type': 'income',
                            'data': item  # Store full JSON for later processing
                        }
                        
                        result = supabase.table('financial_statements').insert(minimal_record).execute()
                        
                        if result.data:
                            company_records += 1
                            
                    except Exception as e:
                        if 'duplicate' not in str(e).lower():
                            print(f"    ⚠️  Income record error: {str(e)[:40]}")
                            sys.stdout.flush()
        
        except Exception as e:
            print(f"    ❌ Income API error: {e}")
            sys.stdout.flush()
        
        # Load balance sheets with minimal data
        try:
            print(f"  📊 Balance sheets...")
            sys.stdout.flush()
            
            url = f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/{ticker}?period=quarter&limit=20&apikey={api_key}"
            response = requests.get(url, timeout=15)
            
            if response.ok and response.json():
                data = response.json()
                
                for item in data:
                    try:
                        # MINIMAL data - only what we know works
                        minimal_record = {
                            'company_id': company_id,
                            'period_end': item.get('date'),
                            'period_type': 'quarterly', 
                            'statement_type': 'balance',
                            'data': item  # Store full JSON for later processing
                        }
                        
                        result = supabase.table('financial_statements').insert(minimal_record).execute()
                        
                        if result.data:
                            company_records += 1
                            
                    except Exception as e:
                        if 'duplicate' not in str(e).lower():
                            print(f"    ⚠️  Balance record error: {str(e)[:40]}")
                            sys.stdout.flush()
        
        except Exception as e:
            print(f"    ❌ Balance API error: {e}")
            sys.stdout.flush()
        
        if company_records > 0:
            results['success'].append(ticker)
            print(f"  ✅ {ticker}: {company_records} financial records loaded")
        else:
            results['failed'].append(ticker)
            print(f"  ❌ {ticker}: No records loaded")
        
        results['total_records'] += company_records
        sys.stdout.flush()
        
        # Progress checkpoint every 5 companies
        if i % 5 == 0:
            print(f"\\n📊 CHECKPOINT: {i}/23 companies processed")
            print(f"   ✅ Success: {len(results['success'])}")
            print(f"   📈 Total records: {results['total_records']:,}")
            sys.stdout.flush()
        
        # Rate limiting
        time.sleep(0.8)
    
    # Final summary
    print(f"\\n" + "=" * 60)
    print(f"🎉 S&P 500 FINANCIAL DATA LOADING COMPLETE!")
    print(f"=" * 60)
    
    success_rate = (len(results['success']) / len(companies_needing_data)) * 100
    print(f"✅ Success rate: {len(results['success'])}/{len(companies_needing_data)} ({success_rate:.1f}%)")
    print(f"📈 Total financial records loaded: {results['total_records']:,}")
    
    if results['success']:
        print(f"\\n✅ SUCCESSFUL COMPANIES ({len(results['success'])}):")
        print(f"   {', '.join(results['success'])}")
    
    if results['failed']:
        print(f"\\n❌ FAILED COMPANIES ({len(results['failed'])}):")
        print(f"   {', '.join(results['failed'])}")
    
    print(f"\\n🎯 NEXT STEPS:")
    print(f"• Run ETL pipeline to populate computed fields")
    print(f"• Refresh materialized views")
    print(f"• Verify data quality")
    
    sys.stdout.flush()
    return results

def main():
    print("🎯 S&P 500 WORKING LOADER")
    print("Loading financial data with minimal field approach")
    sys.stdout.flush()
    
    return load_financial_data_minimal()

if __name__ == "__main__":
    results = main()
    
    # Quick verification
    from tdb_context import get_supabase
    supabase = get_supabase()
    
    print("\\n🔍 QUICK VERIFICATION:")
    financial_count = supabase.table('financial_statements').select('*', count='exact').execute()
    print(f"📊 Total financial_statements records: {financial_count.count:,}")
    sys.stdout.flush()