#!/usr/bin/env python3
"""
TDB Monitoring and Validation System
Prevent analysis errors and ensure accurate system state reporting
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_context, get_supabase
from datetime import datetime, timedelta
import logging
import json
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)
ctx = get_context()

class TDBMonitoringSystem:
    """Comprehensive monitoring and validation system"""
    
    def __init__(self):
        self.supabase = get_supabase()
        
    def create_system_health_check(self) -> Dict:
        """Comprehensive system health check with validation"""
        
        print("🏥 TDB SYSTEM HEALTH CHECK")
        print("="*50)
        
        health_check = {
            'timestamp': datetime.now().isoformat(),
            'tables': {},
            'coverage': {},
            'data_quality': {},
            'performance': {},
            'governance': {},
            'warnings': [],
            'errors': []
        }
        
        # 1. Table Health Check
        tables_to_check = {
            'companies': {'expected_min': 20, 'critical': True},
            'market_data_daily': {'expected_min': 30000, 'critical': True},
            'company_financials_analytics_daily': {'expected_min': 30000, 'critical': True},
            'company_financials_analytics_weekly': {'expected_min': 6000, 'critical': True},
            'company_financials_analytics_monthly': {'expected_min': 1500, 'critical': True},
            'mv_financials_simple': {'expected_min': 2000, 'critical': False},
            'segment_data': {'expected_min': 2000, 'critical': False},
            'data_catalog': {'expected_min': 5, 'critical': False}
        }
        
        for table_name, config in tables_to_check.items():
            try:
                result = self.supabase.table(table_name).select('*', count='exact').execute()
                count = result.count
                
                health_check['tables'][table_name] = {
                    'count': count,
                    'status': 'healthy' if count >= config['expected_min'] else 'warning',
                    'expected_min': config['expected_min'],
                    'critical': config['critical']
                }
                
                if count < config['expected_min']:
                    message = f"{table_name}: {count} records (expected ≥{config['expected_min']})"
                    if config['critical']:
                        health_check['errors'].append(message)
                    else:
                        health_check['warnings'].append(message)
                        
                print(f"✅ {table_name}: {count:,} records")
                
            except Exception as e:
                health_check['tables'][table_name] = {
                    'status': 'error',
                    'error': str(e)
                }
                health_check['errors'].append(f"{table_name}: {str(e)}")
                print(f"❌ {table_name}: ERROR - {e}")
        
        return health_check
    
    def validate_company_coverage(self) -> Dict:
        """Robust company coverage validation with multiple verification methods"""
        
        print(f"\n🏢 COMPANY COVERAGE VALIDATION")
        print("="*40)
        
        coverage = {
            'validation_methods': {},
            'consensus': {},
            'discrepancies': []
        }
        
        # Method 1: Direct count queries
        try:
            companies_count = self.supabase.table('companies').select('*', count='exact').execute().count
            market_daily_count = self.supabase.table('market_data_daily').select('*', count='exact').execute().count
            analytics_count = self.supabase.table('company_financials_analytics_daily').select('*', count='exact').execute().count
            
            coverage['validation_methods']['direct_counts'] = {
                'companies': companies_count,
                'market_data_daily_records': market_daily_count,
                'analytics_records': analytics_count
            }
            
        except Exception as e:
            coverage['validation_methods']['direct_counts'] = {'error': str(e)}
        
        # Method 2: Paginated ticker enumeration (robust method)
        try:
            print("Running robust ticker enumeration...")
            
            # Get all unique tickers from analytics
            analytics_tickers = self._get_all_unique_tickers('company_financials_analytics_daily')
            market_tickers = self._get_all_unique_tickers('market_data_daily')
            
            # Get company list
            companies = self.supabase.table('companies').select('ticker').execute()
            company_tickers = sorted([c['ticker'] for c in companies.data])
            
            coverage['validation_methods']['ticker_enumeration'] = {
                'companies_total': len(company_tickers),
                'companies_list': company_tickers,
                'market_data_companies': len(market_tickers),
                'market_data_list': market_tickers,
                'analytics_companies': len(analytics_tickers),
                'analytics_list': analytics_tickers
            }
            
            print(f"Companies in database: {len(company_tickers)}")
            print(f"Companies with market data: {len(market_tickers)}")
            print(f"Companies with analytics: {len(analytics_tickers)}")
            
        except Exception as e:
            coverage['validation_methods']['ticker_enumeration'] = {'error': str(e)}
        
        # Method 3: Record count by ticker (validation)
        try:
            if 'ticker_enumeration' in coverage['validation_methods']:
                analytics_tickers = coverage['validation_methods']['ticker_enumeration']['analytics_list']
                
                ticker_counts = {}
                for ticker in analytics_tickers[:10]:  # Sample first 10 for performance
                    count = self.supabase.table('company_financials_analytics_daily').select('*', count='exact').eq('ticker', ticker).execute().count
                    ticker_counts[ticker] = count
                
                coverage['validation_methods']['ticker_record_counts'] = ticker_counts
                
        except Exception as e:
            coverage['validation_methods']['ticker_record_counts'] = {'error': str(e)}
        
        # Consensus Analysis
        if 'ticker_enumeration' in coverage['validation_methods']:
            enum_data = coverage['validation_methods']['ticker_enumeration']
            coverage['consensus'] = {
                'total_companies': enum_data.get('companies_total', 0),
                'market_data_coverage': enum_data.get('market_data_companies', 0),
                'analytics_coverage': enum_data.get('analytics_companies', 0),
                'companies_with_analytics': enum_data.get('analytics_list', [])
            }
            
            # Check for discrepancies
            if enum_data.get('companies_total') != enum_data.get('analytics_companies'):
                missing = set(enum_data.get('companies_list', [])) - set(enum_data.get('analytics_list', []))
                if missing:
                    coverage['discrepancies'].append(f"Companies missing analytics: {list(missing)}")
        
        return coverage
    
    def _get_all_unique_tickers(self, table_name: str) -> List[str]:
        """Robust method to get all unique tickers from a table"""
        
        all_tickers = set()
        offset = 0
        batch_size = 1000
        
        while True:
            try:
                batch = self.supabase.table(table_name).select('ticker').range(offset, offset + batch_size - 1).execute()
                
                if not batch.data:
                    break
                
                for record in batch.data:
                    if record.get('ticker'):
                        all_tickers.add(record['ticker'])
                
                if len(batch.data) < batch_size:
                    break
                    
                offset += batch_size
                
            except Exception as e:
                logger.error(f"Error getting tickers from {table_name} at offset {offset}: {e}")
                break
        
        return sorted(list(all_tickers))
    
    def create_data_quality_dashboard(self) -> Dict:
        """Data quality monitoring dashboard"""
        
        print(f"\n📊 DATA QUALITY DASHBOARD")
        print("="*35)
        
        quality = {
            'timestamp': datetime.now().isoformat(),
            'completeness': {},
            'freshness': {},
            'accuracy': {},
            'consistency': {}
        }
        
        # Completeness checks
        try:
            # Check for null values in critical fields
            analytics_sample = self.supabase.table('company_financials_analytics_daily').select(
                'ticker, date, price_usd, ev_ebitda, pe_ratio'
            ).limit(1000).execute()
            
            total_sample = len(analytics_sample.data)
            null_checks = {
                'ticker': sum(1 for r in analytics_sample.data if not r.get('ticker')),
                'price_usd': sum(1 for r in analytics_sample.data if r.get('price_usd') is None),
                'ev_ebitda': sum(1 for r in analytics_sample.data if r.get('ev_ebitda') is None),
                'pe_ratio': sum(1 for r in analytics_sample.data if r.get('pe_ratio') is None)
            }
            
            quality['completeness'] = {
                'sample_size': total_sample,
                'null_rates': {k: round(v/total_sample*100, 1) for k, v in null_checks.items()}
            }
            
            print(f"Completeness check (sample of {total_sample} records):")
            for field, null_rate in quality['completeness']['null_rates'].items():
                print(f"  {field}: {null_rate}% null values")
                
        except Exception as e:
            quality['completeness'] = {'error': str(e)}
        
        # Freshness checks
        try:
            latest_records = {}
            for table in ['market_data_daily', 'company_financials_analytics_daily']:
                latest = self.supabase.table(table).select('date').order('date', desc=True).limit(1).execute()
                if latest.data:
                    latest_date = latest.data[0]['date']
                    days_old = (datetime.now().date() - datetime.fromisoformat(latest_date).date()).days
                    latest_records[table] = {
                        'latest_date': latest_date,
                        'days_old': days_old,
                        'status': 'fresh' if days_old <= 7 else 'stale'
                    }
            
            quality['freshness'] = latest_records
            
            print(f"Freshness check:")
            for table, data in latest_records.items():
                print(f"  {table}: {data['latest_date']} ({data['days_old']} days old)")
                
        except Exception as e:
            quality['freshness'] = {'error': str(e)}
        
        return quality
    
    def create_automated_validation_suite(self) -> Dict:
        """Automated validation suite that runs after ETL operations"""
        
        print(f"\n🔍 AUTOMATED VALIDATION SUITE")
        print("="*40)
        
        validations = {
            'timestamp': datetime.now().isoformat(),
            'tests': {},
            'passed': 0,
            'failed': 0,
            'warnings': 0
        }
        
        # Test 1: Record count consistency
        try:
            daily_count = self.supabase.table('company_financials_analytics_daily').select('*', count='exact').execute().count
            weekly_count = self.supabase.table('company_financials_analytics_weekly').select('*', count='exact').execute().count
            monthly_count = self.supabase.table('company_financials_analytics_monthly').select('*', count='exact').execute().count
            
            # Expected ratios (approximate)
            expected_daily_to_weekly = 4.8  # ~5:1 compression
            expected_daily_to_monthly = 20.6  # ~20:1 compression
            
            actual_d_to_w = daily_count / weekly_count if weekly_count > 0 else 0
            actual_d_to_m = daily_count / monthly_count if monthly_count > 0 else 0
            
            test_result = {
                'daily_count': daily_count,
                'weekly_count': weekly_count,
                'monthly_count': monthly_count,
                'daily_to_weekly_ratio': round(actual_d_to_w, 1),
                'daily_to_monthly_ratio': round(actual_d_to_m, 1),
                'status': 'passed'
            }
            
            # Validate ratios are reasonable
            if not (3 <= actual_d_to_w <= 7):
                test_result['status'] = 'warning'
                test_result['warning'] = f'Daily to weekly ratio {actual_d_to_w} outside expected range'
                validations['warnings'] += 1
            elif not (15 <= actual_d_to_m <= 25):
                test_result['status'] = 'warning'
                test_result['warning'] = f'Daily to monthly ratio {actual_d_to_m} outside expected range'
                validations['warnings'] += 1
            else:
                validations['passed'] += 1
            
            validations['tests']['aggregation_ratios'] = test_result
            
        except Exception as e:
            validations['tests']['aggregation_ratios'] = {'status': 'failed', 'error': str(e)}
            validations['failed'] += 1
        
        # Test 2: Company coverage consistency
        try:
            market_tickers = self._get_all_unique_tickers('market_data_daily')
            analytics_tickers = self._get_all_unique_tickers('company_financials_analytics_daily')
            
            coverage_test = {
                'market_companies': len(market_tickers),
                'analytics_companies': len(analytics_tickers),
                'coverage_match': len(market_tickers) == len(analytics_tickers),
                'status': 'passed' if len(market_tickers) == len(analytics_tickers) else 'warning'
            }
            
            if not coverage_test['coverage_match']:
                missing_analytics = set(market_tickers) - set(analytics_tickers)
                extra_analytics = set(analytics_tickers) - set(market_tickers)
                coverage_test['missing_from_analytics'] = list(missing_analytics)
                coverage_test['extra_in_analytics'] = list(extra_analytics)
                validations['warnings'] += 1
            else:
                validations['passed'] += 1
            
            validations['tests']['coverage_consistency'] = coverage_test
            
        except Exception as e:
            validations['tests']['coverage_consistency'] = {'status': 'failed', 'error': str(e)}
            validations['failed'] += 1
        
        return validations
    
    def save_monitoring_report(self, health_check: Dict, coverage: Dict, quality: Dict, validations: Dict):
        """Save comprehensive monitoring report"""
        
        report = {
            'timestamp': datetime.now().isoformat(),
            'system_health': health_check,
            'coverage_validation': coverage,
            'data_quality': quality,
            'automated_validations': validations,
            'summary': {
                'overall_status': 'healthy' if validations['failed'] == 0 else 'issues_detected',
                'critical_errors': len([e for e in health_check.get('errors', [])]),
                'warnings': len(health_check.get('warnings', [])) + validations['warnings'],
                'tests_passed': validations['passed'],
                'tests_failed': validations['failed']
            }
        }
        
        # Save to file
        report_file = f"/Users/gabrielblehaut/Desktop/TDB/monitoring_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(report_file, 'w') as f:
            json.dump(report, f, indent=2, default=str)
        
        print(f"\n💾 MONITORING REPORT SAVED")
        print(f"File: {report_file}")
        print(f"Overall Status: {report['summary']['overall_status'].upper()}")
        print(f"Tests Passed: {report['summary']['tests_passed']}")
        print(f"Critical Errors: {report['summary']['critical_errors']}")
        print(f"Warnings: {report['summary']['warnings']}")
        
        return report

def main():
    """Execute comprehensive monitoring and validation"""
    
    print("🚀 TDB MONITORING & VALIDATION SYSTEM")
    print("="*60)
    
    monitor = TDBMonitoringSystem()
    
    # Run all monitoring checks
    health_check = monitor.create_system_health_check()
    coverage = monitor.validate_company_coverage()
    quality = monitor.create_data_quality_dashboard()
    validations = monitor.create_automated_validation_suite()
    
    # Generate comprehensive report
    report = monitor.save_monitoring_report(health_check, coverage, quality, validations)
    
    print(f"\n" + "="*60)
    print("✅ MONITORING COMPLETE")
    print("This system should be run after every major ETL operation")
    print("Consider setting up automated daily/weekly monitoring")
    
    return report

if __name__ == "__main__":
    main()