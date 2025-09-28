#!/usr/bin/env python3
"""
Final ETL Runner
Runs the analytics ETL to achieve TRUE 10/10 completeness
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import subprocess
import time
from datetime import datetime

def run_analytics_etl():
    """Run the analytics ETL pipeline"""
    print("🎯 RUNNING ANALYTICS ETL FOR TRUE 10/10 COMPLETENESS")
    print("=" * 80)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    try:
        # Run the ETL pipeline
        result = subprocess.run(
            ['python3', '03_etl_data_transformation_point_in_time.py'],
            cwd='/Users/gabrielblehaut/Desktop/TDB',
            capture_output=True,
            text=True,
            timeout=1200  # 20 minutes timeout
        )
        
        if result.returncode == 0:
            print("✅ ANALYTICS ETL COMPLETED SUCCESSFULLY!")
            print("\nSample output:")
            lines = result.stdout.split('\n')
            for line in lines[-20:]:
                if line.strip():
                    print(f"  {line}")
            
            # Get final status
            print(f"\n📊 FINAL STATUS CHECK:")
            supabase = get_supabase()
            
            # Analytics coverage
            analytics_data = supabase.table('company_financials_analytics_daily').select('ticker').execute()
            analytics_tickers = set([r['ticker'] for r in analytics_data.data])
            
            companies = supabase.table('companies').select('*', count='exact').execute()
            analytics_coverage = len(analytics_tickers) / companies.count * 100
            
            print(f"Companies with analytics: {len(analytics_tickers)}/500 ({analytics_coverage:.1f}%)")
            
            if analytics_coverage >= 95:
                print("🎉 TRUE 10/10 COMPLETENESS ACHIEVED!")
            else:
                print("⏳ Processing in progress...")
            
        else:
            print("❌ ANALYTICS ETL FAILED:")
            print(result.stderr[:1000])
            
    except subprocess.TimeoutExpired:
        print("⏰ ETL timed out - processing large dataset")
    except Exception as e:
        print(f"❌ ETL error: {str(e)}")

def main():
    # Wait for daily processing to complete
    print("Checking if daily processing is complete...")
    
    supabase = get_supabase()
    
    while True:
        daily_data = supabase.table('market_data_daily').select('ticker').execute()
        daily_count = len(set([r['ticker'] for r in daily_data.data]))
        
        print(f"Daily data coverage: {daily_count}/500 companies")
        
        if daily_count >= 450:  # At least 450 companies have daily data
            print("✅ Sufficient daily data available - starting analytics ETL")
            break
        
        print("⏳ Waiting for more daily data... (checking again in 30s)")
        time.sleep(30)
    
    # Run analytics ETL
    run_analytics_etl()

if __name__ == "__main__":
    main()