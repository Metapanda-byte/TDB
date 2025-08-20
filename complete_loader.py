#!/usr/bin/env python3
"""
Complete loader - Load all financial statement types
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

COMPANIES = ['AAPL', 'MSFT', 'AMZN', 'GOOGL', 'META', 'NVDA', 'TSLA', 'BRK.B',
             'JNJ', 'UNH', 'JPM', 'V', 'PG', 'HD', 'MA', 'CVX', 'PFE', 'KO', 'DIS', 'NFLX']

def load_complete_data():
    supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    # Get company IDs
    response = supabase.table('companies').select('ticker,id').execute()
    companies_map = {row['ticker']: row['id'] for row in response.data}
    
    print("📊 Loading Complete Financial Data")
    print("=" * 60)
    
    # Statement types to load
    statement_types = [
        ('income-statement', 'income'),
        ('balance-sheet-statement', 'balance'),
        ('cash-flow-statement', 'cash_flow')
    ]
    
    for ticker in COMPANIES[:5]:  # Start with first 5 companies
        company_id = companies_map.get(ticker)
        if not company_id:
            continue
            
        print(f"\n📈 {ticker}:")
        
        for endpoint, stmt_type in statement_types:
            try:
                # Annual data (20 years)
                url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?limit=20&apikey={FMP_API_KEY}"
                response = requests.get(url, timeout=30)
                
                if response.ok:
                    data = response.json()
                    for item in data:
                        try:
                            supabase.table('financial_statements').upsert({
                                'company_id': company_id,
                                'period_end': item.get('date'),
                                'period_type': 'annual',
                                'statement_type': stmt_type,
                                'data': item,
                                'reported_currency': item.get('reportedCurrency', 'USD'),
                            }, on_conflict='company_id,period_end,statement_type').execute()
                        except:
                            pass
                    print(f"  ✅ {stmt_type}: {len(data)} annual")
                
                # Quarterly data (last 8 quarters for LTM calculations)
                url = f"https://financialmodelingprep.com/api/v3/{endpoint}/{ticker}?period=quarter&limit=8&apikey={FMP_API_KEY}"
                response = requests.get(url, timeout=30)
                
                if response.ok:
                    data = response.json()
                    for item in data:
                        try:
                            supabase.table('financial_statements').upsert({
                                'company_id': company_id,
                                'period_end': item.get('date'),
                                'period_type': 'quarterly',
                                'statement_type': stmt_type,
                                'data': item,
                                'reported_currency': item.get('reportedCurrency', 'USD'),
                            }, on_conflict='company_id,period_end,statement_type').execute()
                        except:
                            pass
                    print(f"  ✅ {stmt_type}: {len(data)} quarterly")
                    
                time.sleep(0.5)  # Rate limiting
                
            except Exception as e:
                print(f"  ❌ Error {stmt_type}: {e}")
    
    print("\n" + "=" * 60)
    print("✅ Financial data loading complete!")
    
    # Now test LTM calculation
    print("\n🧮 Testing LTM EBITDA Calculation for AAPL:")
    aapl_id = companies_map.get('AAPL')
    
    # Get last 4 quarters
    quarters = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', aapl_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=True) \
        .limit(4) \
        .execute()
    
    ltm_revenue = 0
    ltm_ebitda = 0
    
    for q in quarters.data:
        revenue = q['data'].get('revenue', 0) if q['data'] else 0
        ebitda = q['data'].get('operatingIncome', 0) if q['data'] else 0  # Using operating income as proxy
        ltm_revenue += revenue
        ltm_ebitda += ebitda
        print(f"  Q: {q['period_end']} - Revenue: ${revenue/1e9:.2f}B, OpIncome: ${ebitda/1e9:.2f}B")
    
    print(f"\n  💰 LTM Revenue: ${ltm_revenue/1e9:.2f}B")
    print(f"  💰 LTM Operating Income: ${ltm_ebitda/1e9:.2f}B")

if __name__ == "__main__":
    load_complete_data()
