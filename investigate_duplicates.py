import pandas as pd
from collections import Counter, defaultdict
from supabase import create_client

SUPABASE_URL = 'https://oszqfdvozfojbvunerdw.supabase.co'
SUPABASE_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4'
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print('🔍 INVESTIGATING ETL DUPLICATE RECORD GENERATION')
print('=' * 60)

print('\n💡 ROOT CAUSE ANALYSIS:')
print('   Looking at the ETL code, I can see the issue:')
print('')
print('   ❌ ETL processes EVERY market date individually')  
print('   ❌ For each market date, it finds the "latest financial data before this date"')
print('   ❌ This creates the SAME analytics record for multiple market dates')
print('   ❌ No deduplication before database insert')
print('')
print('   EXAMPLE PROBLEM:')
print('   - Market dates: 2024-01-01, 2024-01-02, 2024-01-03...')
print('   - All use same Q4 2023 financial data')
print('   - Creates duplicate (AAPL, same-financial-period) records')
print('   - Only the DATE differs, but database constraint is (ticker, date)')

print('\n🔧 THE CORE ISSUE IN CODE:')
print('   Lines 128-174 in complete_analytics_etl.py:')
print('   ```')
print('   # For each market date, calculate point-in-time metrics')
print('   for _, market_row in ticker_market.iterrows():')
print('       market_date = market_row["date"]')
print('       ...')
print('       analytics_record = {')
print('           "ticker": ticker,')
print('           "date": str(market_date.date()),  # <-- DIFFERENT DATE')
print('           "financial_data_as_of_date": str(latest_fin["period_end"].date())  # <-- SAME FINANCIAL DATA')
print('       }')
print('       analytics_records.append(analytics_record)  # <-- CREATES DUPLICATES')
print('   ```')

print('\n📊 CHECKING CURRENT ANALYTICS FOR EVIDENCE:')

# Check current analytics for duplicate patterns
analytics_sample = supabase.table('company_financials_analytics_daily').select('ticker, date, financial_data_as_of_date').limit(50).execute()

print(f'Sample of current analytics data:')
for record in analytics_sample.data[:10]:
    print(f"  {record['ticker']}: {record['date']} (fins from {record.get('financial_data_as_of_date', 'N/A')})")

# Group by financial_data_as_of_date to see the pattern
financial_date_groups = defaultdict(list)
for record in analytics_sample.data:
    fin_date = record.get('financial_data_as_of_date')
    financial_date_groups[fin_date].append(record['date'])

print(f'\nFinancial date groupings (showing same financial data used for multiple dates):')
for fin_date, market_dates in list(financial_date_groups.items())[:5]:
    if len(market_dates) > 1:
        print(f'  Financial data {fin_date} used for {len(market_dates)} market dates: {market_dates[:3]}...')

print('\n🔧 REQUIRED FIXES:')
print('   1. ✅ IMMEDIATE: Add deduplication BEFORE database insert')
print('   2. ✅ GROUP BY: Group by (ticker, date) and keep most recent financial data')
print('   3. ✅ VALIDATION: Check for duplicates in each batch before upsert')
print('   4. ✅ ARCHITECTURE: Consider if we want daily records or financial-period records')

print('\n📈 SOLUTION APPROACH:')
print('   Option A: Deduplicate after generation (quick fix)')
print('   Option B: Change logic to only create one record per financial period (better)')
print('   Option C: Hybrid - daily records but with proper deduplication')
print('')
print('   RECOMMENDED: Option A for immediate fix, then Option B for long-term')