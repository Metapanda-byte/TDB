#!/usr/bin/env python3
"""
TDB Session Initializer
Run this at the start of every Claude session to ensure governance
"""

import os
import sys
from datetime import datetime, timedelta
from supabase import create_client
import json

# Add TDB to path
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

def initialize_session():
    """Initialize a new Claude session with governance checks"""
    
    print("🚀 TDB SESSION INITIALIZATION")
    print("="*60)
    print(f"Session started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    # 1. Check catalog freshness
    print("\n📊 Checking Data Catalog...")
    catalog_check = supabase.table('data_catalog').select('table_name, last_updated, record_count').execute()
    
    stale_tables = []
    for table in catalog_check.data:
        if table['last_updated']:
            last_update = datetime.fromisoformat(table['last_updated'].replace('T', ' '))
            days_old = (datetime.now() - last_update).days
            if days_old > 7:
                stale_tables.append((table['table_name'], days_old))
    
    if stale_tables:
        print(f"⚠️ {len(stale_tables)} tables have stale catalog entries:")
        for table, days in stale_tables[:3]:  # Show first 3
            print(f"   - {table}: {days} days old")
        print("\n   📌 TODO: Run 'python3 10_data_catalog_manager.py' to update")
    else:
        print("✅ Catalog is up to date")
    
    # 2. Check recent ETL runs
    print("\n🔄 Checking Recent ETL Runs...")
    last_week = (datetime.now() - timedelta(days=7)).isoformat()
    recent_runs = supabase.table('etl_run_history').select('pipeline_name, start_time, status').gte('start_time', last_week).order('start_time', desc=True).limit(5).execute()
    
    if recent_runs.data:
        print(f"Recent ETL runs (past week):")
        for run in recent_runs.data[:3]:
            status_icon = "✅" if run['status'] == 'success' else "❌"
            print(f"   {status_icon} {run['pipeline_name']}: {run['start_time'][:10]}")
    else:
        print("⚠️ No ETL runs in past week")
        print("   📌 TODO: Check if ETLs need to be run")
    
    # 3. Load critical information
    print("\n🔑 Loading Critical Information...")
    
    # Get AAPL company_id
    aapl = supabase.table('companies').select('id').eq('ticker', 'AAPL').execute()
    aapl_id = aapl.data[0]['id'] if aapl.data else 'Not found'
    
    # Get segment data location
    segment_info = supabase.table('data_catalog').select('table_name, record_count').eq('data_type', 'segment').execute()
    segment_table = segment_info.data[0]['table_name'] if segment_info.data else 'Not found'
    
    # Get table counts
    table_counts = {}
    for table in ['company_financials_analytics_daily', 'company_financials_analytics_weekly', 'segment_data']:
        try:
            count = supabase.table(table).select('*', count='exact').execute()
            table_counts[table] = count.count
        except:
            table_counts[table] = 0
    
    critical_info = {
        'aapl_company_id': aapl_id,
        'segment_data_table': segment_table,
        'daily_records': table_counts.get('company_financials_analytics_daily', 0),
        'weekly_records': table_counts.get('company_financials_analytics_weekly', 0),
        'segment_records': table_counts.get('segment_data', 0)
    }
    
    print("   Key Database Info:")
    print(f"   • AAPL company_id: {critical_info['aapl_company_id']}")
    print(f"   • Segment data in: {critical_info['segment_data_table']}")
    print(f"   • Daily records: {critical_info['daily_records']:,}")
    print(f"   • Weekly records: {critical_info['weekly_records']:,}")
    
    # 4. Check CLAUDE.md freshness
    print("\n📚 Checking Documentation...")
    claude_path = '/Users/gabrielblehaut/Desktop/TDB/CLAUDE.md'
    if os.path.exists(claude_path):
        mod_time = datetime.fromtimestamp(os.path.getmtime(claude_path))
        days_old = (datetime.now() - mod_time).days
        if days_old > 14:
            print(f"⚠️ CLAUDE.md is {days_old} days old - consider updating")
        else:
            print(f"✅ CLAUDE.md last updated {days_old} days ago")
    else:
        print("❌ CLAUDE.md not found!")
    
    # 5. Create session context file
    context = {
        'session_start': datetime.now().isoformat(),
        'catalog_status': 'stale' if stale_tables else 'current',
        'stale_tables': [t[0] for t in stale_tables],
        'critical_info': critical_info,
        'recommendations': []
    }
    
    # Add recommendations
    if stale_tables:
        context['recommendations'].append("Run: python3 10_data_catalog_manager.py")
    
    if not recent_runs.data:
        context['recommendations'].append("Check ETL schedules")
    
    # Save context
    with open('/Users/gabrielblehaut/Desktop/TDB/.current_session.json', 'w') as f:
        json.dump(context, f, indent=2)
    
    print("\n" + "="*60)
    print("✅ SESSION INITIALIZED")
    
    if context['recommendations']:
        print("\n📌 Recommended Actions:")
        for rec in context['recommendations']:
            print(f"   • {rec}")
    
    print("\n💡 Governance Rules Active:")
    print("   • Catalog updates required for new tables")
    print("   • ETL runs tracked automatically")
    print("   • CLAUDE.md should be kept current")
    
    return context

def check_governance_compliance():
    """Quick compliance check"""
    from data_governance_enforcer import GovernanceEnforcer
    
    enforcer = GovernanceEnforcer()
    maintenance = enforcer.enforce_weekly_maintenance()
    
    if not maintenance['compliant']:
        print("\n⚠️ GOVERNANCE ISSUES DETECTED:")
        for issue in maintenance['issues']:
            print(f"   • {issue}")
        return False
    
    print("\n✅ All governance checks passed")
    return True

if __name__ == "__main__":
    # Run initialization
    context = initialize_session()
    
    # Check governance
    compliant = check_governance_compliance()
    
    # Return status
    sys.exit(0 if compliant else 1)