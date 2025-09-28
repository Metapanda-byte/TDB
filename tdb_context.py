#!/usr/bin/env python3
"""
TDB Universal Context Loader
Works in ANY environment (Claude, Cursor, VS Code, Terminal)
Import this at the start of any Python script to get governance context
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, Optional

# Add TDB to path
TDB_PATH = Path(__file__).parent
sys.path.append(str(TDB_PATH))

class TDBContext:
    """Universal context for TDB operations"""
    
    def __init__(self, auto_init: bool = True):
        self.tdb_path = TDB_PATH
        self.config = self._load_config()
        self.catalog = None
        self.session_context = None
        
        if auto_init:
            self.initialize()
    
    def _load_config(self) -> Dict:
        """Load governance configuration"""
        config = {}
        
        # Load from .env.governance
        env_file = self.tdb_path / '.env.governance'
        if env_file.exists():
            with open(env_file) as f:
                for line in f:
                    if '=' in line and not line.startswith('#'):
                        key, value = line.strip().split('=', 1)
                        config[key] = value
        
        # Set as environment variables
        for key, value in config.items():
            os.environ[key] = value
        
        return config
    
    def initialize(self) -> Dict:
        """Initialize context for any environment"""
        print("🚀 TDB Context Initialization")
        print("="*50)
        
        # Check environment
        environment = self._detect_environment()
        print(f"Environment: {environment}")
        
        # Load session context if exists
        session_file = self.tdb_path / '.current_session.json'
        if session_file.exists():
            with open(session_file) as f:
                self.session_context = json.load(f)
                session_age = (datetime.now() - datetime.fromisoformat(self.session_context['session_start'])).total_seconds() / 3600
                print(f"Previous session: {session_age:.1f} hours ago")
        
        # Quick catalog check
        catalog_status = self._check_catalog_status()
        print(f"Catalog status: {catalog_status}")
        
        # Load critical info
        critical = {
            'aapl_company_id': self.config.get('AAPL_COMPANY_ID'),
            'segment_table': self.config.get('SEGMENT_DATA_TABLE'),
            'supabase_url': self.config.get('SUPABASE_URL'),
            'tables': {
                'daily': self.config.get('TABLE_DAILY'),
                'weekly': self.config.get('TABLE_WEEKLY'),
                'monthly': self.config.get('TABLE_MONTHLY'),
                'segment': self.config.get('TABLE_SEGMENT')
            }
        }
        
        print("\n📍 Critical Information Loaded:")
        print(f"  AAPL ID: {critical['aapl_company_id']}")
        print(f"  Segment table: {critical['segment_table']}")
        
        # Check for governance issues
        issues = self._check_governance_issues()
        if issues:
            print("\n⚠️ Governance Issues:")
            for issue in issues:
                print(f"  - {issue}")
        else:
            print("\n✅ Governance checks passed")
        
        print("="*50)
        
        return {
            'environment': environment,
            'config': self.config,
            'critical': critical,
            'issues': issues,
            'catalog_status': catalog_status
        }
    
    def _detect_environment(self) -> str:
        """Detect which environment we're running in"""
        if 'CLAUDE_SESSION' in os.environ:
            return 'Claude'
        elif 'CURSOR_VERSION' in os.environ or 'CURSOR' in str(os.environ.get('TERM_PROGRAM', '')):
            return 'Cursor'
        elif 'VSCODE_PID' in os.environ:
            return 'VS Code'
        elif 'JUPYTER_RUNTIME_DIR' in os.environ:
            return 'Jupyter'
        else:
            return 'Terminal/Unknown'
    
    def _check_catalog_status(self) -> str:
        """Quick catalog freshness check"""
        try:
            from supabase import create_client
            
            supabase = create_client(
                self.config.get('SUPABASE_URL'),
                self.config.get('SUPABASE_KEY')
            )
            
            # Check catalog age
            catalog = supabase.table('data_catalog').select('last_updated').limit(1).execute()
            if catalog.data:
                last_update = datetime.fromisoformat(catalog.data[0]['last_updated'].replace('T', ' '))
                days_old = (datetime.now() - last_update).days
                
                if days_old > 7:
                    return f"⚠️ Stale ({days_old} days)"
                else:
                    return f"✅ Current ({days_old} days)"
            else:
                return "❌ Empty"
                
        except Exception as e:
            return f"❌ Error: {str(e)[:30]}"
    
    def _check_governance_issues(self) -> list:
        """Check for common governance issues"""
        issues = []
        
        # Check CLAUDE.md age
        claude_md = self.tdb_path / 'CLAUDE.md'
        if claude_md.exists():
            age_days = (datetime.now() - datetime.fromtimestamp(claude_md.stat().st_mtime)).days
            if age_days > 14:
                issues.append(f"CLAUDE.md is {age_days} days old")
        else:
            issues.append("CLAUDE.md not found")
        
        # Check if catalog manager exists
        if not (self.tdb_path / '10_data_catalog_manager.py').exists():
            issues.append("Catalog manager script missing")
        
        return issues
    
    def get_supabase_client(self):
        """Get configured Supabase client"""
        from supabase import create_client
        return create_client(
            self.config.get('SUPABASE_URL'),
            self.config.get('SUPABASE_KEY')
        )
    
    def discover_data(self, query: str) -> Dict:
        """Discover where data lives"""
        try:
            from data_catalog_manager import DataCatalogManager
            manager = DataCatalogManager()
            return manager.discover_data(query)
        except ImportError:
            # Fallback if catalog manager not available
            query_lower = query.lower()
            if 'segment' in query_lower:
                return {
                    'found': True,
                    'table': 'segment_data',
                    'note': 'Requires company_id not ticker',
                    'sample_query': f"SELECT * FROM segment_data WHERE company_id = '{self.config.get('AAPL_COMPANY_ID')}'"
                }
            elif 'ev_ebitda' in query_lower or 'ebitda' in query_lower:
                return {
                    'found': True,
                    'tables': {
                        'daily': 'company_financials_analytics_daily',
                        'weekly': 'company_financials_analytics_weekly', 
                        'monthly': 'company_financials_analytics_monthly'
                    },
                    'note': 'Use daily for <1Y, weekly for 2-5Y, monthly for 5Y+'
                }
            else:
                return {'found': False, 'suggestion': 'Check data_catalog table'}
    
    def require_catalog(self, table_name: str):
        """Decorator to require catalog entry"""
        from data_governance_enforcer import GovernanceEnforcer
        enforcer = GovernanceEnforcer()
        return enforcer.require_catalog_entry(table_name)
    
    def track_etl(self, pipeline_name: str):
        """Decorator to track ETL runs"""
        from data_governance_enforcer import GovernanceEnforcer
        enforcer = GovernanceEnforcer()
        return enforcer.track_etl_run(pipeline_name)


