#!/usr/bin/env python3
"""
COMPREHENSIVE DATA AVAILABILITY AUDIT
Complete status report for all 500 S&P companies across all data layers
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime, timedelta
from collections import defaultdict, Counter
import json

class ComprehensiveDataAudit:
    def __init__(self):
        self.supabase = get_supabase()
        self.audit_results = {
            'companies': {},
            'summary': {},
            'data_gaps': {},
            'recommendations': []
        }
    
    def run_complete_audit(self):
        """Execute comprehensive data availability audit"""
        print("🔍 COMPREHENSIVE DATA AVAILABILITY AUDIT")
        print("S&P 500 Companies - All Data Layers")
        print("="*80)
        
        # Step 1: Load all companies
        companies = self.get_all_companies()
        print(f"📊 Total Companies in Database: {len(companies)}")
        
        # Step 2: Audit raw data layers
        print("\n📈 AUDITING RAW DATA LAYERS...")
        market_data_status = self.audit_market_data(companies)
        financial_data_status = self.audit_financial_data(companies)
        
        # Step 3: Audit analytics layers
        print("\n🧮 AUDITING ANALYTICS LAYERS...")
        daily_analytics_status = self.audit_daily_analytics(companies)
        weekly_analytics_status = self.audit_weekly_analytics(companies)
        monthly_analytics_status = self.audit_monthly_analytics(companies)
        
        # Step 4: Cross-reference and analyze gaps
        print("\n🔍 ANALYZING DATA GAPS...")
        self.analyze_data_completeness(companies, {
            'market': market_data_status,
            'financial': financial_data_status,
            'daily_analytics': daily_analytics_status,
            'weekly_analytics': weekly_analytics_status,
            'monthly_analytics': monthly_analytics_status
        })
        
        # Step 5: Generate comprehensive report
        self.generate_final_report()
        
        return self.audit_results
    
    def get_all_companies(self):
        """Get all companies with metadata"""
        print("Loading companies...")
        result = self.supabase.table('companies').select('*').execute()
        
        companies = {}
        for company in result.data:
            companies[company['ticker']] = {
                'id': company['id'],
                'name': company['name'],
                'sector': company.get('sector'),
                'market_cap': company.get('market_cap'),
                'description': company.get('short_description', '').strip()
            }
        
        return companies
    
    def audit_market_data(self, companies):
        """Audit market_data_daily for all companies"""
        print("  Checking market_data_daily...")
        
        # Get unique tickers from market data
        result = self.supabase.table('market_data_daily').select('ticker').execute()
        market_tickers = set(record['ticker'] for record in result.data)
        
        # Get date range for market data
        date_result = self.supabase.table('market_data_daily').select('date').order('date').limit(1).execute()
        earliest_date = date_result.data[0]['date'] if date_result.data else None
        
        date_result = self.supabase.table('market_data_daily').select('date').order('date', desc=True).limit(1).execute()
        latest_date = date_result.data[0]['date'] if date_result.data else None
        
        # Count records per ticker (sample)
        ticker_counts = {}
        for ticker in list(companies.keys())[:50]:  # Sample first 50
            count_result = self.supabase.table('market_data_daily').select('ticker', count='exact').eq('ticker', ticker).execute()
            ticker_counts[ticker] = count_result.count if count_result.count else 0
        
        status = {
            'total_tickers_with_data': len(market_tickers),
            'companies_with_market_data': len([t for t in companies.keys() if t in market_tickers]),
            'companies_missing_market_data': len([t for t in companies.keys() if t not in market_tickers]),
            'missing_tickers': [t for t in companies.keys() if t not in market_tickers][:20],  # First 20
            'date_range': {
                'earliest': earliest_date,
                'latest': latest_date
            },
            'sample_record_counts': ticker_counts
        }
        
        print(f"    ✅ Market data: {status['companies_with_market_data']}/{len(companies)} companies")
        print(f"    📅 Date range: {earliest_date} to {latest_date}")
        
        return status
    
    def audit_financial_data(self, companies):
        """Audit financial_statements for all companies"""
        print("  Checking financial_statements...")
        
        # Get companies with financial data
        result = self.supabase.table('financial_statements').select('company_id').eq('statement_type', 'income').execute()
        financial_company_ids = set(record['company_id'] for record in result.data)
        
        # Map to tickers
        companies_with_financials = set()
        company_id_to_ticker = {v['id']: k for k, v in companies.items()}
        
        for company_id in financial_company_ids:
            if company_id in company_id_to_ticker:
                companies_with_financials.add(company_id_to_ticker[company_id])
        
        # Get date range
        date_result = self.supabase.table('financial_statements').select('period_end').order('period_end').limit(1).execute()
        earliest_date = date_result.data[0]['period_end'] if date_result.data else None
        
        date_result = self.supabase.table('financial_statements').select('period_end').order('period_end', desc=True).limit(1).execute()
        latest_date = date_result.data[0]['period_end'] if date_result.data else None
        
        status = {
            'companies_with_financial_data': len(companies_with_financials),
            'companies_missing_financial_data': len(companies) - len(companies_with_financials),
            'missing_tickers': [t for t in companies.keys() if t not in companies_with_financials][:20],
            'date_range': {
                'earliest': earliest_date,
                'latest': latest_date
            },
            'tickers_with_data': list(companies_with_financials)[:20]  # Sample
        }
        
        print(f"    ✅ Financial data: {status['companies_with_financial_data']}/{len(companies)} companies")
        print(f"    📅 Period range: {earliest_date} to {latest_date}")
        
        return status
    
    def audit_daily_analytics(self, companies):
        """Audit company_financials_analytics_daily"""
        print("  Checking company_financials_analytics_daily...")
        
        # Get unique tickers
        result = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        analytics_tickers = set(record['ticker'] for record in result.data)
        
        # Get total record count
        total_result = self.supabase.table('company_financials_analytics_daily').select('*', count='exact').execute()
        total_records = total_result.count if total_result.count else 0
        
        # Get date range
        date_result = self.supabase.table('company_financials_analytics_daily').select('date').order('date').limit(1).execute()
        earliest_date = date_result.data[0]['date'] if date_result.data else None
        
        date_result = self.supabase.table('company_financials_analytics_daily').select('date').order('date', desc=True).limit(1).execute()
        latest_date = date_result.data[0]['date'] if date_result.data else None
        
        # Sample record counts per ticker
        sample_counts = {}
        for ticker in list(analytics_tickers)[:10]:
            count_result = self.supabase.table('company_financials_analytics_daily').select('ticker', count='exact').eq('ticker', ticker).execute()
            sample_counts[ticker] = count_result.count if count_result.count else 0
        
        status = {
            'companies_with_analytics': len(analytics_tickers),
            'total_analytics_records': total_records,
            'companies_missing_analytics': len(companies) - len(analytics_tickers),
            'missing_tickers': [t for t in companies.keys() if t not in analytics_tickers][:20],
            'coverage_percentage': (len(analytics_tickers) / len(companies)) * 100,
            'date_range': {
                'earliest': earliest_date,
                'latest': latest_date
            },
            'sample_record_counts': sample_counts,
            'avg_records_per_company': total_records / len(analytics_tickers) if analytics_tickers else 0
        }
        
        print(f"    ✅ Daily analytics: {status['companies_with_analytics']}/{len(companies)} companies ({status['coverage_percentage']:.1f}%)")
        print(f"    📊 Total records: {total_records:,}")
        print(f"    📅 Date range: {earliest_date} to {latest_date}")
        
        return status
    
    def audit_weekly_analytics(self, companies):
        """Audit company_financials_analytics_weekly"""
        print("  Checking company_financials_analytics_weekly...")
        
        try:
            # Get unique tickers
            result = self.supabase.table('company_financials_analytics_weekly').select('ticker').execute()
            weekly_tickers = set(record['ticker'] for record in result.data) if result.data else set()
            
            # Get total count
            total_result = self.supabase.table('company_financials_analytics_weekly').select('*', count='exact').execute()
            total_records = total_result.count if total_result.count else 0
            
            status = {
                'companies_with_weekly_analytics': len(weekly_tickers),
                'total_weekly_records': total_records,
                'coverage_percentage': (len(weekly_tickers) / len(companies)) * 100 if companies else 0
            }
            
            print(f"    ✅ Weekly analytics: {status['companies_with_weekly_analytics']}/{len(companies)} companies ({status['coverage_percentage']:.1f}%)")
            
        except Exception as e:
            print(f"    ❌ Weekly analytics table not accessible: {e}")
            status = {
                'companies_with_weekly_analytics': 0,
                'total_weekly_records': 0,
                'coverage_percentage': 0,
                'error': str(e)
            }
        
        return status
    
    def audit_monthly_analytics(self, companies):
        """Audit company_financials_analytics_monthly"""
        print("  Checking company_financials_analytics_monthly...")
        
        try:
            result = self.supabase.table('company_financials_analytics_monthly').select('ticker').execute()
            monthly_tickers = set(record['ticker'] for record in result.data) if result.data else set()
            
            total_result = self.supabase.table('company_financials_analytics_monthly').select('*', count='exact').execute()
            total_records = total_result.count if total_result.count else 0
            
            status = {
                'companies_with_monthly_analytics': len(monthly_tickers),
                'total_monthly_records': total_records,
                'coverage_percentage': (len(monthly_tickers) / len(companies)) * 100 if companies else 0
            }
            
            print(f"    ✅ Monthly analytics: {status['companies_with_monthly_analytics']}/{len(companies)} companies ({status['coverage_percentage']:.1f}%)")
            
        except Exception as e:
            print(f"    ❌ Monthly analytics table not accessible: {e}")
            status = {
                'companies_with_monthly_analytics': 0,
                'total_monthly_records': 0,
                'coverage_percentage': 0,
                'error': str(e)
            }
        
        return status
    
    def analyze_data_completeness(self, companies, data_status):
        """Analyze data completeness and identify patterns"""
        
        # Create completeness matrix
        completeness_matrix = {}
        
        for ticker in companies.keys():
            completeness_matrix[ticker] = {
                'market_data': ticker in set([t for t in companies.keys() if t not in data_status['market']['missing_tickers']]),
                'financial_data': ticker not in data_status['financial']['missing_tickers'],
                'daily_analytics': ticker not in data_status['daily_analytics']['missing_tickers'],
                'has_description': bool(companies[ticker]['description']),
                'sector': companies[ticker]['sector'],
                'company_name': companies[ticker]['name']
            }
        
        # Analyze patterns
        patterns = {
            'fully_complete': 0,  # All data available
            'analytics_ready': 0,  # Market + Financial + Daily Analytics
            'raw_data_only': 0,    # Market + Financial, no analytics
            'market_only': 0,      # Market data only
            'no_data': 0,          # No data at all
            'missing_financial': 0 # Market but no financial
        }
        
        sector_analysis = defaultdict(lambda: {'total': 0, 'complete': 0, 'analytics_ready': 0})
        
        for ticker, status in completeness_matrix.items():
            sector = status['sector'] or 'Unknown'
            sector_analysis[sector]['total'] += 1
            
            # Categorize completeness
            if status['market_data'] and status['financial_data'] and status['daily_analytics']:
                patterns['fully_complete'] += 1
                patterns['analytics_ready'] += 1
                sector_analysis[sector]['complete'] += 1
                sector_analysis[sector]['analytics_ready'] += 1
            elif status['market_data'] and status['financial_data']:
                patterns['raw_data_only'] += 1
            elif status['market_data']:
                if status['financial_data']:
                    patterns['raw_data_only'] += 1
                else:
                    patterns['market_only'] += 1
                    patterns['missing_financial'] += 1
            else:
                patterns['no_data'] += 1
        
        self.audit_results['completeness_matrix'] = completeness_matrix
        self.audit_results['patterns'] = patterns
        self.audit_results['sector_analysis'] = dict(sector_analysis)
        self.audit_results['data_status'] = data_status
        
    def generate_final_report(self):
        """Generate comprehensive final report"""
        
        print("\n" + "="*80)
        print("📊 COMPREHENSIVE DATA AVAILABILITY REPORT")
        print("="*80)
        
        patterns = self.audit_results['patterns']
        sector_analysis = self.audit_results['sector_analysis']
        data_status = self.audit_results['data_status']
        
        # Overall Summary
        print("\n🎯 OVERALL DATA COMPLETENESS:")
        print(f"  📈 Fully Complete (All Data): {patterns['fully_complete']}/500 companies ({patterns['fully_complete']/5:.1f}%)")
        print(f"  🧮 Analytics Ready: {patterns['analytics_ready']}/500 companies ({patterns['analytics_ready']/5:.1f}%)")
        print(f"  📊 Raw Data Only: {patterns['raw_data_only']}/500 companies ({patterns['raw_data_only']/5:.1f}%)")
        print(f"  📉 Market Data Only: {patterns['market_only']}/500 companies ({patterns['market_only']/5:.1f}%)")
        print(f"  ❌ No Data: {patterns['no_data']}/500 companies ({patterns['no_data']/5:.1f}%)")
        
        # Layer-by-Layer Breakdown
        print("\n📋 LAYER-BY-LAYER BREAKDOWN:")
        print(f"  1️⃣ Market Data: {data_status['market']['companies_with_market_data']}/500 ({data_status['market']['companies_with_market_data']/5:.1f}%)")
        print(f"  2️⃣ Financial Data: {data_status['financial']['companies_with_financial_data']}/500 ({data_status['financial']['companies_with_financial_data']/5:.1f}%)")
        print(f"  3️⃣ Daily Analytics: {data_status['daily_analytics']['companies_with_analytics']}/500 ({data_status['daily_analytics']['coverage_percentage']:.1f}%)")
        
        if 'error' not in data_status['weekly_analytics']:
            print(f"  4️⃣ Weekly Analytics: {data_status['weekly_analytics']['companies_with_weekly_analytics']}/500 ({data_status['weekly_analytics']['coverage_percentage']:.1f}%)")
        
        if 'error' not in data_status['monthly_analytics']:
            print(f"  5️⃣ Monthly Analytics: {data_status['monthly_analytics']['companies_with_monthly_analytics']}/500 ({data_status['monthly_analytics']['coverage_percentage']:.1f}%)")
        
        # Sector Analysis
        print("\n🏢 SECTOR-BY-SECTOR ANALYSIS:")
        print("Sector                    | Total | Complete | Analytics Ready | Completion %")
        print("-" * 75)
        
        for sector, stats in sorted(sector_analysis.items()):
            completion_pct = (stats['complete'] / stats['total']) * 100 if stats['total'] > 0 else 0
            analytics_pct = (stats['analytics_ready'] / stats['total']) * 100 if stats['total'] > 0 else 0
            print(f"{sector[:24]:<24} | {stats['total']:5} | {stats['complete']:8} | {stats['analytics_ready']:15} | {completion_pct:10.1f}%")
        
        # Data Quality Metrics
        print("\n📊 DATA QUALITY METRICS:")
        total_analytics_records = data_status['daily_analytics']['total_analytics_records']
        avg_records = data_status['daily_analytics']['avg_records_per_company']
        print(f"  📈 Total Analytics Records: {total_analytics_records:,}")
        print(f"  📊 Average Records per Company: {avg_records:.0f}")
        print(f"  📅 Date Coverage: {data_status['market']['date_range']['earliest']} to {data_status['market']['date_range']['latest']}")
        
        # Critical Gaps
        print("\n⚠️  CRITICAL DATA GAPS:")
        missing_financial = len(data_status['financial']['missing_tickers'])
        missing_analytics = len(data_status['daily_analytics']['missing_tickers'])
        
        print(f"  🔴 {missing_financial} companies missing financial data")
        if missing_financial > 0:
            print(f"      Examples: {', '.join(data_status['financial']['missing_tickers'][:5])}")
        
        print(f"  🔴 {missing_analytics} companies missing daily analytics")
        if missing_analytics > 0:
            print(f"      Examples: {', '.join(data_status['daily_analytics']['missing_tickers'][:5])}")
        
        # Recommendations
        print("\n🎯 STRATEGIC RECOMMENDATIONS:")
        
        if patterns['fully_complete'] < 400:
            print(f"  1️⃣ PRIORITY: Run ETL for remaining {500 - patterns['analytics_ready']} companies")
        
        if missing_financial > 50:
            print(f"  2️⃣ DATA COLLECTION: Source financial data for {missing_financial} companies")
        
        if 'error' in data_status['weekly_analytics']:
            print("  3️⃣ INFRASTRUCTURE: Create weekly/monthly aggregation tables")
        
        if patterns['fully_complete'] >= 400:
            print("  ✅ OPTIMIZATION: Focus on query performance improvements")
        
        # Success Metrics
        print("\n🏆 SUCCESS METRICS:")
        if patterns['analytics_ready'] >= 400:
            print("  ✅ TARGET ACHIEVED: 400+ companies analytics ready")
        else:
            remaining = 400 - patterns['analytics_ready']
            print(f"  📊 PROGRESS: {remaining} companies needed to reach 400 target")
        
        if data_status['daily_analytics']['coverage_percentage'] >= 80:
            print(f"  ✅ EXCELLENT: {data_status['daily_analytics']['coverage_percentage']:.1f}% analytics coverage")
        elif data_status['daily_analytics']['coverage_percentage'] >= 60:
            print(f"  ⚠️  GOOD: {data_status['daily_analytics']['coverage_percentage']:.1f}% analytics coverage")
        else:
            print(f"  🔴 NEEDS WORK: {data_status['daily_analytics']['coverage_percentage']:.1f}% analytics coverage")

if __name__ == "__main__":
    auditor = ComprehensiveDataAudit()
    results = auditor.run_complete_audit()