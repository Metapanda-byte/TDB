#!/usr/bin/env python3
"""
Example: ETL with automatic governance enforcement
Shows how to wrap existing ETLs with governance tracking
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from data_governance_enforcer import GovernanceEnforcer
import subprocess
import logging

logger = logging.getLogger(__name__)

# Create enforcer
enforcer = GovernanceEnforcer()

@enforcer.track_etl_run('daily_analytics')
@enforcer.require_catalog_entry('company_financials_analytics_daily')
def run_daily_analytics_with_governance():
    """Run daily analytics ETL with automatic governance tracking"""
    
    logger.info("Starting daily analytics ETL with governance...")
    
    # Run the actual ETL
    result = subprocess.run(
        ['python3', '03_etl_data_transformation_point_in_time.py'],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        raise Exception(f"ETL failed: {result.stderr}")
    
    # Parse results for tracking
    lines = result.stdout.split('\n')
    records_processed = 0
    for line in lines:
        if 'records processed' in line.lower():
            # Extract number from line
            import re
            numbers = re.findall(r'\d+', line)
            if numbers:
                records_processed = int(numbers[0])
    
    return {
        'status': 'success',
        'records_processed': records_processed,
        'output': result.stdout
    }

@enforcer.track_etl_run('aggregation_etl')
@enforcer.require_catalog_entry('company_financials_analytics_weekly')
def run_aggregation_with_governance():
    """Run aggregation ETL with automatic governance tracking"""
    
    logger.info("Starting aggregation ETL with governance...")
    
    # Run the actual ETL
    result = subprocess.run(
        ['python3', '07_aggregation_etl.py'],
        capture_output=True,
        text=True
    )
    
    if result.returncode != 0:
        raise Exception(f"ETL failed: {result.stderr}")
    
    return {
        'status': 'success',
        'output': result.stdout
    }

def main():
    """Demo governance-wrapped ETLs"""
    
    print("🛡️ RUNNING ETLs WITH GOVERNANCE ENFORCEMENT")
    print("="*50)
    
    # These ETLs will automatically:
    # 1. Check catalog entries exist
    # 2. Track run in etl_run_history
    # 3. Update catalog stats after completion
    # 4. Log any violations
    
    try:
        print("\n📊 Running Daily Analytics ETL...")
        daily_result = run_daily_analytics_with_governance()
        print(f"✅ Completed: {daily_result['status']}")
        
    except ValueError as e:
        if "GOVERNANCE VIOLATION" in str(e):
            print(f"❌ {e}")
            print("\nFix with: python3 10_data_catalog_manager.py")
            return 1
    except Exception as e:
        print(f"❌ ETL Error: {e}")
        return 1
    
    try:
        print("\n📊 Running Aggregation ETL...")
        agg_result = run_aggregation_with_governance()
        print(f"✅ Completed: {agg_result['status']}")
        
    except ValueError as e:
        if "GOVERNANCE VIOLATION" in str(e):
            print(f"❌ {e}")
            print("\nFix with: python3 10_data_catalog_manager.py")
            return 1
    except Exception as e:
        print(f"❌ ETL Error: {e}")
        return 1
    
    print("\n" + "="*50)
    print("✅ All ETLs completed with governance tracking")
    print("\nCheck tracking with:")
    print("  SELECT * FROM etl_run_history ORDER BY start_time DESC LIMIT 5;")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())