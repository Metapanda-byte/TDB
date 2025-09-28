#!/usr/bin/env python3
"""
Autonomous Pipeline Completion Orchestrator
Coordinates all phases to achieve maximum completeness while user is away
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import subprocess
import time
from datetime import datetime
import json

class AutonomousPipelineCompletion:
    def __init__(self):
        self.supabase = get_supabase()
        self.start_time = datetime.now()
        self.log_file = f"/Users/gabrielblehaut/Desktop/TDB/autonomous_completion_log_{self.start_time.strftime('%Y%m%d_%H%M%S')}.txt"
        
        print("🤖 AUTONOMOUS PIPELINE COMPLETION ORCHESTRATOR")
        print("=" * 90)
        print(f"🕐 Started at: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"🎯 Goal: Maximum completeness scores across all S&P 500 companies")
        print(f"📝 Log file: {self.log_file}")
        
    def log_phase(self, phase: str, message: str):
        """Log phase progress to both console and file"""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_entry = f"[{timestamp}] {phase}: {message}"
        print(log_entry)
        
        try:
            with open(self.log_file, 'a') as f:
                f.write(log_entry + "\\n")
        except:
            pass  # Don't fail on logging issues
        
        sys.stdout.flush()
    
    def get_current_pipeline_status(self):
        """Get comprehensive current pipeline status"""
        try:
            # Get companies with each data type
            companies_count = self.supabase.table('companies').select('*', count='exact').execute().count
            
            # Financial data
            fin_companies = self.supabase.table('financial_statements').select('company_id').execute()
            unique_fin = len(set([r['company_id'] for r in fin_companies.data]))
            
            # Market data (raw)
            market_companies = set()
            offset = 0
            while True:
                batch = self.supabase.table('market_data').select('company_id').range(offset, offset + 999).execute()
                if not batch.data:
                    break
                market_companies.update([r['company_id'] for r in batch.data])
                if len(batch.data) < 1000:
                    break
                offset += 1000
            
            # Market data daily
            daily_companies = self.supabase.table('market_data_daily').select('ticker').execute()
            unique_daily = len(set([r['ticker'] for r in daily_companies.data]))
            
            # Analytics
            analytics_companies = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
            unique_analytics = len(set([r['ticker'] for r in analytics_companies.data]))
            
            return {
                'total_companies': companies_count,
                'financial_companies': unique_fin,
                'market_companies': len(market_companies),
                'daily_companies': unique_daily,
                'analytics_companies': unique_analytics,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            self.log_phase("STATUS", f"Error getting status: {str(e)}")
            return None
    
    def run_phase_1_market_loading(self):
        """Phase 1: Complete market data loading"""
        self.log_phase("PHASE_1", "Starting market data loading completion")
        
        initial_status = self.get_current_pipeline_status()
        if initial_status:
            self.log_phase("PHASE_1", f"Initial status: {initial_status['market_companies']}/325 companies have market data")
        
        # The market data loader should already be running in background
        # We'll monitor its progress and wait for completion
        
        # Wait for background process to complete (max 30 minutes)
        max_wait_time = 30 * 60  # 30 minutes
        wait_start = time.time()
        
        while time.time() - wait_start < max_wait_time:
            current_status = self.get_current_pipeline_status()
            if current_status:
                market_coverage = current_status['market_companies'] / current_status['total_companies']
                self.log_phase("PHASE_1", f"Progress: {current_status['market_companies']}/325 companies ({market_coverage*100:.1f}%)")
                
                if market_coverage >= 0.98:  # 98% or higher coverage
                    self.log_phase("PHASE_1", "✅ Market data loading phase complete!")
                    return {'success': True, 'final_status': current_status}
            
            time.sleep(30)  # Check every 30 seconds
        
        # If we reach here, loading took too long
        final_status = self.get_current_pipeline_status()
        self.log_phase("PHASE_1", f"⚠️ Market data loading timeout. Final: {final_status['market_companies'] if final_status else 'unknown'}/325 companies")
        return {'success': False, 'timeout': True, 'final_status': final_status}
    
    def run_phase_2_market_processing(self):
        """Phase 2: Process market_data to market_data_daily"""
        self.log_phase("PHASE_2", "Starting market data processing (raw → daily)")
        
        try:
            process = subprocess.run(
                ['python3', '/Users/gabrielblehaut/Desktop/TDB/market_data_processor.py'],
                capture_output=True,
                text=True,
                timeout=1800  # 30 minute timeout
            )
            
            if process.returncode == 0:
                self.log_phase("PHASE_2", "✅ Market data processing complete!")
                # Log key output lines
                for line in process.stdout.split('\\n')[-10:]:
                    if line.strip() and ('✅' in line or '📊' in line or 'COMPLETE' in line):
                        self.log_phase("PHASE_2", f"  {line.strip()}")
                return {'success': True, 'output': process.stdout}
            else:
                self.log_phase("PHASE_2", f"❌ Market processing failed: {process.stderr}")
                return {'success': False, 'error': process.stderr}
                
        except subprocess.TimeoutExpired:
            self.log_phase("PHASE_2", "⚠️ Market processing timeout")
            return {'success': False, 'timeout': True}
        except Exception as e:
            self.log_phase("PHASE_2", f"❌ Market processing error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def run_phase_3_analytics_etl(self):
        """Phase 3: Run analytics ETL"""
        self.log_phase("PHASE_3", "Starting analytics ETL processing")
        
        try:
            process = subprocess.run(
                ['python3', '/Users/gabrielblehaut/Desktop/TDB/analytics_etl_processor.py'],
                capture_output=True,
                text=True,
                timeout=2700  # 45 minute timeout
            )
            
            if process.returncode == 0:
                self.log_phase("PHASE_3", "✅ Analytics ETL complete!")
                # Log key results
                for line in process.stdout.split('\\n')[-15:]:
                    if line.strip() and ('✅' in line or '📊' in line or 'COMPLETE' in line or 'RESULTS' in line):
                        self.log_phase("PHASE_3", f"  {line.strip()}")
                return {'success': True, 'output': process.stdout}
            else:
                self.log_phase("PHASE_3", f"❌ Analytics ETL failed: {process.stderr}")
                return {'success': False, 'error': process.stderr}
                
        except subprocess.TimeoutExpired:
            self.log_phase("PHASE_3", "⚠️ Analytics ETL timeout")
            return {'success': False, 'timeout': True}
        except Exception as e:
            self.log_phase("PHASE_3", f"❌ Analytics ETL error: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def generate_final_report(self):
        """Generate final completion report"""
        self.log_phase("FINAL", "Generating completion report")
        
        try:
            # Run pipeline monitoring to get final status
            process = subprocess.run(
                ['python3', '/Users/gabrielblehaut/Desktop/TDB/pipeline_visual_matrix.py'],
                capture_output=True,
                text=True,
                timeout=300
            )
            
            # Get final status
            final_status = self.get_current_pipeline_status()
            completion_time = datetime.now()
            total_time = completion_time - self.start_time
            
            # Generate summary
            report = {
                'completion_time': completion_time.isoformat(),
                'total_duration_minutes': total_time.total_seconds() / 60,
                'final_status': final_status,
                'pipeline_matrix_output': process.stdout if process.returncode == 0 else 'Error generating matrix'
            }
            
            # Save report
            report_file = f"/Users/gabrielblehaut/Desktop/TDB/completion_report_{completion_time.strftime('%Y%m%d_%H%M%S')}.json"
            with open(report_file, 'w') as f:
                json.dump(report, f, indent=2)
            
            # Log summary
            if final_status:
                self.log_phase("FINAL", f"🎉 COMPLETION SUMMARY:")
                self.log_phase("FINAL", f"   Total time: {total_time.total_seconds()/60:.1f} minutes")
                self.log_phase("FINAL", f"   Companies: {final_status['total_companies']}")
                self.log_phase("FINAL", f"   With financials: {final_status['financial_companies']} ({100*final_status['financial_companies']/final_status['total_companies']:.1f}%)")
                self.log_phase("FINAL", f"   With market data: {final_status['market_companies']} ({100*final_status['market_companies']/final_status['total_companies']:.1f}%)")
                self.log_phase("FINAL", f"   With daily data: {final_status['daily_companies']} ({100*final_status['daily_companies']/final_status['total_companies']:.1f}%)")
                self.log_phase("FINAL", f"   With analytics: {final_status['analytics_companies']} ({100*final_status['analytics_companies']/final_status['total_companies']:.1f}%)")
                self.log_phase("FINAL", f"📊 Report saved: {report_file}")
            
            return report
            
        except Exception as e:
            self.log_phase("FINAL", f"❌ Report generation error: {str(e)}")
            return {'error': str(e)}
    
    def run_autonomous_completion(self):
        """Run the complete autonomous pipeline completion"""
        self.log_phase("START", "🚀 Beginning autonomous pipeline completion")
        
        results = {
            'start_time': self.start_time.isoformat(),
            'phases': {}
        }
        
        # Phase 1: Market data loading (wait for background process)
        results['phases']['phase_1'] = self.run_phase_1_market_loading()
        
        # Phase 2: Market data processing
        if results['phases']['phase_1'].get('success', False):
            results['phases']['phase_2'] = self.run_phase_2_market_processing()
        else:
            self.log_phase("PHASE_2", "⏭️ Skipped due to Phase 1 issues, but attempting anyway...")
            results['phases']['phase_2'] = self.run_phase_2_market_processing()
        
        # Phase 3: Analytics ETL
        if results['phases']['phase_2'].get('success', False):
            results['phases']['phase_3'] = self.run_phase_3_analytics_etl()
        else:
            self.log_phase("PHASE_3", "⏭️ Skipped due to Phase 2 issues, but attempting anyway...")
            results['phases']['phase_3'] = self.run_phase_3_analytics_etl()
        
        # Final report
        results['final_report'] = self.generate_final_report()
        
        # Overall success
        all_success = all(
            results['phases'][phase].get('success', False) 
            for phase in results['phases']
        )
        
        if all_success:
            self.log_phase("COMPLETE", "🎉 ALL PHASES COMPLETED SUCCESSFULLY!")
            self.log_phase("COMPLETE", "🏆 MAXIMUM COMPLETENESS ACHIEVED ACROSS S&P 500")
        else:
            self.log_phase("COMPLETE", "⚠️ Some phases had issues, but processing attempted")
        
        self.log_phase("COMPLETE", "👤 User can return to see results")
        
        return results

def main():
    """Main autonomous completion execution"""
    orchestrator = AutonomousPipelineCompletion()
    return orchestrator.run_autonomous_completion()

if __name__ == "__main__":
    results = main()