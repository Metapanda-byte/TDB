#!/usr/bin/env python3
"""
Complete Remaining Data Loads for 6 Companies

Load missing data for: PFE, TSLA, UNH, V, WMT, XOM
- Annual financial statements (2015-2025)  
- Market data (2020-2025)
- Analyst estimates
"""

import requests
import time
from supabase import create_client
from datetime import datetime

# Use existing configuration
FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Companies with missing data
COMPANIES_TO_COMPLETE = ['PFE', 'TSLA', 'UNH', 'V', 'WMT', 'XOM']

def get_company_id(ticker):
    """Get company ID from ticker"""
    result = supabase.table('companies').select('id').eq('ticker', ticker).execute()
    if result.data:
        return result.data[0]['id']
    return None

def load_annual_statements(ticker, company_id):
    """Load annual financial statements"""
    print(f"📊 Loading annual statements for {ticker}...")
    
    statements = ['income-statement', 'balance-sheet-statement', 'cash-flow-statement']
    statement_types = ['income', 'balance', 'cash']
    
    total_loaded = 0
    
    for endpoint, stmt_type in zip(statements, statement_types):
        url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?limit=15&apikey={FMP_API_KEY}"
        
        try:
            response = requests.get(url, timeout=30)
            if response.status_code == 200:
                data = response.json()
                loaded = 0
                
                for item in data:
                    try:
                        result = supabase.table('financial_statements').upsert({
                            'company_id': company_id,
                            'period_end': item.get('date'),
                            'period_type': 'annual',
                            'statement_type': stmt_type,
                            'data': item,
                            'reported_currency': item.get('reportedCurrency', 'USD'),
                            'calendar_year': item.get('calendarYear'),
                            'cik': item.get('cik'),
                            'filing_date': item.get('fillingDate'),
                            'link': item.get('link'),
                            'final_link': item.get('finalLink')
                        }, on_conflict='company_id,period_end,period_type,statement_type').execute()
                        loaded += 1
                    except Exception as e:
                        print(f"   Error inserting {stmt_type}: {e}")
                
                print(f"   ✅ {stmt_type}: {loaded}/{len(data)} records loaded")
                total_loaded += loaded
                time.sleep(0.5)  # Rate limiting
                
        except Exception as e:
            print(f"   ❌ {stmt_type}: API error - {e}")
    
    return total_loaded

def load_market_data(ticker, company_id):
    """Load historical market data"""
    print(f"📈 Loading market data for {ticker}...")
    
    # Load 6 years of market data
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?from=2019-01-01&to=2025-12-31&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            if 'historical' in data:
                historical_data = data['historical']
                loaded = 0
                
                # Insert into appropriate year partition
                for item in historical_data:
                    try:
                        date = item['date']
                        year = int(date.split('-')[0])
                        
                        # Insert into correct year partition
                        table_name = f"market_data_{year}"
                        
                        result = supabase.table(table_name).upsert({
                            'company_id': company_id,
                            'date': date,
                            'open': item.get('open'),
                            'high': item.get('high'),
                            'low': item.get('low'),
                            'close': item.get('close'),
                            'adjusted_close': item.get('adjClose'),
                            'volume': item.get('volume'),
                            'unadjusted_volume': item.get('unadjustedVolume'),
                            'change': item.get('change'),
                            'change_percent': item.get('changePercent'),
                            'vwap': item.get('vwap'),
                            'label': item.get('label'),
                            'change_over_time': item.get('changeOverTime')
                        }, on_conflict='company_id,date').execute()
                        loaded += 1
                    except Exception as e:
                        print(f"   Error inserting market data: {e}")
                
                print(f"   ✅ Market data: {loaded}/{len(historical_data)} records loaded")
                return loaded
                
    except Exception as e:
        print(f"   ❌ Market data: API error - {e}")
    
    return 0

