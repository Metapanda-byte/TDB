#!/usr/bin/env python3
"""
SYSTEMATIC DATA VERIFICATION - GET TO THE BOTTOM OF THE PLUMBING
No assumptions, no shortcuts, methodical fact-finding only.
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from collections import defaultdict, Counter
import json
import time

class SystematicDataVerifier:
    def __init__(self):
        self.supabase = get_supabase()
        self.results = {}
        self.verification_log = []
    
    def log_step(self, step_name, result):
        """Log each verification step for transparency"""
        timestamp = time.strftime("%H:%M:%S")
        self.verification_log.append({
            'timestamp': timestamp,
            'step': step_name,
            'result': result
        })
        print(f"[{timestamp}] {step_name}: {result}")
    
    def verify_table_structure(self, table_name):
        """Step 1: Verify table exists and get basic structure"""
        try:
            # Get one record to understand structure
            result = self.supabase.table(table_name).select('*').limit(1).execute()
            
            if result.data:
                columns = list(result.data[0].keys())
                # Get total count
                count_result = self.supabase.table(table_name).select('*', count='exact').limit(1).execute()
                total_count = count_result.count
                
                table_info = {
                    'exists': True,
                    'columns': columns,
                    'total_records': total_count,
                    'sample_record': result.data[0]
                }
            else:
                table_info = {
                    'exists': True,
                    'columns': [],
                    'total_records': 0,
                    'sample_record': None
                }
                
        except Exception as e:
            table_info = {
                'exists': False,
                'error': str(e),
                'columns': [],
                'total_records': 0
            }
        
        self.results[f'{table_name}_structure'] = table_info
        self.log_step(f"Table {table_name} structure", f"{'✅' if table_info['exists'] else '❌'} {table_info.get('total_records', 0):,} records")
        return table_info
    
    def get_all_unique_values(self, table_name, column_name, description="values"):
        """Step 2: Get ALL unique values from a column with proper pagination"""
        self.log_step(f"Getting all {description} from {table_name}.{column_name}", "Starting...")
        
        all_values = []
        offset = 0
        batch_size = 1000
        
        while True:
            try:
                batch = self.supabase.table(table_name).select(column_name).range(offset, offset + batch_size - 1).execute()
                
                if not batch.data:
                    break
                
                # Extract values from this batch
                batch_values = [record[column_name] for record in batch.data if record[column_name]]
                all_values.extend(batch_values)
                
                # Progress logging
                if offset % 10000 == 0 and offset > 0:
                    self.log_step(f"Progress {table_name}.{column_name}", f"Loaded {len(all_values):,} values")
                
                # Check if we got fewer records than requested (indicates end)
                if len(batch.data) < batch_size:
                    break
                
                offset += batch_size
                
            except Exception as e:
                self.log_step(f"Error in {table_name}.{column_name}", f"❌ {str(e)}")
                break
        
        # Count unique values
        unique_values = list(set(all_values))
        value_counts = Counter(all_values)
        
        result = {
            'total_records': len(all_values),
            'unique_count': len(unique_values),
            'unique_values': unique_values,
            'value_counts': dict(value_counts),
            'most_common': value_counts.most_common(10)
        }
        
        self.results[f'{table_name}_{column_name}_analysis'] = result
        self.log_step(f"Completed {table_name}.{column_name}", f"✅ {len(all_values):,} total, {len(unique_values)} unique {description}")
        
        return result
    
    def verify_data_linkage(self, source_table, source_key, target_table, target_key, description):
        """Step 3: Verify data linkage between tables"""
        self.log_step(f"Verifying linkage: {description}", "Starting...")
        
        # Get source keys
        source_analysis = self.results.get(f'{source_table}_{source_key}_analysis')
        if not source_analysis:
            self.log_step(f"Missing source analysis for {source_table}.{source_key}", "❌ Skipping linkage check")
            return None
        
        # Get target keys  
        target_analysis = self.results.get(f'{target_table}_{target_key}_analysis')
        if not target_analysis:
            self.log_step(f"Missing target analysis for {target_table}.{target_key}", "❌ Skipping linkage check")
            return None
        
        source_keys = set(source_analysis['unique_values'])
        target_keys = set(target_analysis['unique_values'])
        
        # Calculate overlaps
        overlap = source_keys & target_keys
        source_only = source_keys - target_keys
        target_only = target_keys - source_keys
        
        linkage_result = {
            'source_unique': len(source_keys),
            'target_unique': len(target_keys),
            'overlap_count': len(overlap),
            'overlap_values': list(overlap)[:20],  # Sample
            'source_only_count': len(source_only),
            'source_only_values': list(source_only)[:10],  # Sample
            'target_only_count': len(target_only),
            'target_only_values': list(target_only)[:10],  # Sample
            'overlap_percentage': (len(overlap) / len(source_keys)) * 100 if source_keys else 0
        }
        
        self.results[f'linkage_{source_table}_{target_table}'] = linkage_result
        self.log_step(f"Linkage {description}", f"✅ {len(overlap)} overlapping keys ({linkage_result['overlap_percentage']:.1f}% match)")
        
        return linkage_result
    
    def verify_company_mapping(self):
        """Step 4: Verify company_id to ticker mapping"""
        self.log_step("Verifying company mapping", "Starting...")
        
        try:
            # Get all company records
            all_companies = []
            offset = 0
            
            while True:
                batch = self.supabase.table('companies').select('id, ticker, name').range(offset, offset + 999).execute()
                if not batch.data:
                    break
                all_companies.extend(batch.data)
                if len(batch.data) < 1000:
                    break
                offset += 1000
            
            # Create mappings
            id_to_ticker = {}
            ticker_to_id = {}
            
            for company in all_companies:
                company_id = company['id']
                ticker = company['ticker']
                
                id_to_ticker[company_id] = ticker
                ticker_to_id[ticker] = company_id
            
            mapping_result = {
                'total_companies': len(all_companies),
                'id_to_ticker_count': len(id_to_ticker),
                'ticker_to_id_count': len(ticker_to_id),
                'sample_mappings': dict(list(id_to_ticker.items())[:10])
            }
            
            self.results['company_mapping'] = mapping_result
            self.results['id_to_ticker'] = id_to_ticker
            self.results['ticker_to_id'] = ticker_to_id
            
            self.log_step("Company mapping", f"✅ {len(all_companies)} companies mapped")
            return mapping_result
            
        except Exception as e:
            self.log_step("Company mapping", f"❌ Error: {str(e)}")
            return None
    
    def cross_verify_analytics_sources(self):
        """Step 5: Cross-verify analytics against source data"""
        self.log_step("Cross-verifying analytics sources", "Starting...")
        
        analytics_tickers = self.results.get('company_financials_analytics_daily_ticker_analysis', {}).get('unique_values', [])
        if not analytics_tickers:
            self.log_step("No analytics tickers found", "❌ Skipping verification")
            return None
        
        # Get company mapping
        ticker_to_id = self.results.get('ticker_to_id', {})
        
        verification_results = []
        
        # Sample 20 analytics tickers for verification
        sample_tickers = analytics_tickers[:20]
        
        self.log_step("Sampling analytics tickers", f"Verifying {len(sample_tickers)} companies")
        
        for ticker in sample_tickers:
            verification = {
                'ticker': ticker,
                'has_company_record': ticker in ticker_to_id,
                'company_id': ticker_to_id.get(ticker),
                'has_market_data': False,
                'market_records': 0,
                'has_financial_data': False,  
                'financial_records': 0
            }
            
            if verification['has_company_record']:
                company_id = verification['company_id']
                
                # Check market data (both tables)
                try:
                    market_old = self.supabase.table('market_data').select('company_id', count='exact').eq('company_id', company_id).execute()
                    market_old_count = market_old.count or 0
                except:
                    market_old_count = 0
                
                try:
                    market_new = self.supabase.table('market_data_daily').select('ticker', count='exact').eq('ticker', ticker).execute()
                    market_new_count = market_new.count or 0
                except:
                    market_new_count = 0
                
                verification['market_records'] = market_old_count + market_new_count
                verification['has_market_data'] = verification['market_records'] > 0
                
                # Check financial data
                try:
                    financial = self.supabase.table('financial_statements').select('company_id', count='exact').eq('company_id', company_id).execute()
                    verification['financial_records'] = financial.count or 0
                    verification['has_financial_data'] = verification['financial_records'] > 0
                except:
                    verification['financial_records'] = 0
                    verification['has_financial_data'] = False
            
            verification_results.append(verification)
            
            # Log individual verification
            status = "✅" if verification['has_market_data'] and verification['has_financial_data'] else "⚠️" if verification['has_market_data'] or verification['has_financial_data'] else "❌"
            self.log_step(f"  {ticker}", f"{status} Market:{verification['market_records']} Financial:{verification['financial_records']}")
        
        # Summarize results
        complete_count = len([v for v in verification_results if v['has_market_data'] and v['has_financial_data']])
        partial_count = len([v for v in verification_results if (v['has_market_data'] or v['has_financial_data']) and not (v['has_market_data'] and v['has_financial_data'])])
        missing_count = len([v for v in verification_results if not v['has_market_data'] and not v['has_financial_data']])
        
        cross_verification = {
            'sample_size': len(verification_results),
            'complete_pipelines': complete_count,
            'partial_pipelines': partial_count,
            'missing_data': missing_count,
            'complete_percentage': (complete_count / len(verification_results)) * 100,
            'verification_details': verification_results
        }
        
        self.results['cross_verification'] = cross_verification
        self.log_step("Cross-verification summary", f"✅ {complete_count}/{len(verification_results)} complete, {partial_count} partial, {missing_count} missing")
        
        return cross_verification
    
    def run_systematic_verification(self):
        """Run the complete systematic verification"""
        print("🔬 SYSTEMATIC DATA VERIFICATION")
        print("=" * 60)
        print("Methodical fact-finding with no assumptions")
        print()
        
        # Step 1: Verify table structures
        print("📋 STEP 1: VERIFY TABLE STRUCTURES")
        print("-" * 40)
        
        tables_to_verify = [
            'companies',
            'market_data',
            'market_data_daily', 
            'financial_statements',
            'company_financials_analytics_daily'
        ]
        
        for table in tables_to_verify:
            self.verify_table_structure(table)
        
        print()
        
        # Step 2: Get unique values from key columns
        print("🔍 STEP 2: ANALYZE KEY COLUMNS")
        print("-" * 40)
        
        # Companies table
        if self.results['companies_structure']['exists']:
            self.get_all_unique_values('companies', 'ticker', 'company tickers')
        
        # Market data
        if self.results['market_data_daily_structure']['exists']:
            self.get_all_unique_values('market_data_daily', 'ticker', 'market data tickers')
        
        # Financial data (need to map company_id to ticker later)
        if self.results['financial_statements_structure']['exists']:
            self.get_all_unique_values('financial_statements', 'company_id', 'financial company IDs')
        
        # Analytics data
        if self.results['company_financials_analytics_daily_structure']['exists']:
            self.get_all_unique_values('company_financials_analytics_daily', 'ticker', 'analytics tickers')
        
        print()
        
        # Step 3: Verify company mapping
        print("🔗 STEP 3: VERIFY COMPANY MAPPING")
        print("-" * 40)
        
        self.verify_company_mapping()
        
        print()
        
        # Step 4: Verify data linkages
        print("🔗 STEP 4: VERIFY DATA LINKAGES")  
        print("-" * 40)
        
        # Companies -> Market Data
        self.verify_data_linkage(
            'companies', 'ticker',
            'market_data_daily', 'ticker', 
            'Companies to Market Data'
        )
        
        # Companies -> Analytics
        self.verify_data_linkage(
            'companies', 'ticker',
            'company_financials_analytics_daily', 'ticker',
            'Companies to Analytics'
        )
        
        print()
        
        # Step 5: Cross-verify analytics sources
        print("✅ STEP 5: CROSS-VERIFY ANALYTICS SOURCES")
        print("-" * 40)
        
        self.cross_verify_analytics_sources()
        
        print()
        
        # Final summary
        self.generate_systematic_summary()
        
        return self.results
    
    def generate_systematic_summary(self):
        """Generate final systematic summary"""
        print("📊 SYSTEMATIC VERIFICATION SUMMARY")
        print("=" * 60)
        
        # Table existence summary
        print("📋 TABLE STATUS:")
        for table in ['companies', 'market_data_daily', 'financial_statements', 'company_financials_analytics_daily']:
            structure = self.results.get(f'{table}_structure', {})
            exists = structure.get('exists', False)
            count = structure.get('total_records', 0)
            status = "✅" if exists and count > 0 else "⚠️" if exists else "❌"
            print(f"   {status} {table}: {count:,} records")
        
        print()
        
        # Key metrics
        companies_count = self.results.get('companies_ticker_analysis', {}).get('unique_count', 0)
        market_tickers = self.results.get('market_data_daily_ticker_analysis', {}).get('unique_count', 0) 
        analytics_tickers = self.results.get('company_financials_analytics_daily_ticker_analysis', {}).get('unique_count', 0)
        
        print("📊 KEY METRICS:")
        print(f"   Total Companies: {companies_count}")
        print(f"   Companies with Market Data: {market_tickers}")
        print(f"   Companies with Analytics: {analytics_tickers}")
        
        # Cross-verification results
        cross_verify = self.results.get('cross_verification', {})
        if cross_verify:
            print(f"   Sample Verification: {cross_verify['complete_pipelines']}/{cross_verify['sample_size']} complete ({cross_verify['complete_percentage']:.1f}%)")
        
        print()
        
        # Final determination
        print("🎯 FINAL DETERMINATION:")
        
        if analytics_tickers > 300 and cross_verify.get('complete_percentage', 0) > 70:
            print("   ✅ CONFIRMED: Large-scale analytics with verified source data")
            print(f"   ✅ ESTIMATE: ~{analytics_tickers} companies with complete pipelines")
        elif analytics_tickers > 100 and cross_verify.get('complete_percentage', 0) > 50:
            print("   ⚠️  MODERATE: Medium-scale analytics with mixed source data")
            print(f"   ⚠️  ESTIMATE: ~{analytics_tickers} companies, some with incomplete data")
        elif analytics_tickers > 10:
            print("   🔴 LIMITED: Small-scale analytics with questionable source data")
            print(f"   🔴 ESTIMATE: Only ~{analytics_tickers} companies with reliable data")
        else:
            print("   ❌ MINIMAL: Very few analytics with unverified sources")
            print("   ❌ System appears to be in early development stage")
        
        print()
        print("🔬 VERIFICATION LOG:")
        for entry in self.verification_log[-10:]:  # Last 10 entries
            print(f"   [{entry['timestamp']}] {entry['step']}: {entry['result']}")

if __name__ == "__main__":
    verifier = SystematicDataVerifier()
    results = verifier.run_systematic_verification()