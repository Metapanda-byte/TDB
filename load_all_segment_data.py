#!/usr/bin/env python3
"""
Load Historical Segment Data for All Companies

Based on FMP API availability check, these companies have segment data:
- AMZN: 14 product periods, 13 geographic periods
- GOOGL: 10 product periods, 10 geographic periods  
- META: 7 product periods, 13 geographic periods
- TSLA: 13 product periods, 13 geographic periods
- MSFT: 16 product periods, 15 geographic periods
- NVDA: 14 product periods, 15 geographic periods
- DIS: 7 product periods, 7 geographic periods
- JPM: 12 product periods, 12 geographic periods
- GS: 13 product periods, 15 geographic periods
- UNH: 13 product periods, 0 geographic periods
"""

import requests
import time
from supabase import create_client
from datetime import datetime

# Configuration
FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# Companies with segment data available
COMPANIES_WITH_SEGMENTS = [
    'AMZN', 'GOOGL', 'META', 'TSLA', 'MSFT', 'NVDA', 'DIS', 'JPM', 'GS', 'UNH'
]

def get_company_id(ticker):
    """Get company ID from ticker"""
    result = supabase.table('companies').select('id').eq('ticker', ticker).execute()
    if result.data:
        return result.data[0]['id']
    return None

def load_product_segments(ticker, company_id):
    """Load product segment data"""
    print(f"  📊 Loading product segments for {ticker}...")
    
    url = f"https://financialmodelingprep.com/api/v4/revenue-product-segmentation?symbol={ticker}&period=annual&structure=flat&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data:
                loaded = 0
                for item in data:
                    date = item.get('date')
                    
                    # Process each segment field
                    for key, value in item.items():
                        if key not in ['date', 'symbol', 'cik', 'period'] and value is not None and isinstance(value, (int, float)) and value > 0:
                            # Clean segment name
                            segment_name = key.replace('Segment', '').replace('Revenue', '').replace('_', ' ').strip()
                            
                            # Skip if segment name is too generic
                            if segment_name.lower() in ['total', 'other', '']:
                                continue
                            
                            # Calculate total revenue for percentage
                            total_revenue = sum(v for k, v in item.items() 
                                              if k not in ['date', 'symbol', 'cik', 'period'] 
                                              and isinstance(v, (int, float)) and v > 0)
                            
                            percentage = (value / total_revenue * 100) if total_revenue > 0 else None
                            
                            try:
                                result = supabase.table('segment_data').upsert({
                                    'company_id': company_id,
                                    'period_end': date,
                                    'period_type': 'annual',
                                    'segment_type': 'product',
                                    'segment_name': segment_name,
                                    'metrics': {
                                        'revenue': value,
                                        'percentageOfTotal': percentage,
                                        'currency': 'USD'
                                    }
                                }, on_conflict='company_id,period_end,segment_type,segment_name').execute()
                                loaded += 1
                            except Exception as e:
                                print(f"    Error inserting {segment_name}: {e}")
                
                print(f"    ✅ Product segments: {loaded} records loaded")
                return loaded
        else:
            print(f"    ❌ Product segments: API error {response.status_code}")
    except Exception as e:
        print(f"    ❌ Product segments: Error - {e}")
    
    return 0

def load_geographic_segments(ticker, company_id):
    """Load geographic segment data"""
    print(f"  🌍 Loading geographic segments for {ticker}...")
    
    url = f"https://financialmodelingprep.com/api/v4/revenue-geographic-segmentation?symbol={ticker}&period=annual&structure=flat&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data:
                loaded = 0
                for item in data:
                    date = item.get('date')
                    
                    # Process each geographic segment
                    for key, value in item.items():
                        if key not in ['date', 'symbol', 'cik', 'period'] and value is not None and isinstance(value, (int, float)) and value > 0:
                            # Clean segment name
                            segment_name = key.replace('Segment', '').replace('Revenue', '').replace('_', ' ').strip()
                            
                            # Skip if segment name is too generic
                            if segment_name.lower() in ['total', 'other', '']:
                                continue
                            
                            # Calculate total revenue for percentage
                            total_revenue = sum(v for k, v in item.items() 
                                              if k not in ['date', 'symbol', 'cik', 'period'] 
                                              and isinstance(v, (int, float)) and v > 0)
                            
                            percentage = (value / total_revenue * 100) if total_revenue > 0 else None
                            
                            try:
                                result = supabase.table('segment_data').upsert({
                                    'company_id': company_id,
                                    'period_end': date,
                                    'period_type': 'annual',
                                    'segment_type': 'geographic',
                                    'segment_name': segment_name,
                                    'metrics': {
                                        'revenue': value,
                                        'percentageOfTotal': percentage,
                                        'currency': 'USD'
                                    }
                                }, on_conflict='company_id,period_end,segment_type,segment_name').execute()
                                loaded += 1
                            except Exception as e:
                                print(f"    Error inserting {segment_name}: {e}")
                
                print(f"    ✅ Geographic segments: {loaded} records loaded")
                return loaded
        else:
            print(f"    ❌ Geographic segments: API error {response.status_code}")
    except Exception as e:
        print(f"    ❌ Geographic segments: Error - {e}")
    
    return 0

def main():
    """Load segment data for all companies"""
    print('🚀 LOADING HISTORICAL SEGMENT DATA')
    print('=' * 60)
    print('TARGET: Load segment data for all companies where available')
    print('SCOPE: Product and geographic segments, annual periods')
    print('=' * 60)
    
    # Get company IDs
    company_ids = {}
    for ticker in COMPANIES_WITH_SEGMENTS:
        company_id = get_company_id(ticker)
        if company_id:
            company_ids[ticker] = company_id
            print(f'✅ {ticker}: Company ID found')
        else:
            print(f'❌ {ticker}: Company not found')
    
    print(f'\\n🔄 Loading segment data for {len(company_ids)} companies...')
    
    total_stats = {
        'product_segments': 0,
        'geographic_segments': 0,
        'companies_processed': 0
    }
    
    for ticker in COMPANIES_WITH_SEGMENTS:
        if ticker not in company_ids:
            continue
        
        company_id = company_ids[ticker]
        print(f'\\n📊 PROCESSING {ticker}')
        print('-' * 40)
        
        # Load product segments
        product_loaded = load_product_segments(ticker, company_id)
        total_stats['product_segments'] += product_loaded
        
        time.sleep(0.5)  # Rate limiting
        
        # Load geographic segments
        geo_loaded = load_geographic_segments(ticker, company_id)
        total_stats['geographic_segments'] += geo_loaded
        
        total_stats['companies_processed'] += 1
        print(f'  ✅ {ticker}: {product_loaded} product + {geo_loaded} geographic segments loaded')
        
        time.sleep(1)  # Rate limiting between companies
    
    # Summary
    print(f'\\n📈 SEGMENT DATA LOADING COMPLETE!')
    print('=' * 60)
    companies_processed = total_stats["companies_processed"]
    product_segments = total_stats["product_segments"]
    geographic_segments = total_stats["geographic_segments"]
    total_segments = product_segments + geographic_segments
    
    print(f'✅ Companies processed: {companies_processed}')
    print(f'✅ Product segments loaded: {product_segments}')
    print(f'✅ Geographic segments loaded: {geographic_segments}')
    print(f'✅ Total segment records: {total_segments}')
    
    print(f'\\n🎯 EXPECTED OUTCOME:')
    print('- Rich segment analysis capabilities')
    print('- Revenue breakdown by product lines')
    print('- Geographic revenue distribution')
    print('- Historical segment performance tracking')

if __name__ == '__main__':
    main()