def load_analyst_estimates(ticker, company_id):
    """Load analyst estimates"""
    print(f"🔮 Loading analyst estimates for {ticker}...")
    
    url = f"https://financialmodelingprep.com/api/v3/analyst-estimates/{ticker}?limit=40&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            loaded = 0
            
            for item in data:
                try:
                    result = supabase.table('analyst_estimates').upsert({
                        'company_id': company_id,
                        'estimate_date': item.get('date'),
                        'period_end': item.get('date'),
                        'estimate_type': 'annual',
                        'estimated_revenue_low': item.get('estimatedRevenueLow'),
                        'estimated_revenue_high': item.get('estimatedRevenueHigh'),
                        'estimated_revenue_avg': item.get('estimatedRevenueAvg'),
                        'estimated_eps_low': item.get('estimatedEpsLow'),
                        'estimated_eps_high': item.get('estimatedEpsHigh'),
                        'estimated_eps_avg': item.get('estimatedEpsAvg'),
                        'estimated_ebitda_low': item.get('estimatedEbitdaLow'),
                        'estimated_ebitda_high': item.get('estimatedEbitdaHigh'),
                        'estimated_ebitda_avg': item.get('estimatedEbitdaAvg'),
                        'estimated_net_income_low': item.get('estimatedNetIncomeLow'),
                        'estimated_net_income_high': item.get('estimatedNetIncomeHigh'),
                        'estimated_net_income_avg': item.get('estimatedNetIncomeAvg'),
                        'number_of_estimates': item.get('numberAnalystEstimatedRevenue', 0),
                        'raw_data': item
                    }, on_conflict='company_id,estimate_date,period_end,estimate_type').execute()
                    loaded += 1
                except Exception as e:
                    print(f"   Error inserting estimate: {e}")
            
            print(f"   ✅ Analyst estimates: {loaded}/{len(data)} records loaded")
            return loaded
            
    except Exception as e:
        print(f"   ❌ Analyst estimates: API error - {e}")
    
    return 0

def main():
    """Execute complete data loading"""
    print("🚀 COMPLETING MISSING DATA LOADS")
    print("=" * 60)
    print("TARGET: 6 companies with incomplete data")
    print("GOAL: Achieve 100% coverage across all 27 companies")
    print("=" * 60)
    
    # Get company IDs
    company_ids = {}
    for ticker in COMPANIES_TO_COMPLETE:
        company_id = get_company_id(ticker)
        if company_id:
            company_ids[ticker] = company_id
            print(f"✅ {ticker}: Company ID found")
        else:
            print(f"❌ {ticker}: Company not found in database")
    
    print(f"\n🔄 Loading data for {len(company_ids)} companies...")
    
    total_stats = {
        'financial_statements': 0,
        'market_data': 0,
        'analyst_estimates': 0
    }
    
    for ticker in COMPANIES_TO_COMPLETE:
        if ticker not in company_ids:
            continue
            
        company_id = company_ids[ticker]
        print(f"\n📊 PROCESSING {ticker}")
        print("-" * 40)
        
        # 1. Load annual financial statements
        financial_loaded = load_annual_statements(ticker, company_id)
        total_stats['financial_statements'] += financial_loaded
        
        # 2. Load market data (critical for WMT, XOM)
        if ticker in ['WMT', 'XOM']:
            market_loaded = load_market_data(ticker, company_id)
            total_stats['market_data'] += market_loaded
        
        # 3. Load analyst estimates
        estimates_loaded = load_analyst_estimates(ticker, company_id)
        total_stats['analyst_estimates'] += estimates_loaded
        
        print(f"✅ {ticker} completed: {financial_loaded} financial + {estimates_loaded} estimates")
        time.sleep(1)  # Rate limiting between companies
    
    # Summary
    print(f"\n📈 LOADING COMPLETE!")
    print("=" * 60)
    print(f"✅ Financial statements loaded: {total_stats['financial_statements']}")
    print(f"✅ Market data points loaded: {total_stats['market_data']}")
    print(f"✅ Analyst estimates loaded: {total_stats['analyst_estimates']}")
    
    print(f"\n🔧 NEXT STEPS (run these in Supabase):")
    print("1. Refresh LTM calculations for new companies")
    print("2. Update daily LTM table with new data")
    print("3. Refresh materialized views")
    print("4. Verify 100% coverage across all 27 companies")
    
    print(f"\n🎯 EXPECTED OUTCOME:")
    print("- All 27 companies with complete data")
    print("- 100% coverage for all analytics queries")
    print("- Sub-millisecond performance maintained")

if __name__ == "__main__":
    main()
