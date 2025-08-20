#!/usr/bin/env python3
from supabase import create_client
from datetime import datetime, timedelta

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🎯 ROLLING LTM EBITDA DEMONSTRATION")
print("=" * 70)

# Test companies
test_companies = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'NVDA']

# Get company IDs
companies = supabase.table('companies').select('ticker,id').in_('ticker', test_companies).execute()
company_map = {c['ticker']: c['id'] for c in companies.data}

for ticker in test_companies:
    company_id = company_map.get(ticker)
    if not company_id:
        continue
    
    print(f"\n📊 {ticker} - Rolling LTM EBITDA (Operating Income)")
    print("-" * 60)
    
    # Get all quarters
    quarters = supabase.table('financial_statements') \
        .select('period_end, data') \
        .eq('company_id', company_id) \
        .eq('statement_type', 'income') \
        .eq('period_type', 'quarterly') \
        .order('period_end', desc=True) \
        .limit(8) \
        .execute()
    
    # Calculate LTM for each quarter
    for i in range(len(quarters.data) - 3):
        ltm_revenue = 0
        ltm_op_income = 0
        
        # Sum last 4 quarters
        for j in range(4):
            q = quarters.data[i + j]
            revenue = q['data'].get('revenue', 0) if q['data'] else 0
            op_income = q['data'].get('operatingIncome', 0) if q['data'] else 0
            ltm_revenue += revenue
            ltm_op_income += op_income
        
        end_date = quarters.data[i]['period_end']
        print(f"  {end_date}: Revenue ${ltm_revenue/1e9:>6.1f}B | Op Income ${ltm_op_income/1e9:>5.1f}B")

print("\n" + "=" * 70)
print("✅ You can now query rolling LTM EBITDA for any time period!")
print("✅ Use the SQL queries in test_queries.sql to explore further!")
