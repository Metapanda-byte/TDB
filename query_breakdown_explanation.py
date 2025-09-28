#!/usr/bin/env python3
"""
DETAILED BREAKDOWN: How META EV/EBITDA Query Works
This script shows each step of the data retrieval process with explanations
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime, timedelta

print("="*80)
print("QUERY BREAKDOWN: How I Retrieved META's Rolling EV/EBITDA")
print("="*80)

# STEP 1: Initialize Supabase Connection
print("\n📌 STEP 1: ESTABLISH DATABASE CONNECTION")
print("-" * 40)
supabase = get_supabase()
print("✅ Connected to Supabase using credentials from tdb_context.py")
print("   URL: https://oszqfdvozfojbvunerdw.supabase.co")
print("   Using service role key for authentication")

# STEP 2: Define Time Range
print("\n📌 STEP 2: DEFINE TIME RANGE")
print("-" * 40)
five_years_ago = (datetime.now() - timedelta(days=5*365)).strftime('%Y-%m-%d')
today = datetime.now().strftime('%Y-%m-%d')
print(f"   Start Date: {five_years_ago}")
print(f"   End Date:   {today}")
print(f"   Total Days: ~1,825 days (5 years * 365)")

# STEP 3: Construct and Execute Query
print("\n📌 STEP 3: CONSTRUCT SUPABASE QUERY")
print("-" * 40)
print("Query Structure:")
print("""
supabase.table('company_financials_analytics_daily')
    .select('date, ev_ebitda, price_usd, market_cap_usd, 
             enterprise_value, ltm_ebitda_pit')
    .eq('ticker', 'META')           # Filter for META only
    .gte('date', five_years_ago)    # Greater than or equal to 5 years ago
    .range(offset, offset + 999)    # Paginate (Supabase limit: 1000 rows)
    .order('date')                   # Sort by date ascending
    .execute()
""")

# STEP 4: Handle Pagination
print("\n📌 STEP 4: HANDLE PAGINATION")
print("-" * 40)
print("Supabase returns max 1000 rows per query, so we paginate:")

offset = 0
all_data = []
batch_count = 0

while True:
    batch_count += 1
    print(f"\nBatch {batch_count}:")
    print(f"  Requesting rows {offset} to {offset + 999}")
    
    batch = supabase.table('company_financials_analytics_daily').select(
        'date, ev_ebitda, price_usd, market_cap_usd, enterprise_value, ltm_ebitda_pit'
    ).eq('ticker', 'META').gte('date', five_years_ago).range(offset, offset + 999).order('date').execute()
    
    if not batch.data:
        print(f"  No more data - stopping pagination")
        break
    
    print(f"  Retrieved {len(batch.data)} rows")
    all_data.extend(batch.data)
    
    if len(batch.data) < 1000:
        print(f"  Less than 1000 rows - this is the last batch")
        break
    
    offset += 1000

print(f"\n✅ Total rows retrieved: {len(all_data)}")

# STEP 5: Transform to DataFrame
print("\n📌 STEP 5: TRANSFORM TO PANDAS DATAFRAME")
print("-" * 40)
df = pd.DataFrame(all_data)
print(f"DataFrame shape: {df.shape}")
print(f"Columns: {list(df.columns)}")

# Show sample of raw data
print("\nSample of raw data (first 3 rows):")
for i, row in enumerate(df.head(3).to_dict('records')):
    print(f"  Row {i+1}: Date={row['date']}, EV/EBITDA={row['ev_ebitda']}")

# STEP 6: Data Cleaning
print("\n📌 STEP 6: DATA CLEANING")
print("-" * 40)
df['date'] = pd.to_datetime(df['date'])
print(f"✅ Converted 'date' column to datetime type")

initial_count = len(df)
ev_ebitda_data = df.dropna(subset=['ev_ebitda'])
removed_count = initial_count - len(ev_ebitda_data)
print(f"✅ Removed {removed_count} rows with null EV/EBITDA values")
print(f"   Rows with valid EV/EBITDA: {len(ev_ebitda_data)}")

# STEP 7: Calculate Statistics
print("\n📌 STEP 7: CALCULATE STATISTICS")
print("-" * 40)
if len(ev_ebitda_data) > 0:
    stats = {
        'current': ev_ebitda_data.iloc[-1]['ev_ebitda'],  # Last row
        'average': ev_ebitda_data['ev_ebitda'].mean(),    # Mean of all values
        'high': ev_ebitda_data['ev_ebitda'].max(),        # Maximum value
        'low': ev_ebitda_data['ev_ebitda'].min(),         # Minimum value
        'std_dev': ev_ebitda_data['ev_ebitda'].std(),     # Standard deviation
    }
    
    print("Calculation methods:")
    print(f"  Current:  df.iloc[-1]['ev_ebitda'] = {stats['current']:.1f}x")
    print(f"  Average:  df['ev_ebitda'].mean() = {stats['average']:.1f}x")
    print(f"  High:     df['ev_ebitda'].max() = {stats['high']:.1f}x")
    print(f"  Low:      df['ev_ebitda'].min() = {stats['low']:.1f}x")
    print(f"  Std Dev:  df['ev_ebitda'].std() = {stats['std_dev']:.1f}x")

# STEP 8: Time-Based Aggregations
print("\n📌 STEP 8: TIME-BASED AGGREGATIONS")
print("-" * 40)
df['year'] = df['date'].dt.year
annual_avg = df.groupby('year')['ev_ebitda'].mean().dropna()

print("Annual averages calculation:")
print("  df['year'] = df['date'].dt.year")
print("  df.groupby('year')['ev_ebitda'].mean()")
print("\nResults:")
for year, avg in annual_avg.items():
    if year >= 2020:
        print(f"  {year}: {avg:.1f}x")

# STEP 9: SQL Behind the Scenes
print("\n📌 STEP 9: ACTUAL SQL BEING EXECUTED")
print("-" * 40)
print("""
Behind the scenes, Supabase translates our Python query to SQL:

SELECT 
    date, 
    ev_ebitda, 
    price_usd, 
    market_cap_usd, 
    enterprise_value, 
    ltm_ebitda_pit
FROM 
    company_financials_analytics_daily
WHERE 
    ticker = 'META' 
    AND date >= '2020-08-25'
ORDER BY 
    date ASC
LIMIT 1000 
OFFSET 0;  -- Increments by 1000 for each batch
""")

# STEP 10: Data Flow Summary
print("\n📌 STEP 10: COMPLETE DATA FLOW")
print("-" * 40)
print("""
1. SUPABASE DATABASE (PostgreSQL)
   ↓
2. REST API QUERY (via supabase-py client)
   ↓
3. JSON RESPONSE (batched, 1000 rows max)
   ↓
4. PYTHON LIST OF DICTS (accumulated from all batches)
   ↓
5. PANDAS DATAFRAME (for easy manipulation)
   ↓
6. STATISTICAL ANALYSIS (mean, max, min, groupby)
   ↓
7. FORMATTED OUTPUT (with charts, percentiles, trends)
""")

print("\n" + "="*80)
print("END OF QUERY BREAKDOWN")
print("="*80)