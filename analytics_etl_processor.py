#!/usr/bin/env python3
"""
Analytics ETL Processor - Process companies into analytics tables
Runs point-in-time analytics ETL for all companies with complete prerequisite data
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime
import time
import subprocess

class AnalyticsETLProcessor:
    def __init__(self):
        self.supabase = get_supabase()
        print("📊 ANALYTICS ETL PROCESSOR - FINAL PIPELINE STAGE")
        print("=" * 80)
        print(f"🕐 Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
    def get_companies_ready_for_analytics(self):
        """Find companies ready for analytics processing"""
        print("\n🔍 IDENTIFYING COMPANIES READY FOR ANALYTICS ETL")
        print("-" * 60)
        
        # Get all companies
        all_companies = self.supabase.table('companies').select('id, ticker, name').execute()
        ticker_to_info = {c['ticker']: {'id': c['id'], 'name': c['name']} for c in all_companies.data}
        
        # Get companies with financial data
        companies_with_financials = set()
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        companies_with_financials = set([r['company_id'] for r in fin_data.data])
        
        # Get companies with daily market data
        companies_with_daily_market = set()
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        companies_with_daily_market = set([r['ticker'] for r in daily_data.data])
        
        # Get companies already in analytics
        companies_with_analytics = set()
        analytics_data = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        companies_with_analytics = set([r['ticker'] for r in analytics_data.data])
        
        # Find companies ready for analytics
        companies_ready = []
        for ticker in companies_with_daily_market:
            company_info = ticker_to_info.get(ticker)
            if (company_info and 
                company_info['id'] in companies_with_financials and 
                ticker not in companies_with_analytics):
                companies_ready.append((ticker, company_info['id'], company_info['name']))
        
        print(f"📊 Companies with financial data: {len(companies_with_financials)}")
        print(f"📊 Companies with daily market data: {len(companies_with_daily_market)}")
        print(f"📊 Companies with existing analytics: {len(companies_with_analytics)}")
        print(f"⏳ Companies ready for analytics: {len(companies_ready)}")
        
        if companies_ready:
            print(f"📋 Sample companies ready:")
            for ticker, _, name in companies_ready[:10]:
                short_name = name[:35] + ".." if len(name) > 37 else name
                print(f"   • {ticker:<6} {short_name}")
            if len(companies_ready) > 10:
                print(f"   ... and {len(companies_ready) - 10} more")
        
        return companies_ready
    
    def run_full_analytics_etl(self):
        """Run the complete analytics ETL pipeline"""
        print(f"\n🚀 RUNNING COMPLETE ANALYTICS ETL PIPELINE")
        print("=" * 80)
        print(f"🎯 Goal: Process all companies with complete data into analytics")
        print(f"📊 Using existing ETL: 03_etl_data_transformation_point_in_time.py")
        
        try:
            # Run the existing ETL pipeline
            start_time = time.time()
            
            print(f"\n⚡ EXECUTING POINT-IN-TIME ETL...")
            print(f"   Command: python3 03_etl_data_transformation_point_in_time.py")
            sys.stdout.flush()
            
            # Run the ETL with real-time output
            process = subprocess.Popen(
                ['python3', '03_etl_data_transformation_point_in_time.py'],
                cwd='/Users/gabrielblehaut/Desktop/TDB',
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1
            )
            
            # Stream output in real-time
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    print(output.strip())
                    sys.stdout.flush()
            
            return_code = process.poll()
            elapsed_time = time.time() - start_time
            
            if return_code == 0:
                print(f"\n✅ ETL PIPELINE COMPLETED SUCCESSFULLY!")
                print(f"⏱️ Total time: {elapsed_time/60:.1f} minutes")
                return {'success': True, 'time': elapsed_time}
            else:
                print(f"\n❌ ETL PIPELINE FAILED with return code: {return_code}")
                return {'success': False, 'error': f'Return code: {return_code}'}
                
        except Exception as e:
            print(f"\n❌ ETL EXECUTION ERROR: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def verify_analytics_completion(self):
        """Verify the analytics processing results"""
        print(f"\n🔍 VERIFYING ANALYTICS PROCESSING RESULTS")
        print("-" * 60)
        
        # Get analytics counts
        analytics_count = self.supabase.table('company_financials_analytics_daily').select('*', count='exact').execute()
        
        # Get unique companies in analytics
        analytics_tickers = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        unique_analytics_companies = len(set([r['ticker'] for r in analytics_tickers.data]))
        
        # Get total companies
        total_companies = self.supabase.table('companies').select('*', count='exact').execute()
        
        print(f"📊 Analytics records generated: {analytics_count.count:,}")
        print(f"📊 Companies with analytics: {unique_analytics_companies}")
        print(f"📊 Total companies: {total_companies.count}")
        print(f"📈 Analytics coverage: {(unique_analytics_companies/total_companies.count)*100:.1f}%")
        
        return {
            'analytics_records': analytics_count.count,
            'companies_with_analytics': unique_analytics_companies,
            'total_companies': total_companies.count,
            'coverage_percent': (unique_analytics_companies/total_companies.count)*100
        }
    
    def run_analytics_processing(self):
        """Complete analytics processing workflow"""
        
        # Check what companies are ready
        companies_ready = self.get_companies_ready_for_analytics()
        
        if not companies_ready:
            print(f"\n🎉 ALL COMPANIES WITH PREREQUISITE DATA ALREADY HAVE ANALYTICS!")
            
        # Run the full ETL regardless to ensure everything is current
        print(f"\n🔄 RUNNING FULL ETL TO ENSURE ALL DATA IS CURRENT...")
        etl_result = self.run_full_analytics_etl()
        
        if etl_result.get('success'):
            print(f"\n✅ ANALYTICS ETL COMPLETED SUCCESSFULLY")
            
            # Verify results
            verification = self.verify_analytics_completion()
            
            print(f"\n🎯 FINAL ANALYTICS RESULTS:")
            print(f"   📊 Analytics records: {verification['analytics_records']:,}")
            print(f"   🏢 Companies covered: {verification['companies_with_analytics']}")
            print(f"   📈 Coverage: {verification['coverage_percent']:.1f}%")
            
            return {
                'success': True,
                'etl_time': etl_result.get('time', 0),
                'verification': verification
            }
        else:
            print(f"\n❌ ANALYTICS ETL FAILED")
            return {
                'success': False,
                'error': etl_result.get('error', 'Unknown error')
            }

def main():
    """Main execution for analytics ETL processing"""
    processor = AnalyticsETLProcessor()
    return processor.run_analytics_processing()

if __name__ == "__main__":
    results = main()