# Global context instance
_context: Optional[TDBContext] = None

def get_context(auto_init: bool = True) -> TDBContext:
    """Get or create global TDB context"""
    global _context
    if _context is None:
        _context = TDBContext(auto_init=auto_init)
    return _context


# Convenience functions
def get_aapl_id() -> str:
    """Get AAPL company ID"""
    return get_context().config.get('AAPL_COMPANY_ID')

def get_segment_table() -> str:
    """Get segment data table name"""
    return get_context().config.get('SEGMENT_DATA_TABLE')

def get_supabase():
    """Get configured Supabase client"""
    return get_context().get_supabase_client()

def discover(query: str) -> Dict:
    """Discover where data lives"""
    return get_context().discover_data(query)


# Auto-initialize when imported
if __name__ != "__main__":
    # Only auto-init when imported, not when run directly
    try:
        get_context(auto_init=True)
    except Exception as e:
        print(f"⚠️ TDB context initialization failed: {e}")
        print("Continue without governance context")


# For testing
if __name__ == "__main__":
    print("\n🧪 Testing TDB Context")
    print("="*50)
    
    ctx = get_context()
    
    print("\n📊 Testing Discovery:")
    result = discover("segment revenue")
    print(f"Found: {result.get('found', False)}")
    
    print("\n🔑 Testing Convenience Functions:")
    print(f"AAPL ID: {get_aapl_id()}")
    print(f"Segment Table: {get_segment_table()}")
    
    print("\n✅ Context system working!")