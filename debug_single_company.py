#!/usr/bin/env python3
"""
Debug Single Company ETL
Examine exactly what's happening with one specific company's ETL process
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import json

def debug_company_etl(ticker):
    """Debug the ETL process for a specific company"""
    print(f"🔍 DEBUGGING ETL FOR {ticker}")
    print("=" * 60)
    
    supabase = get_supabase()
    
    # Get company info
    company = supabase.table('companies').select('id, ticker, name').eq('ticker', ticker).execute()
    if not company.data:
        print(f"❌ Company {ticker} not found")
        return
    
    company_info = company.data[0]
    print(f"Company: {company_info['name']} ({company_info['ticker']})")
    print(f"Company ID: {company_info['id']}")
    
    # Get daily data
    daily_data = supabase.table('market_data_daily').select(
        'date, close_usd, volume, market_cap_usd, shares_outstanding'
    ).eq('ticker', ticker).order('date', desc=True).limit(5).execute()
    
    print(f"\n📈 Daily Data: {len(daily_data.data)} records")
    if daily_data.data:
        print("Sample daily record:")
        print(json.dumps(daily_data.data[0], indent=2, default=str))
    
    # Get financial data
    financial_data = supabase.table('financial_statements').select(
        'period_end, period_type, data, statement_type'
    ).eq('company_id', company_info['id']).order('period_end', desc=True).limit(5).execute()
    
    print(f"\n💰 Financial Data: {len(financial_data.data)} records")
    if financial_data.data:
        print("Sample financial record:")
        sample = financial_data.data[0]
        print(f"  Period: {sample['period_end']} ({sample['period_type']})")
        print(f"  Statement: {sample['statement_type']}")
        print(f"  Data fields: {list(sample['data'].keys())}")
        
        # Check for required fields
        data = sample['data']
        required_fields = ['revenue', 'ebitda', 'netIncome', 'totalDebt', 'cashAndCashEquivalents']
        print(f"\n🔍 Required Field Check:")
        for field in required_fields:
            if field in data:
                value = data[field]
                print(f"  ✅ {field}: {value} (type: {type(value).__name__})")
            else:
                print(f"  ❌ {field}: MISSING")
        
        # Check for alternative field names
        print(f"\n🔍 Alternative Field Names:")
        alt_fields = {
            'net_income': ['netIncome', 'net_income'],
            'total_debt': ['totalDebt', 'total_debt'],
            'cash': ['cashAndCashEquivalents', 'cash', 'cashAndShortTermInvestments']
        }
        
        for expected, alternatives in alt_fields.items():
            found = False
            for alt in alternatives:
                if alt in data:
                    value = data[alt]
                    print(f"  ✅ {expected} -> {alt}: {value}")
                    found = True
                    break
            if not found:
                print(f"  ❌ {expected}: No alternatives found")
    
    # Check if company already has analytics
    existing_analytics = supabase.table('company_financials_analytics_daily').select(
        'ticker', count='exact'
    ).eq('ticker', ticker).execute()
    
    print(f"\n📊 Existing Analytics: {existing_analytics.count} records")
    
    # Try to generate one analytics record manually
    print(f"\n🧪 Manual Analytics Generation Test:")
    if daily_data.data and financial_data.data:
        daily_record = daily_data.data[0]
        fin_record = financial_data.data[0]
        
        print(f"  Daily date: {daily_record['date']}")
        print(f"  Financial date: {fin_record['period_end']}")
        
        # Extract metrics
        data = fin_record['data']
        revenue = data.get('revenue', 0)
        ebitda = data.get('ebitda', 0)
        net_income = data.get('netIncome', 0)
        total_debt = data.get('totalDebt', 0)
        cash = data.get('cashAndCashEquivalents', 0)
        
        print(f"  Revenue: {revenue}")
        print(f"  EBITDA: {ebitda}")
        print(f"  Net Income: {net_income}")
        print(f"  Total Debt: {total_debt}")
        print(f"  Cash: {cash}")
        
        # Calculate TTM
        if fin_record['period_type'] == 'quarterly':
            revenue_ttm = revenue * 4 if revenue else 0
            ebitda_ttm = ebitda * 4 if ebitda else 0
            net_income_ttm = net_income * 4 if net_income else 0
        else:
            revenue_ttm = revenue or 0
            ebitda_ttm = ebitda or 0
            net_income_ttm = net_income or 0
        
        print(f"  Revenue TTM: {revenue_ttm}")
        print(f"  EBITDA TTM: {ebitda_ttm}")
        print(f"  Net Income TTM: {net_income_ttm}")
        
        # Check if we have enough data
        close_price = daily_record.get('close_usd', 0)
        market_cap = daily_record.get('market_cap_usd')
        shares_outstanding = daily_record.get('shares_outstanding')
        
        print(f"  Close Price: {close_price}")
        print(f"  Market Cap: {market_cap}")
        print(f"  Shares Outstanding: {shares_outstanding}")
        
        # Check what's preventing analytics generation
        issues = []
        if not revenue_ttm:
            issues.append("No revenue data")
        if not ebitda_ttm:
            issues.append("No EBITDA data")
        if not net_income_ttm:
            issues.append("No net income data")
        if not market_cap:
            issues.append("No market cap data")
        if not shares_outstanding:
            issues.append("No shares outstanding data")
        
        if issues:
            print(f"\n❌ Issues preventing analytics generation:")
            for issue in issues:
                print(f"  - {issue}")
        else:
            print(f"\n✅ All required data present for analytics generation")

if __name__ == "__main__":
    # Debug a few companies to see the pattern
    test_tickers = ['NVDA', 'AAPL', 'MSFT']
    
    for ticker in test_tickers:
        debug_company_etl(ticker)
        print("\n" + "="*80 + "\n")
