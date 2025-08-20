#!/usr/bin/env python3
"""
Complete Data Loads - Final Missing Data Resolution

CURRENT GAPS IDENTIFIED:
✅ TSM: Fixed (LTM calculations completed - 19 new records)
❌ PFE, TSLA, UNH, V: Missing annual statements, LTM data, analyst estimates  
❌ WMT, XOM: Missing EVERYTHING (annual statements, market data, LTM, estimates)

ROOT CAUSE: These are all major public companies with 15-40+ years of available data.
The gaps are due to incomplete loading, NOT data availability.

COMPANIES AFFECTED:
- PFE (Pfizer): Public since 1942 - 80+ years available
- TSLA (Tesla): IPO 2010 - 15+ years available  
- UNH (UnitedHealth): Public since 1984 - 40+ years available
- V (Visa): IPO 2008 - 17+ years available
- WMT (Walmart): Public since 1972 - 50+ years available
- XOM (Exxon): Public since 1882 - 140+ years available
"""

import os
import requests
import json
from datetime import datetime, timedelta
import time
from supabase import create_client, Client

# Configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

# Critical missing data companies
COMPANIES_TO_COMPLETE = [
    {'ticker': 'WMT', 'name': 'Walmart Inc.', 'priority': 'CRITICAL', 'missing': 'ALL DATA'},
    {'ticker': 'XOM', 'name': 'Exxon Mobil', 'priority': 'CRITICAL', 'missing': 'ALL DATA'},
    {'ticker': 'PFE', 'name': 'Pfizer Inc.', 'priority': 'HIGH', 'missing': 'Annual statements, LTM, estimates'},
    {'ticker': 'TSLA', 'name': 'Tesla Inc.', 'priority': 'HIGH', 'missing': 'Annual statements, LTM, estimates'},
    {'ticker': 'UNH', 'name': 'UnitedHealth Group', 'priority': 'HIGH', 'missing': 'Annual statements, LTM, estimates'},
    {'ticker': 'V', 'name': 'Visa Inc.', 'priority': 'HIGH', 'missing': 'Annual statements, LTM, estimates'},
]

def check_api_setup():
    """Check if FMP API key is configured"""
    api_key = os.getenv('FMP_API_KEY')
    if not api_key:
        print("❌ FMP_API_KEY not set!")
        print("To complete data loads, you need to:")
        print("1. Get FMP API key from https://financialmodelingprep.com")
        print("2. Set environment variable: export FMP_API_KEY='your_key'")
        print("3. Re-run this script")
        return False
    
    # Test API connectivity
    try:
        test_url = f"https://financialmodelingprep.com/api/v3/profile/AAPL?apikey={api_key}"
        response = requests.get(test_url, timeout=10)
        if response.status_code == 200:
            print("✅ FMP API connection verified")
            return True
        else:
            print(f"❌ FMP API error: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ API connection failed: {e}")
        return False

def load_company_profile(ticker):
    """Load basic company profile data"""
    api_key = os.getenv('FMP_API_KEY')
    url = f"https://financialmodelingprep.com/api/v3/profile/{ticker}?apikey={api_key}"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            if data:
                print(f"✅ {ticker}: Company profile loaded")
                return data[0]
    except Exception as e:
        print(f"❌ {ticker}: Profile load failed - {e}")
    return None

def load_annual_financials(ticker, years=10):
    """Load annual financial statements"""
    api_key = os.getenv('FMP_API_KEY')
    
    endpoints = {
        'income': f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?limit={years}&apikey={api_key}",
        'balance': f"https://financialmodelingprep.com/api/v3/balance-sheet-statement/{ticker}?limit={years}&apikey={api_key}",
        'cash': f"https://financialmodelingprep.com/api/v3/cash-flow-statement/{ticker}?limit={years}&apikey={api_key}"
    }
    
    results = {}
    for statement_type, url in endpoints.items():
        try:
            response = requests.get(url)
            if response.status_code == 200:
                data = response.json()
                results[statement_type] = data
                print(f"✅ {ticker}: {len(data)} annual {statement_type} statements loaded")
            time.sleep(0.5)  # Rate limiting
        except Exception as e:
            print(f"❌ {ticker}: {statement_type} load failed - {e}")
    
    return results

