#!/usr/bin/env python3
"""
TDB Data Governance Enforcer
Automatically enforces catalog updates and documentation
"""

import functools
import logging
from datetime import datetime
from typing import Any, Callable, Dict, List
from supabase import create_client
import json
import os

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class GovernanceEnforcer:
    """Enforces data governance rules automatically"""
    
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.violations = []
        
    def require_catalog_entry(self, table_name: str):
        """Decorator that ensures table is in catalog before operations"""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                # Check if table is cataloged
                catalog_check = self.supabase.table('data_catalog').select('*').eq('table_name', table_name).execute()
                
                if not catalog_check.data:
                    error_msg = f"❌ GOVERNANCE VIOLATION: Table '{table_name}' not in catalog! Run: python3 10_data_catalog_manager.py"
                    logger.error(error_msg)
                    self.violations.append({
                        'type': 'missing_catalog',
                        'table': table_name,
                        'timestamp': datetime.now().isoformat()
                    })
                    raise ValueError(error_msg)
                
                # Check if catalog is stale (>7 days old)
                last_updated = catalog_check.data[0].get('last_updated')
                if last_updated:
                    last_update_date = datetime.fromisoformat(last_updated.replace('T', ' '))
                    days_old = (datetime.now() - last_update_date).days
                    if days_old > 7:
                        logger.warning(f"⚠️ Catalog entry for '{table_name}' is {days_old} days old. Consider updating.")
                
                return func(*args, **kwargs)
            return wrapper
        return decorator
    
    def track_etl_run(self, pipeline_name: str):
        """Decorator that automatically tracks ETL runs"""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                start_time = datetime.now()
                run_record = {
                    'pipeline_name': pipeline_name,
                    'start_time': start_time.isoformat(),
                    'status': 'running'
                }
                
                # Insert run record
                run_result = self.supabase.table('etl_run_history').insert(run_record).execute()
                run_id = run_result.data[0]['id'] if run_result.data else None
                
                try:
                    # Execute the ETL
                    result = func(*args, **kwargs)
                    
                    # Update run record with success
                    end_time = datetime.now()
                    update_record = {
                        'end_time': end_time.isoformat(),
                        'status': 'success',
                        'execution_time_seconds': (end_time - start_time).total_seconds()
                    }
                    
                    if run_id:
                        self.supabase.table('etl_run_history').update(update_record).eq('id', run_id).execute()
                    
                    logger.info(f"✅ ETL run tracked: {pipeline_name} completed in {update_record['execution_time_seconds']}s")
                    
                    # Auto-update catalog stats
                    self._update_catalog_stats(pipeline_name)
                    
                    return result
                    
                except Exception as e:
                    # Update run record with failure
                    if run_id:
                        self.supabase.table('etl_run_history').update({
                            'end_time': datetime.now().isoformat(),
                            'status': 'failed',
                            'error_message': str(e)
                        }).eq('id', run_id).execute()
                    
                    logger.error(f"❌ ETL failed: {e}")
                    raise
                    
            return wrapper
        return decorator
    
    def _update_catalog_stats(self, pipeline_name: str):
        """Auto-update catalog statistics after ETL"""
        logger.info(f"📊 Auto-updating catalog stats for {pipeline_name}")
        
        # Map pipeline to affected tables
        pipeline_tables = {
            'daily_analytics': ['company_financials_analytics_daily'],
            'aggregation_etl': ['company_financials_analytics_weekly', 'company_financials_analytics_monthly'],
            'segment_loader': ['segment_data']
        }
        
        tables = pipeline_tables.get(pipeline_name, [])
        
        for table in tables:
            try:
                # Get fresh stats
                count_result = self.supabase.table(table).select('*', count='exact').execute()
                
                # Update catalog
                self.supabase.table('data_catalog').update({
                    'record_count': count_result.count,
                    'last_updated': datetime.now().isoformat()
                }).eq('table_name', table).execute()
                
                logger.info(f"  Updated {table}: {count_result.count} records")
                
            except Exception as e:
                logger.warning(f"  Could not update stats for {table}: {e}")
    
    def validate_new_data_addition(self, table_name: str, columns: List[str]) -> Dict:
        """Validate that new data addition follows governance rules"""
        issues = []
        
        # 1. Check catalog exists
        catalog = self.supabase.table('data_catalog').select('*').eq('table_name', table_name).execute()
        if not catalog.data:
            issues.append(f"Table {table_name} not in catalog")
        
        # 2. Check column documentation
        for column in columns:
            col_doc = self.supabase.table('column_metadata').select('*').eq('table_name', table_name).eq('column_name', column).execute()
            if not col_doc.data:
                issues.append(f"Column {column} not documented")
        
        # 3. Check CLAUDE.md is recent
        claude_path = '/Users/gabrielblehaut/Desktop/TDB/CLAUDE.md'
        if os.path.exists(claude_path):
            mod_time = datetime.fromtimestamp(os.path.getmtime(claude_path))
            days_old = (datetime.now() - mod_time).days
            if days_old > 7:
                issues.append(f"CLAUDE.md is {days_old} days old - needs update")
        else:
            issues.append("CLAUDE.md not found")
        
        # 4. Check lineage exists
        lineage = self.supabase.table('data_lineage').select('*').eq('destination_table', table_name).execute()
        if not lineage.data:
            issues.append(f"No lineage record for {table_name}")
        
        return {
            'valid': len(issues) == 0,
            'issues': issues,
            'recommendation': self._get_fix_commands(issues)
        }
    
    def _get_fix_commands(self, issues: List[str]) -> List[str]:
        """Generate commands to fix governance issues"""
        commands = []
        
        for issue in issues:
            if 'not in catalog' in issue:
                commands.append("python3 10_data_catalog_manager.py  # Re-catalog tables")
            elif 'not documented' in issue:
                commands.append("# Add to column_metadata table via SQL")
            elif 'CLAUDE.md' in issue:
                commands.append("# Update CLAUDE.md with new schema info")
            elif 'lineage' in issue:
                commands.append("# Add lineage record via SQL or ETL")
        
        return commands
    
    def enforce_weekly_maintenance(self) -> Dict:
        """Check if weekly maintenance tasks are being done"""
        maintenance_issues = []
        
        # Check catalog freshness
        stale_tables = self.supabase.table('data_catalog').select('table_name, last_updated').execute()
        
        for table in stale_tables.data:
            if table['last_updated']:
                last_update = datetime.fromisoformat(table['last_updated'].replace('T', ' '))
                days_old = (datetime.now() - last_update).days
                if days_old > 7:
                    maintenance_issues.append(f"{table['table_name']}: {days_old} days since catalog update")
        
        # Check ETL run history
        last_week = (datetime.now() - timedelta(days=7)).isoformat()
        recent_runs = self.supabase.table('etl_run_history').select('pipeline_name').gte('start_time', last_week).execute()
        
        pipelines_run = set([r['pipeline_name'] for r in recent_runs.data])
        expected_pipelines = {'daily_analytics', 'aggregation_etl'}
        missing_pipelines = expected_pipelines - pipelines_run
        
        for pipeline in missing_pipelines:
            maintenance_issues.append(f"Pipeline '{pipeline}' not run in past week")
        
        return {
            'compliant': len(maintenance_issues) == 0,
            'issues': maintenance_issues,
            'action_needed': 'Run: python3 10_data_catalog_manager.py' if maintenance_issues else None
        }


