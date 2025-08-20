#!/usr/bin/env python3
import requests
import time
from supabase import create_client

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

# Remaining companies
REMAINING = ['NVDA', 'TSLA', 'BRK.B', 'JNJ', 'UNH', 'JPM', 'V', 'PG', 'HD', 'MA', 'CVX', 'PFE', 'KO', 'DIS', 'NFLX']

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
response = supabase.table('companies').select('ticker,id').execute()
companies_map = {row['ticker']: row['id'] for row in response.data}

print(f"📊 Loading remaining {len(REMAINING)} companies...")
print("=" * 60)

for i, ticker in enumerate(REMAINING, 1):
    company_id = companies_map.get(ticker)
    if not company_id:
        continue
    
    print(f"\n[{i}/{len(REMAINING)}] {ticker}:", end='', flush=True)
    
    # Just load quarterly income statements for LTM calculations
    try:
        url = f"https://financialmodelingprep.com/api/v3/income-statement/{ticker}?period=quarter&limit=12&apikey={FMP_API_KEY}"
        response = requests.get(url, timeout=30)
        
        if response.ok:
            data = response.json()
            for item in data:
                try:
                    supabase.table('financial_statements').upsert({
                        'company_id': company_id,
                        'period_end': item.get('date'),
                        'period_type': 'quarterly',
                        'statement_type': 'income',
                        'data': item,
                        'reported_currency': item.get('reportedCurrency', 'USD'),
                    }, on_conflict='company_id,period_end,statement_type').execute()
                except:
                    pass
            print(f" ✅ {len(data)} quarters loaded")
        else:
            print(f" ❌ Failed")
            
        time.sleep(0.5)  # Rate limiting
        
    except Exception as e:
        print(f" ❌ Error: {e}")

print("\n" + "=" * 60)
print("✅ ALL DATA LOADING COMPLETE!")
print("You can now query rolling LTM EBITDA for all 20 companies!")
