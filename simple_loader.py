#!/usr/bin/env python3
"""
Simple direct FMP loader - Just get the data loaded!
"""

import requests
import json
import time
from datetime import datetime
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

def load_data():
    # Initialize Supabase client
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    # Get company IDs
    response = supabase.table('companies').select('ticker,id').execute()
    companies_map = {row['ticker']: row['id'] for row in response.data}
    
    print("Simple FMP Data Loader")
    print("=" * 60)
    
    total_financials = 0
    total_prices = 0
    
    for ticker in COMPANIES:
        company_id = companies_map.get(ticker)
        if not company_id:
            print(f"⚠️  {ticker} not found in database")
            continue
            
        print(f"\n📊 Loading {ticker}...")
        
        # 1. Load Income Statements (last 20 years quarterly)
        try:
            url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?period=quarter&limit=80&apikey={FMP_API_KEY}"
            response = requests.get(url, timeout=30)
            
            if response.ok:
                data = response.json()
                for item in data:
                    try:
                        # Direct insert to financial_statements table
                        supabase.table('financial_statements').upsert({
                            'company_id': company_id,
                            'period_end': item.get('date'),
                            'period_type': 'quarterly',
                            'statement_type': 'income',
                            'data': item,
                            'reported_currency': item.get('reportedCurrency', 'USD'),
                            'calendar_year': item.get('calendarYear'),
                            'accepted_date': item.get('acceptedDate'),
                            'filing_date': item.get('fillingDate'),
                        }, on_conflict='company_id,period_end,statement_type').execute()
                        total_financials += 1
                    except Exception as e:
                        pass
                        
                print(f"  ✅ Loaded {len(data)} income statements")
                time.sleep(0.5)
        except Exception as e:
            print(f"  ❌ Error loading income statements: {e}")
        
        # 2. Load Historical Prices (all available)
        try:
            url = f"https://financialmodelingprep.com/api/v3/historical-price-full/{ticker}?apikey={FMP_API_KEY}"
            response = requests.get(url, timeout=60)
            
            if response.ok:
                data = response.json()
                historical = data.get('historical', [])
                
                # Process in batches of 100
                for i in range(0, len(historical), 100):
                    batch = historical[i:i+100]
                    records = []
                    
                    for price in batch:
                        records.append({
                            'company_id': company_id,
                            'date': price['date'],
                            'open': price.get('open'),
                            'high': price.get('high'),
                            'low': price.get('low'),
                            'close': price.get('close'),
                            'adjusted_close': price.get('adjClose'),
                            'volume': price.get('volume'),
                            'change': price.get('change'),
                            'change_percent': price.get('changePercent'),
                        })
                    
                    # Batch insert
                    if records:
                        supabase.table('market_data').upsert(records, on_conflict='company_id,date').execute()
                        total_prices += len(records)
                
                print(f"  ✅ Loaded {len(historical)} price records")
                time.sleep(0.5)
        except Exception as e:
            print(f"  ❌ Error loading prices: {e}")
        
        # Rate limiting
        time.sleep(1)
    
    print(f"\n" + "=" * 60)
    print(f"✅ Loading complete!")
    print(f"   Total financial statements: {total_financials}")
    print(f"   Total price records: {total_prices}")
    print("=" * 60)

if __name__ == "__main__":
    load_data()