# Create wrapper functions for ETL pipelines
enforcer = GovernanceEnforcer()

@enforcer.track_etl_run('daily_analytics')
def run_daily_analytics_etl():
    """Example wrapped ETL function"""
    # Your ETL code here
    logger.info("Running daily analytics ETL...")
    # This automatically tracks the run and updates catalog
    return {'status': 'success', 'records': 1000}

@enforcer.track_etl_run('aggregation_etl')
def run_aggregation_etl():
    """Example wrapped aggregation ETL"""
    logger.info("Running aggregation ETL...")
    return {'status': 'success', 'records': 500}


def create_governance_pre_commit_hook():
    """Generate a pre-commit hook for governance"""
    hook_content = '''#!/usr/bin/env python3
"""Pre-commit hook to enforce data governance"""
import sys
import subprocess

def check_governance():
    # Run governance checks
    result = subprocess.run(['python3', '11_data_governance_enforcer.py', '--check'], 
                          capture_output=True, text=True)
    
    if 'VIOLATION' in result.stdout:
        print("❌ Governance check failed!")
        print(result.stdout)
        return 1
    
    print("✅ Governance checks passed")
    return 0

if __name__ == "__main__":
    sys.exit(check_governance())
'''
    
    with open('.git/hooks/pre-commit', 'w') as f:
        f.write(hook_content)
    
    # Make executable
    import os
    os.chmod('.git/hooks/pre-commit', 0o755)
    
    print("✅ Git pre-commit hook installed")


def main():
    """Run governance checks"""
    import sys
    
    enforcer = GovernanceEnforcer()
    
    print("🛡️ TDB DATA GOVERNANCE ENFORCER")
    print("="*50)
    
    # Check if this is a --check call
    if len(sys.argv) > 1 and sys.argv[1] == '--check':
        # Quick check mode for pre-commit
        maintenance = enforcer.enforce_weekly_maintenance()
        if not maintenance['compliant']:
            print("VIOLATION: Governance issues found")
            for issue in maintenance['issues']:
                print(f"  - {issue}")
            sys.exit(1)
        sys.exit(0)
    
    # Full governance report
    print("\n📊 Weekly Maintenance Check:")
    maintenance = enforcer.enforce_weekly_maintenance()
    if maintenance['compliant']:
        print("✅ All maintenance tasks up to date")
    else:
        print("⚠️ Maintenance needed:")
        for issue in maintenance['issues']:
            print(f"  - {issue}")
        if maintenance['action_needed']:
            print(f"\n  Action: {maintenance['action_needed']}")
    
    # Test validation
    print("\n🔍 Testing New Data Validation:")
    validation = enforcer.validate_new_data_addition('test_table', ['test_column'])
    if validation['valid']:
        print("✅ Governance rules satisfied")
    else:
        print("❌ Governance violations:")
        for issue in validation['issues']:
            print(f"  - {issue}")
        print("\n  Fix with:")
        for cmd in validation['recommendation']:
            print(f"    {cmd}")
    
    # Show violations log
    if enforcer.violations:
        print("\n⚠️ Session Violations:")
        for violation in enforcer.violations:
            print(f"  - {violation['type']}: {violation['table']} at {violation['timestamp']}")
    
    print("\n💡 To enforce automatically:")
    print("  1. Wrap ETL functions with @enforcer.track_etl_run()")
    print("  2. Use @enforcer.require_catalog_entry() on data operations")
    print("  3. Install pre-commit hook: create_governance_pre_commit_hook()")

if __name__ == "__main__":
    main()