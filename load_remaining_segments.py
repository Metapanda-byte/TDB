#!/usr/bin/env python3
"""
Load Remaining Segment Data for Companies

15 additional companies have segment data available:
PG, KO, JNJ, BA, CAT, CVX, WMT, XOM, PFE, MA, V, HD, CRM, NFLX, TSM
"""

import requests
import time
from supabase import create_client

# Configuration
FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

REMAINING_COMPANIES = ['PG', 'KO', 'JNJ', 'BA', 'CAT', 'CVX', 'WMT', 'XOM', 'PFE', 'MA', 'V', 'HD', 'CRM', 'NFLX', 'TSM']

def get_company_id(ticker):
    """Get company ID from ticker"""
    result = supabase.table('companies').select('id').eq('ticker', ticker).execute()
    return result.data[0]['id'] if result.data else None

def load_segments_for_company(ticker, company_id):
    """Load both product and geographic segments for a company"""
    print(f"📊 Loading segments for {ticker}...")
    
    total_loaded = 0
    
    # Load product segments
    product_url = f"https://financialmodelingprep.com/api/v4/revenue-product-segmentation?symbol={ticker}&period=annual&structure=flat&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(product_url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data:
                print(f"  ✅ Fetched {len(data)} periods of product segments")
                
                for period_data in data:
                    for date_str, segments in period_data.items():
                        if isinstance(segments, dict):
                            # Calculate total for percentages
                            total_revenue = sum(v for v in segments.values() if isinstance(v, (int, float)) and v > 0)
                            
                            for segment_name, revenue in segments.items():
                                if isinstance(revenue, (int, float)) and revenue > 0:
                                    percentage = (revenue / total_revenue * 100) if total_revenue > 0 else None
                                    
                                    try:
                                        result = supabase.table('segment_data').upsert({
                                            'company_id': company_id,
                                            'period_end': date_str,
                                            'period_type': 'annual',
                                            'segment_type': 'product',
                                            'segment_name': segment_name,
                                            'metrics': {
                                                'revenue': revenue,
                                                'percentageOfTotal': percentage,
                                                'currency': 'USD'
                                            }
                                        }, on_conflict='company_id,period_end,segment_type,segment_name').execute()
                                        total_loaded += 1
                                    except Exception as e:
                                        if 'duplicate key' not in str(e):
                                            print(f"    Error: {e}")
                
        time.sleep(0.5)
        
    except Exception as e:
        print(f"  ❌ Product segments error: {e}")
    
    # Load geographic segments
    geo_url = f"https://financialmodelingprep.com/api/v4/revenue-geographic-segmentation?symbol={ticker}&period=annual&structure=flat&apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(geo_url, timeout=30)
        if response.status_code == 200:
            data = response.json()
            if data:
                print(f"  ✅ Fetched {len(data)} periods of geographic segments")
                
                for period_data in data:
                    for date_str, segments in period_data.items():
                        if isinstance(segments, dict):
                            # Calculate total for percentages
                            total_revenue = sum(v for v in segments.values() if isinstance(v, (int, float)) and v > 0)
                            
                            for segment_name, revenue in segments.items():
                                if isinstance(revenue, (int, float)) and revenue > 0:
                                    percentage = (revenue / total_revenue * 100) if total_revenue > 0 else None
                                    
                                    try:
                                        result = supabase.table('segment_data').upsert({
                                            'company_id': company_id,
                                            'period_end': date_str,
                                            'period_type': 'annual',
                                            'segment_type': 'geographic',
                                            'segment_name': segment_name,
                                            'metrics': {
                                                'revenue': revenue,
                                                'percentageOfTotal': percentage,
                                                'currency': 'USD'
                                            }
                                        }, on_conflict='company_id,period_end,segment_type,segment_name').execute()
                                        total_loaded += 1
                                    except Exception as e:
                                        if 'duplicate key' not in str(e):
                                            print(f"    Error: {e}")
        
    except Exception as e:
        print(f"  ❌ Geographic segments error: {e}")
    
    print(f"  ✅ {ticker}: {total_loaded} total segment records loaded")
    return total_loaded

def main():
    """Load segment data for remaining companies"""
    print("🚀 LOADING REMAINING SEGMENT DATA")
    print("=" * 60)
    print(f"TARGET: {len(REMAINING_COMPANIES)} additional companies")
    print("COMPANIES:", ", ".join(REMAINING_COMPANIES))
    print("=" * 60)
    
    total_segments = 0
    successful_companies = 0
    
    for ticker in REMAINING_COMPANIES:
        company_id = get_company_id(ticker)
        if company_id:
            segments_loaded = load_segments_for_company(ticker, company_id)
            total_segments += segments_loaded
            if segments_loaded > 0:
                successful_companies += 1
            time.sleep(1)  # Rate limiting
        else:
            print(f"❌ {ticker}: Company not found")
    
    print(f"\n📈 REMAINING SEGMENT LOADING COMPLETE!")
    print("=" * 60)
    print(f"✅ Total segment records loaded: {total_segments}")
    print(f"✅ Companies with segments: {successful_companies}/{len(REMAINING_COMPANIES)}")
    print("\n🎯 EXPECTED OUTCOME:")
    print("- Near 100% segment data coverage")
    print("- 25+ companies with rich segment breakdowns")
    print("- 5-15 years of historical segment trends")
    print("- Product and geographic revenue analysis capabilities")

if __name__ == "__main__":
    main()
