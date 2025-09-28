#!/usr/bin/env python3
import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')
from tdb_context import get_supabase
from datetime import datetime

supabase = get_supabase()

# Quick status check
companies = supabase.table('companies').select('*', count='exact').execute()
market_sample = supabase.table('market_data').select('company_id').limit(1000).execute()
daily_sample = supabase.table('market_data_daily').select('ticker').limit(100).execute()
fin_sample = supabase.table('financial_statements').select('company_id').limit(100).execute()

print(f"\n⏰ {datetime.now().strftime('%H:%M:%S')} UPDATE:")
print(f"Companies: {companies.count}/500 ({companies.count/500*100:.1f}%)")
print(f"Market data samples: {len(market_sample.data)}")
print(f"Daily data samples: {len(daily_sample.data)}")
print(f"Financial samples: {len(fin_sample.data)}")