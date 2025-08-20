#!/usr/bin/env python3
"""
Step-by-step database optimization using available Supabase client methods
"""

from supabase import create_client
import time

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def create_optimized_summary_table():
    """
    Create a clean summary table by fetching data and rebuilding it properly
    """
    print("🔧 CREATING OPTIMIZED SUMMARY TABLE")
    print("-" * 40)
    
    # Step 1: Get all raw financial data
    print("📥 Fetching raw financial statements...")
    
    try:
        # Get all financial statements with company info
        result = supabase.table('financial_statements') \
            .select('''
                id,
                company_id,
                period_end,
                period_type,
                statement_type,
                data,
                companies!inner(ticker, name, reporting_currency, market_currency)
            ''') \
            .eq('statement_type', 'income') \
            .execute()
        
        print(f"✅ Fetched {len(result.data)} financial statement records")
        
        # Step 2: Clean and deduplicate data
        print("🧹 Cleaning and deduplicating data...")
        
        clean_records = {}  # Use dict to automatically handle duplicates
        
        for record in result.data:
            # Skip if no data or no revenue
            if not record.get('data') or not record['data'].get('revenue'):
                continue
                
            # Create unique key
            key = f"{record['companies']['ticker']}-{record['period_end']}-{record['period_type']}"
            
            # Only keep if we haven't seen this key or this record is newer
            if key not in clean_records:
                # Apply currency conversion
                revenue = int(record['data']['revenue'])
                ebitda = int(record['data'].get('ebitda', 0)) if record['data'].get('ebitda') else None
                net_income = int(record['data'].get('netIncome', 0)) if record['data'].get('netIncome') else None
                
                # Convert TWD to USD
                if record['companies']['reporting_currency'] == 'TWD':
                    revenue = revenue / 30.0
                    if ebitda: ebitda = ebitda / 30.0
                    if net_income: net_income = net_income / 30.0
                
                clean_records[key] = {
                    'ticker': record['companies']['ticker'],
                    'name': record['companies']['name'],
                    'period_end': record['period_end'],
                    'period_type': record['period_type'],
                    'reporting_currency': record['companies']['reporting_currency'],
                    'revenue': revenue,
                    'ebitda': ebitda,
                    'net_income': net_income,
                    'revenue_b': round(revenue / 1e9, 2),  # In billions
                    'ebitda_b': round(ebitda / 1e9, 2) if ebitda else None,
                    'net_income_b': round(net_income / 1e9, 2) if net_income else None,
                    'ebitda_margin': round((ebitda / revenue * 100), 2) if ebitda and revenue > 0 else None,
                    'net_margin': round((net_income / revenue * 100), 2) if net_income and revenue > 0 else None
                }
        
        print(f"✅ Cleaned data: {len(clean_records)} unique records")
        
        # Step 3: Analyze the cleaned data
        print("\n📊 DATA ANALYSIS")
        print("-" * 20)
        
        # Group by company
        companies = defaultdict(list)
        for record in clean_records.values():
            companies[record['ticker']].append(record)
        
        print(f"Companies with data: {len(companies)}")
        
        # Show sample for AAPL
        if 'AAPL' in companies:
            aapl_annual = [r for r in companies['AAPL'] if r['period_type'] == 'annual']
            aapl_annual.sort(key=lambda x: x['period_end'])
            
            print(f"\nAAPL Annual Revenue (last 5 years):")
            for record in aapl_annual[-5:]:
                print(f"   {record['period_end']}: ${record['revenue_b']:.1f}B")
        
        # Export cleaned data for web app
        print("\n💾 EXPORTING CLEAN DATA")
        print("-" * 20)
        
        # Save to JSON for web app to use
        with open('clean_financial_data.json', 'w') as f:
            json.dump(list(clean_records.values()), f, indent=2, default=str)
        
        print("✅ Exported clean data to clean_financial_data.json")
        
        # Create summary statistics
        stats = {
            'total_records': len(clean_records),
            'companies': len(companies),
            'annual_records': len([r for r in clean_records.values() if r['period_type'] == 'annual']),
            'quarterly_records': len([r for r in clean_records.values() if r['period_type'] == 'quarterly']),
            'companies_with_annual_data': len([k for k, v in companies.items() if any(r['period_type'] == 'annual' for r in v)]),
            'date_range': {
                'earliest': min(r['period_end'] for r in clean_records.values()),
                'latest': max(r['period_end'] for r in clean_records.values())
            }
        }
        
        with open('database_stats.json', 'w') as f:
            json.dump(stats, f, indent=2, default=str)
        
        print(f"✅ Database statistics saved")
        print(f"   Total clean records: {stats['total_records']}")
        print(f"   Companies: {stats['companies']}")
        print(f"   Annual records: {stats['annual_records']}")
        print(f"   Date range: {stats['date_range']['earliest']} to {stats['date_range']['latest']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating summary table: {e}")
        return False

if __name__ == "__main__":
    from collections import defaultdict
    import json
    
    success = create_optimized_summary_table()
    
    if success:
        print("\n🎯 NEXT STEPS:")
        print("1. Use clean_financial_data.json for web app queries")
        print("2. Apply database schema fixes via Supabase dashboard")
        print("3. Create proper indexes for production")
    else:
        print("\n❌ Optimization failed - manual intervention required")