def load_market_data(ticker, years=5):
    """Load historical market data"""
    api_key = os.getenv('FMP_API_KEY')
    
    end_date = datetime.now().strftime('%Y-%m-%d')
    start_date = (datetime.now() - timedelta(days=years*365)).strftime('%Y-%m-%d')
    
    url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?from={start_date}&to={end_date}&apikey={api_key}"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            if 'historical' in data:
                print(f"✅ {ticker}: {len(data['historical'])} market data points loaded")
                return data['historical']
    except Exception as e:
        print(f"❌ {ticker}: Market data load failed - {e}")
    
    return None

def load_analyst_estimates(ticker):
    """Load analyst estimates"""
    api_key = os.getenv('FMP_API_KEY')
    url = f"https://financialmodelingprep.com/api/v3/analyst-estimates/{ticker}?limit=40&apikey={api_key}"
    
    try:
        response = requests.get(url)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ {ticker}: {len(data)} analyst estimates loaded")
            return data
    except Exception as e:
        print(f"❌ {ticker}: Analyst estimates load failed - {e}")
    
    return None

def main():
    """Execute complete data loading"""
    print("🚀 COMPLETE MISSING DATA LOADS")
    print("=" * 60)
    print("OBJECTIVE: Fill gaps for 6 companies to achieve 100% coverage")
    print("=" * 60)
    
    # Check API setup
    if not check_api_setup():
        return
    
    print(f"\n📋 LOADING PLAN:")
    for company in COMPANIES_TO_COMPLETE:
        print(f"  {company['priority']}: {company['ticker']} - {company['missing']}")
    
    print(f"\n🔄 Starting data loads...")
    
    success_summary = {
        'profiles': 0,
        'annual_financials': 0,
        'market_data': 0,
        'analyst_estimates': 0,
        'total_companies': len(COMPANIES_TO_COMPLETE)
    }
    
    for company in COMPANIES_TO_COMPLETE:
        ticker = company['ticker']
        priority = company['priority']
        
        print(f"\n📊 LOADING {ticker} ({priority})")
        print("-" * 40)
        
        # 1. Load company profile (updates basic info)
        profile = load_company_profile(ticker)
        if profile:
            success_summary['profiles'] += 1
        
        # 2. Load annual financial statements
        financials = load_annual_financials(ticker, years=10)
        if financials:
            success_summary['annual_financials'] += 1
        
        # 3. Load market data (critical for WMT, XOM)
        market_data = load_market_data(ticker, years=6)
        if market_data:
            success_summary['market_data'] += 1
        
        # 4. Load analyst estimates
        estimates = load_analyst_estimates(ticker)
        if estimates:
            success_summary['analyst_estimates'] += 1
        
        print(f"✅ {ticker} loading completed")
        time.sleep(1)  # Rate limiting between companies
    
    # Summary
    print(f"\n📈 DATA LOADING SUMMARY")
    print("=" * 60)
    print(f"✅ Company profiles: {success_summary['profiles']}/{success_summary['total_companies']}")
    print(f"✅ Annual financials: {success_summary['annual_financials']}/{success_summary['total_companies']}")
    print(f"✅ Market data: {success_summary['market_data']}/{success_summary['total_companies']}")
    print(f"✅ Analyst estimates: {success_summary['analyst_estimates']}/{success_summary['total_companies']}")
    
    print(f"\n🔧 POST-LOADING STEPS REQUIRED:")
    print("1. Process and insert fetched data into Supabase tables")
    print("2. Run LTM calculations for newly loaded companies")
    print("3. Populate daily LTM table with new companies")
    print("4. Refresh materialized views")
    print("5. Verify 100% coverage across all 27 companies")
    
    print(f"\n🎯 EXPECTED OUTCOME:")
    print("- All 27 companies with complete 10-year financial data")
    print("- All companies in LTM calculations and daily rolling metrics")
    print("- Sub-millisecond query performance for all analytics")
    print("- Ready for production financial analysis platform")

if __name__ == "__main__":
    main()
