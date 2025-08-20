#!/usr/bin/env python3
"""
Direct FMP Data Loader - Bypasses Edge Function timeouts
Loads data directly from FMP API to Supabase
"""

import os
import requests
import json
import time
import csv
import io
from datetime import datetime
from typing import List, Dict, Any
from supabase import create_client, Client

# Configuration
FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

# Company list
COMPANIES = [
    'AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'TSLA', 'BRK.B',
    'JNJ', 'UNH', 'JPM', 'V', 'PG', 'HD', 'MA', 'CVX', 'PFE', 'KO', 'DIS', 'NFLX'
]

class DirectFMPLoader:
    def __init__(self):
        self.supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.companies_map = self._load_companies_map()
        self.job_id = '29dbacdd-57c3-4663-82b7-df24977e2d6e'
        
    def _load_companies_map(self) -> Dict[str, str]:
        """Load company ticker to ID mapping"""
        response = self.supabase.table('companies').select('ticker,id').in_('ticker', COMPANIES).execute()
        return {row['ticker']: row['id'] for row in response.data}
    
    def load_financial_statements(self, ticker: str, limit: int = 100):
        """Load financial statements for a single company"""
        company_id = self.companies_map.get(ticker)
        if not company_id:
            return {"error": f"Company {ticker} not found"}
        
        results = {}
        
        # Load different statement types
        for statement_type, endpoint in [
            ('income', 'income-statement'),
            ('balance', 'balance-sheet-statement'),
            ('cash_flow', 'cash-flow-statement')
        ]:
            url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?period=quarter&limit={limit}&apikey={FMP_API_KEY}"
            
            print(f"  Fetching {statement_type} statements for {ticker}...")
            response = requests.get(url, timeout=30)
            
            if not response.ok:
                results[statement_type] = {"error": f"HTTP {response.status_code}"}
                continue
            
            data = response.json()
            if not data:
                results[statement_type] = {"error": "No data returned"}
                continue
            
            processed = 0
            for item in data:
                try:
                    # Prepare the data
                    period_date = item.get('date')
                    period_type = item.get('period', 'quarter')
                    
                    # Extract metadata fields
                    metadata_fields = ['reportedCurrency', 'cik', 'fillingDate', 'acceptedDate', 
                                     'calendarYear', 'link', 'finalLink']
                    
                    # All other fields go into data JSONB
                    data_fields = {k: v for k, v in item.items() 
                                 if k not in metadata_fields + ['date', 'period', 'symbol']}
                    
                    # Insert or update
                    self.supabase.rpc('upsert_financial_statement', {
                        'p_ticker': ticker,
                        'p_period_date': period_date,
                        'p_period_type': period_type,
                        'p_statement_type': statement_type,
                        'p_data': data_fields,
                        'p_fmp_metadata': {
                            'reportedCurrency': item.get('reportedCurrency', 'USD'),
                            'cik': item.get('cik'),
                            'fillingDate': item.get('fillingDate'),
                            'acceptedDate': item.get('acceptedDate'),
                            'calendarYear': item.get('calendarYear'),
                            'link': item.get('link'),
                            'finalLink': item.get('finalLink')
                        }
                    }).execute()
                    
                    processed += 1
                except Exception as e:
                    print(f"    Error processing {statement_type} for {period_date}: {e}")
            
            results[statement_type] = {"processed": processed, "total": len(data)}
        
        return results
    
    def load_historical_prices(self, ticker: str):
        """Load historical prices for a company"""
        company_id = self.companies_map.get(ticker)
        if not company_id:
            return {"error": f"Company {ticker} not found"}
        
        url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?apikey={FMP_API_KEY}"
        
        print(f"  Fetching historical prices for {ticker}...")
        response = requests.get(url, timeout=60)
        
        if not response.ok:
            return {"error": f"HTTP {response.status_code}"}
        
        data = response.json()
        if not data.get('historical'):
            return {"error": "No historical data found"}
        
        # Process in batches
        historical = data['historical']
        processed = 0
        batch_size = 100
        
        for i in range(0, len(historical), batch_size):
            batch = historical[i:i + batch_size]
            
            for price in batch:
                try:
                    self.supabase.rpc('upsert_market_data', {
                        'p_ticker': ticker,
                        'p_date': price['date'],
                        'p_open': price.get('open'),
                        'p_high': price.get('high'),
                        'p_low': price.get('low'),
                        'p_close': price.get('close'),
                        'p_adj_close': price.get('adjClose'),
                        'p_volume': price.get('volume'),
                        'p_unadjusted_volume': price.get('unadjustedVolume'),
                        'p_change': price.get('change'),
                        'p_change_percent': price.get('changePercent'),
                        'p_vwap': price.get('vwap'),
                        'p_change_over_time': price.get('changeOverTime')
                    }).execute()
                    processed += 1
                except Exception as e:
                    print(f"    Error: {e}")
            
            print(f"    Loaded {processed}/{len(historical)} price records...")
        
        return {"ticker": ticker, "processed": processed, "total": len(historical)}
    
    def load_all_companies(self):
        """Load all data for all companies"""
        print("Starting Direct FMP Data Loader")
        print("=" * 60)
        print(f"Loading data for {len(COMPANIES)} companies")
        print("=" * 60)
        
        for i, ticker in enumerate(COMPANIES, 1):
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Processing {ticker} ({i}/{len(COMPANIES)})")
            
            try:
                # Load financial statements
                print(f"Loading financial statements for {ticker}...")
                financials_result = self.load_financial_statements(ticker)
                print(f"  Results: {json.dumps(financials_result, indent=2)}")
                
                # Load historical prices
                print(f"Loading historical prices for {ticker}...")
                prices_result = self.load_historical_prices(ticker)
                print(f"  Results: {prices_result}")
                
                # Rate limiting
                time.sleep(2)
                
            except Exception as e:
                print(f"Error processing {ticker}: {e}")
                time.sleep(5)
        
        print("\n" + "=" * 60)
        print("Data loading complete!")
        print("=" * 60)
        
        # Run final computations
        print("\nRunning LTM calculations...")
        try:
            self.supabase.rpc('compute_historical_ltm_metrics').execute()
            print("✅ LTM calculations complete")
        except Exception as e:
            print(f"❌ Error in LTM calculations: {e}")

if __name__ == "__main__":
    loader = DirectFMPLoader()
    loader.load_all_companies()
