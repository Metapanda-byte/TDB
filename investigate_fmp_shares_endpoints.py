#!/usr/bin/env python3
"""
Investigate FMP Shares Endpoints
Check whether the issue is with FMP endpoints for shares outstanding data
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import requests
import json
import os

class FMPSharesEndpointInvestigator:
    def __init__(self):
        self.supabase = get_supabase()
        # Get FMP API key from environment or config
        self.fmp_api_key = os.getenv('FMP_API_KEY') or "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
        if not self.fmp_api_key:
            print("⚠️ FMP_API_KEY not found in environment variables")
            print("Please set FMP_API_KEY environment variable to test FMP endpoints")
    
    def check_fmp_shares_endpoints(self):
        """Check FMP API endpoints for shares outstanding data"""
        print("🔍 INVESTIGATING FMP SHARES ENDPOINTS")
        print("=" * 80)
        
        if not self.fmp_api_key:
            print("❌ Cannot test FMP endpoints without API key")
            return
        
        # Test companies with known shares data issues
        test_tickers = ['BBY', 'AAPL', 'GM', 'MSFT']
        
        print(f"Testing FMP endpoints for: {', '.join(test_tickers)}")
        print()
        
        for ticker in test_tickers:
            print(f"📊 Testing {ticker}...")
            
            # Test 1: Company Profile endpoint
            self.test_company_profile_endpoint(ticker)
            
            # Test 2: Shares Outstanding endpoint
            self.test_shares_outstanding_endpoint(ticker)
            
            # Test 3: Market Cap endpoint
            self.test_market_cap_endpoint(ticker)
            
            print("-" * 60)
    
    def test_company_profile_endpoint(self, ticker):
        """Test FMP Company Profile endpoint for shares data"""
        print(f"  🔍 Company Profile Endpoint:")
        
        try:
            url = f"https://financialmodelingprep.com/api/v3/profile/{ticker}?apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data and len(data) > 0:
                    company = data[0]
                    
                    # Look for shares-related fields
                    shares_fields = {}
                    for key, value in company.items():
                        if 'share' in key.lower() or 'outstanding' in key.lower():
                            shares_fields[key] = value
                    
                    if shares_fields:
                        print(f"    ✅ Found shares data:")
                        for field, value in shares_fields.items():
                            print(f"      {field}: {value}")
                    else:
                        print(f"    ❌ No shares fields found")
                    
                    # Check for market cap
                    market_cap = company.get('mktCap')
                    if market_cap:
                        print(f"    Market Cap: ${market_cap:,.0f}")
                    else:
                        print(f"    Market Cap: Not found")
                        
                else:
                    print(f"    ❌ No data returned")
            else:
                print(f"    ❌ HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")
    
    def test_shares_outstanding_endpoint(self, ticker):
        """Test FMP Shares Outstanding endpoint"""
        print(f"  🔍 Shares Outstanding Endpoint:")
        
        try:
            # Try different possible endpoints for shares data
            endpoints = [
                f"https://financialmodelingprep.com/api/v3/shares-outstanding/{ticker}?apikey={self.fmp_api_key}",
                f"https://financialmodelingprep.com/api/v3/enterprise-values/{ticker}?apikey={self.fmp_api_key}",
                f"https://financialmodelingprep.com/api/v3/quote/{ticker}?apikey={self.fmp_api_key}"
            ]
            
            for i, url in enumerate(endpoints):
                try:
                    response = requests.get(url, timeout=10)
                    
                    if response.status_code == 200:
                        data = response.json()
                        if data and len(data) > 0:
                            print(f"    ✅ Endpoint {i+1} returned data:")
                            
                            # Look for shares data in response
                            if isinstance(data, list):
                                sample_record = data[0]
                            else:
                                sample_record = data
                            
                            # Check for shares-related fields
                            shares_found = False
                            for key, value in sample_record.items():
                                if 'share' in key.lower() or 'outstanding' in key.lower():
                                    print(f"      {key}: {value}")
                                    shares_found = True
                            
                            if not shares_found:
                                print(f"      No shares fields found in response")
                                print(f"      Sample fields: {list(sample_record.keys())[:10]}")
                        else:
                            print(f"    ❌ Endpoint {i+1}: No data returned")
                    else:
                        print(f"    ❌ Endpoint {i+1}: HTTP {response.status_code}")
                        
                except Exception as e:
                    print(f"    ❌ Endpoint {i+1}: Error - {e}")
                    
        except Exception as e:
            print(f"    ❌ Error testing endpoints: {e}")
    
    def test_market_cap_endpoint(self, ticker):
        """Test FMP Market Cap endpoint"""
        print(f"  🔍 Market Cap Endpoint:")
        
        try:
            url = f"https://financialmodelingprep.com/api/v3/quote/{ticker}?apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data and len(data) > 0:
                    quote = data[0]
                    
                    # Look for market cap and shares data
                    market_cap = quote.get('marketCap')
                    shares_outstanding = quote.get('sharesOutstanding')
                    
                    if market_cap:
                        print(f"    ✅ Market Cap: ${market_cap:,.0f}")
                    else:
                        print(f"    ❌ Market Cap: Not found")
                    
                    if shares_outstanding:
                        print(f"    ✅ Shares Outstanding: {shares_outstanding:,.0f}")
                    else:
                        print(f"    ❌ Shares Outstanding: Not found")
                    
                    # Check if we can calculate market cap
                    if market_cap and shares_outstanding:
                        price = quote.get('price')
                        if price:
                            calculated_cap = price * shares_outstanding
                            difference = abs(calculated_cap - market_cap)
                            percentage_diff = (difference / market_cap * 100) if market_cap != 0 else 0
                            print(f"    Price: ${price:.2f}")
                            print(f"    Calculated Market Cap: ${calculated_cap:,.0f}")
                            print(f"    Difference: {percentage_diff:.2f}%")
                else:
                    print(f"    ❌ No data returned")
            else:
                print(f"    ❌ HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")
    
    def check_historical_shares_data(self, ticker):
        """Check if FMP provides historical shares data"""
        print(f"  🔍 Historical Shares Data:")
        
        try:
            # Try to get historical shares data
            url = f"https://financialmodelingprep.com/api/v3/historical-shares-outstanding/{ticker}?apikey={self.fmp_api_key}"
            response = requests.get(url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                if data and len(data) > 0:
                    print(f"    ✅ Historical shares data available:")
                    print(f"      Records: {len(data)}")
                    
                    # Show sample data
                    sample_records = data[:3]
                    for record in sample_records:
                        date = record.get('date', 'Unknown')
                        shares = record.get('sharesOutstanding', 'Unknown')
                        print(f"      {date}: {shares:,.0f}" if isinstance(shares, (int, float)) else f"      {date}: {shares}")
                else:
                    print(f"    ❌ No historical shares data")
            else:
                print(f"    ❌ HTTP {response.status_code}: {response.text}")
                
        except Exception as e:
            print(f"    ❌ Error: {e}")
    
    def compare_fmp_vs_database_data(self):
        """Compare FMP data with what's in our database"""
        print(f"\n🔍 COMPARING FMP vs DATABASE DATA")
        print("=" * 80)
        
        if not self.fmp_api_key:
            print("❌ Cannot compare without FMP API key")
            return
        
        # Test with a company that has market cap in our database
        test_ticker = 'BBY'
        
        print(f"Comparing {test_ticker} data:")
        
        # Get database data
        db_data = self.supabase.table('market_data_daily').select(
            'date, close_usd, shares_outstanding, market_cap_usd'
        ).eq('ticker', test_ticker).not_.is_('market_cap_usd', 'null').limit(1).execute()
        
        if db_data.data:
            db_record = db_data.data[0]
            print(f"  Database:")
            print(f"    Date: {db_record['date']}")
            print(f"    Price: ${db_record['close_usd']:.2f}")
            print(f"    Shares: {db_record['shares_outstanding']}")
            print(f"    Market Cap: ${db_record['market_cap_usd']:,.0f}")
            
            # Get FMP data
            try:
                url = f"https://financialmodelingprep.com/api/v3/quote/{test_ticker}?apikey={self.fmp_api_key}"
                response = requests.get(url, timeout=10)
                
                if response.status_code == 200:
                    fmp_data = response.json()
                    if fmp_data and len(fmp_data) > 0:
                        fmp_record = fmp_data[0]
                        
                        print(f"  FMP API:")
                        print(f"    Price: ${fmp_record.get('price', 'N/A')}")
                        print(f"    Shares: {fmp_record.get('sharesOutstanding', 'N/A')}")
                        print(f"    Market Cap: ${fmp_record.get('marketCap', 'N/A'):,.0f}" if fmp_record.get('marketCap') else "    Market Cap: N/A")
                        
                        # Compare market cap
                        fmp_market_cap = fmp_record.get('marketCap')
                        if fmp_market_cap and db_record['market_cap_usd']:
                            difference = abs(fmp_market_cap - db_record['market_cap_usd'])
                            percentage_diff = (difference / db_record['market_cap_usd'] * 100)
                            print(f"  Comparison:")
                            print(f"    Market Cap Difference: ${difference:,.0f} ({percentage_diff:.2f}%)")
                    else:
                        print(f"  FMP API: No data returned")
                else:
                    print(f"  FMP API: HTTP {response.status_code}")
                    
            except Exception as e:
                print(f"  FMP API: Error - {e}")
    
    def run_investigation(self):
        """Run the complete FMP investigation"""
        print("🚀 FMP SHARES ENDPOINTS INVESTIGATION")
        print("=" * 80)
        print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        self.check_fmp_shares_endpoints()
        self.compare_fmp_vs_database_data()
        
        print(f"\n🎉 FMP INVESTIGATION COMPLETED")
        print("=" * 60)
        print("This investigation will reveal:")
        print("  1. Whether FMP provides shares outstanding data")
        print("  2. If the issue is with FMP endpoints")
        print("  3. How FMP data compares to our database")
        print("  4. Whether shares data corruption happens during ETL")

if __name__ == "__main__":
    investigator = FMPSharesEndpointInvestigator()
    investigator.run_investigation()
