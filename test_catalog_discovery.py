#!/usr/bin/env python3
"""Test catalog-based data discovery"""

from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print('🎯 DATA DISCOVERY DEMO - Finding AAPL Segment Revenue')
print('='*60)

# 1. Use catalog to find where segment data lives
print('Step 1: Check catalog for segment data location')
segment_info = supabase.table('data_catalog').select('*').eq('data_type', 'segment').execute()

if segment_info.data:
    table_name = segment_info.data[0]['table_name']
    print(f'✅ Found segment data in: {table_name}')
    print(f'   Description: {segment_info.data[0]["description"]}')
    print(f'   Records: {segment_info.data[0]["record_count"]}')
    
    # 2. Now we know to use segment_data table
    print('\nStep 2: Get AAPL company_id from companies table')
    aapl = supabase.table('companies').select('id, ticker').eq('ticker', 'AAPL').execute()
    if aapl.data:
        company_id = aapl.data[0]['id']
        print(f'✅ AAPL company_id: {company_id}')
        
        # 3. Query segment data using discovered information
        print('\nStep 3: Query segment revenue using discovered info')
        segments = supabase.table(table_name).select('segment_name, revenue, percentage_of_total').eq('company_id', company_id).eq('segment_type', 'product').execute()
        
        if segments.data:
            print('\n📊 AAPL Product Segments (from catalog-discovered data):')
            for seg in segments.data:
                revenue = seg['revenue'] / 1e9 if seg['revenue'] else 0
                pct = seg['percentage_of_total'] or 0
                print(f'   {seg["segment_name"]}: ${revenue:.1f}B ({pct}%)')
        else:
            print('No segment data found')

print('\n' + '='*60)
print('💡 The catalog told us:')
print('   1. Segment data is in "segment_data" table')
print('   2. It has 2,312 records')
print('   3. We need company_id, not ticker')
print('   4. Table has segment_type and segment_name fields')
print('\n✅ Future sessions can instantly discover this!')