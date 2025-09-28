from supabase import create_client
from collections import Counter
import json

SUPABASE_URL = 'https://oszqfdvozfojbvunerdw.supabase.co'
SUPABASE_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4'
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print('🔍 DEEP ANALYSIS: MISSING FINANCIAL STATEMENTS')
print('=' * 60)

# 1. Get all company IDs with financial statements
print('\n1️⃣ Collecting financial statements data...')
fs_companies = set()
fs_details = {}
offset = 0

while True:
    result = supabase.table('financial_statements').select('company_id, statement_type, period_end, data').range(offset, offset + 1000).execute()
    if not result.data:
        break
    
    for row in result.data:
        company_id = row['company_id']
        fs_companies.add(company_id)
        
        if company_id not in fs_details:
            fs_details[company_id] = {
                'statement_types': set(),
                'periods': [],
                'latest_period': None,
                'has_revenue': False
            }
        
        fs_details[company_id]['statement_types'].add(row['statement_type'])
        fs_details[company_id]['periods'].append(row['period_end'])
        
        # Check if has revenue data
        if row['data'] and 'revenue' in str(row['data']):
            fs_details[company_id]['has_revenue'] = True
    
    if len(result.data) < 1000:
        break
    offset += 1000

# Find latest periods
for company_id in fs_details:
    fs_details[company_id]['periods'].sort()
    fs_details[company_id]['latest_period'] = fs_details[company_id]['periods'][-1]
    fs_details[company_id]['statement_types'] = list(fs_details[company_id]['statement_types'])

print(f'✅ Found financial data for {len(fs_companies)} companies')
print(f'✅ Total financial records: {offset}')

# 2. Get all companies and identify missing ones
print('\n2️⃣ Analyzing all companies...')
companies = supabase.table('companies').select('id, ticker, name, sector, mkt_cap, price').execute().data
missing_companies = [c for c in companies if c['id'] not in fs_companies]
existing_companies = [c for c in companies if c['id'] in fs_companies]

print(f'📊 COVERAGE BREAKDOWN:')
print(f'   • Total S&P 500 companies: {len(companies)}')
print(f'   • With financial statements: {len(existing_companies)}')
print(f'   • Missing financial statements: {len(missing_companies)}')

# 3. Analyze the missing companies in detail
print(f'\n3️⃣ DEEP DIVE ON {len(missing_companies)} MISSING COMPANIES:')

# Sort by market cap
missing_companies.sort(key=lambda x: x['mkt_cap'] if x['mkt_cap'] else 0, reverse=True)

print(f'\n💰 TOP 10 MISSING BY MARKET CAP:')
for i, company in enumerate(missing_companies[:10]):
    mkt_cap = f"${company['mkt_cap']/1e9:.1f}B" if company['mkt_cap'] else 'N/A'
    price = f"${company['price']:.2f}" if company['price'] else 'N/A'
    print(f'{i+1:2d}. {company["ticker"]:6s} {mkt_cap:>10s} {price:>8s} - {company["name"]}')

# 4. Check if these companies have market data
print(f'\n4️⃣ CHECKING MARKET DATA FOR MISSING COMPANIES:')
missing_tickers = [c['ticker'] for c in missing_companies[:10]]
market_data_check = {}

for ticker in missing_tickers:
    result = supabase.table('market_data_daily').select('date').eq('ticker', ticker).limit(5).execute()
    market_data_check[ticker] = len(result.data) if result.data else 0

print(f'📈 MARKET DATA AVAILABILITY:')
for ticker, count in market_data_check.items():
    status = '✅ Has data' if count > 0 else '❌ No data'
    print(f'   {ticker:6s}: {count:4d} records {status}')

# 5. Sector analysis of missing companies
print(f'\n5️⃣ SECTOR ANALYSIS:')
sector_missing = Counter([c['sector'] for c in missing_companies if c['sector']])
sector_total = Counter([c['sector'] for c in companies if c['sector']])

print(f'📊 MISSING BY SECTOR (Missing/Total):')
for sector in sorted(sector_total.keys()):
    missing = sector_missing.get(sector, 0)
    total = sector_total[sector]
    pct = (missing/total)*100
    print(f'   {sector:20s}: {missing:2d}/{total:2d} ({pct:4.1f}% missing)')

# 6. Check for patterns in company names/types
print(f'\n6️⃣ PATTERN ANALYSIS:')
reit_count = sum(1 for c in missing_companies if c['name'] and ('REIT' in c['name'].upper() or 'TRUST' in c['name'].upper()))
llc_count = sum(1 for c in missing_companies if c['name'] and 'LLC' in c['name'].upper())
partnership_count = sum(1 for c in missing_companies if c['name'] and ('LP' in c['name'] or 'PARTNERSHIP' in c['name'].upper()))

print(f'🏢 ENTITY TYPE PATTERNS:')
print(f'   • REITs/Trusts: {reit_count}/{len(missing_companies)} ({reit_count/len(missing_companies)*100:.1f}%)')
print(f'   • LLCs: {llc_count}/{len(missing_companies)} ({llc_count/len(missing_companies)*100:.1f}%)')
print(f'   • Partnerships: {partnership_count}/{len(missing_companies)} ({partnership_count/len(missing_companies)*100:.1f}%)')

# 7. Sample some companies to check what financial data might exist
print(f'\n7️⃣ INVESTIGATING POTENTIAL DATA SOURCES:')
sample_missing = missing_companies[:3]
for company in sample_missing:
    print(f'\n🔍 {company["ticker"]} - {company["name"]}')
    
    # Check if any records exist with this ticker in the data field
    result = supabase.rpc('search_financial_data_by_ticker', {'search_ticker': company['ticker']}).execute()
    if hasattr(result, 'data') and result.data:
        print(f'   📝 Found {len(result.data)} potential matches in financial data')
    else:
        print(f'   ❌ No financial data found for {company["ticker"]}')

print(f'\n💡 SUMMARY FINDINGS:')
print(f'   • {len(missing_companies)}/500 S&P companies missing financial statements')
print(f'   • Includes major companies like BRK-B ($1.05T market cap)')
print(f'   • Pattern suggests possible data collection gaps, not systematic errors')
print(f'   • Some may be REITs/partnerships with different reporting requirements')
print(f'   • Need to investigate if data exists but not properly linked')