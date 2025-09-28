#!/usr/bin/env python3
"""
TDB Data Catalog Manager
Automated discovery, documentation, and lineage tracking
"""

from supabase import create_client
from datetime import datetime
import json
from typing import Dict, List, Optional, Any
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class DataCatalogManager:
    """Manages data catalog, lineage, and discovery"""
    
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.catalog_cache = {}
        
    def discover_data(self, query: str) -> Dict[str, Any]:
        """
        Intelligent data discovery based on user query
        Returns exact table and query pattern
        """
        query_lower = query.lower()
        
        # Knowledge base of data locations
        discovery_map = {
            'segment': {
                'table': 'segment_data',
                'key_field': 'company_id',
                'note': 'Annual data only, requires company_id not ticker',
                'sample_query': "SELECT * FROM segment_data WHERE company_id = '2a3912e3-9752-4b2b-8a7d-c48232a71bad'"
            },
            'ev_ebitda': {
                'tables': {
                    'daily': 'company_financials_analytics_daily',
                    'weekly': 'company_financials_analytics_weekly',
                    'monthly': 'company_financials_analytics_monthly'
                },
                'key_field': 'ticker',
                'note': 'Use smart router for optimal table selection',
                'sample_query': "SELECT date, ev_ebitda FROM company_financials_analytics_daily WHERE ticker = 'AAPL'"
            },
            'revenue': {
                'tables': {
                    'quarterly': 'mv_financials_simple',
                    'annual': 'company_financials_analytics_annual',
                    'ltm': 'company_financials_analytics_daily'
                },
                'fields': {
                    'quarterly': 'revenue',
                    'annual': 'annual_revenue_usd',
                    'ltm': 'ltm_revenue_pit'
                },
                'note': 'LTM revenue in daily table for point-in-time accuracy'
            },
            'market': {
                'table': 'market_data_daily',
                'fields': ['price_usd', 'volume', 'market_cap_usd'],
                'key_field': 'ticker',
                'note': 'Daily OHLCV data, USD normalized'
            }
        }
        
        # Find best match
        for key, info in discovery_map.items():
            if key in query_lower:
                return {
                    'found': True,
                    'data_info': info,
                    'query': query,
                    'recommendation': self._generate_recommendation(key, info)
                }
        
        return {
            'found': False,
            'query': query,
            'suggestion': 'Check data_catalog table or use broader search terms'
        }
    
    def _generate_recommendation(self, data_type: str, info: Dict) -> str:
        """Generate specific recommendation for data access"""
        if data_type == 'segment':
            return (
                "To get segment data:\n"
                "1. Get company_id from companies table\n"
                "2. Query segment_data with company_id\n"
                f"3. Example: {info['sample_query']}"
            )
        elif data_type == 'ev_ebitda':
            return (
                "For EV/EBITDA data:\n"
                "- Use daily table for <1Y timeframes\n"
                "- Use weekly table for 2-5Y timeframes\n"
                "- Use monthly table for 5Y+ timeframes\n"
                "- Smart router handles this automatically"
            )
        return info.get('note', '')
    
    def update_catalog(self, table_name: str, auto_discover: bool = True) -> Dict:
        """
        Update or create catalog entry for a table
        Auto-discovers schema if requested
        """
        logger.info(f"Updating catalog for {table_name}")
        
        try:
            if auto_discover:
                # Get table schema
                sample = self.supabase.table(table_name).select('*').limit(1).execute()
                if not sample.data:
                    return {'error': f'Table {table_name} is empty or does not exist'}
                
                columns = list(sample.data[0].keys())
                
                # Get row count and date range
                stats = self._get_table_stats(table_name, columns)
                
                # Determine data type and category
                data_info = self._classify_table(table_name, columns)
                
                # Check if entry exists
                existing = self.supabase.table('data_catalog').select('*').eq('table_name', table_name).execute()
                
                catalog_entry = {
                    'table_name': table_name,
                    'data_category': data_info['category'],
                    'data_type': data_info['type'],
                    'granularity': data_info.get('granularity'),
                    'all_columns': columns,
                    'key_metrics': self._extract_key_metrics(columns),
                    'record_count': stats.get('count', 0),
                    'date_range_start': stats.get('min_date'),
                    'date_range_end': stats.get('max_date'),
                    'description': f'Auto-discovered table with {len(columns)} columns',
                    'last_updated': datetime.now().isoformat()
                }
                
                if existing.data:
                    # Update existing
                    result = self.supabase.table('data_catalog').update(catalog_entry).eq('table_name', table_name).execute()
                    return {'status': 'updated', 'table': table_name, 'columns': len(columns)}
                else:
                    # Insert new
                    result = self.supabase.table('data_catalog').insert(catalog_entry).execute()
                    return {'status': 'created', 'table': table_name, 'columns': len(columns)}
                    
        except Exception as e:
            logger.error(f"Error updating catalog for {table_name}: {e}")
            return {'error': str(e)}
    
    def _get_table_stats(self, table_name: str, columns: List[str]) -> Dict:
        """Get statistics for a table"""
        stats = {}
        
        try:
            # Get count
            count_result = self.supabase.table(table_name).select('*', count='exact').execute()
            stats['count'] = count_result.count
            
            # Try to find date columns
            date_cols = [col for col in columns if 'date' in col.lower() or 'time' in col.lower()]
            if date_cols:
                date_col = date_cols[0]
                # Get min/max dates
                sample = self.supabase.table(table_name).select(date_col).order(date_col).limit(1).execute()
                if sample.data:
                    stats['min_date'] = sample.data[0].get(date_col)
                    
                sample = self.supabase.table(table_name).select(date_col).order(date_col, desc=True).limit(1).execute()
                if sample.data:
                    stats['max_date'] = sample.data[0].get(date_col)
                    
        except Exception as e:
            logger.warning(f"Could not get stats for {table_name}: {e}")
            
        return stats
    
    def _classify_table(self, table_name: str, columns: List[str]) -> Dict:
        """Classify table based on name and columns"""
        name_lower = table_name.lower()
        
        # Determine category
        if 'raw' in name_lower or 'mv_' in name_lower:
            category = 'raw'
        elif 'analytics' in name_lower:
            category = 'analytics'
        elif 'aggregat' in name_lower or 'weekly' in name_lower or 'monthly' in name_lower:
            category = 'aggregated'
        else:
            category = 'staged'
        
        # Determine type
        if 'segment' in name_lower:
            data_type = 'segment'
        elif 'market' in name_lower:
            data_type = 'market'
        elif 'financial' in name_lower or 'revenue' in columns or 'ebitda' in columns:
            data_type = 'financial'
        elif any(ratio in columns for ratio in ['pe_ratio', 'ev_ebitda', 'price_to_sales']):
            data_type = 'ratios'
        else:
            data_type = 'reference'
        
        # Determine granularity
        if 'daily' in name_lower:
            granularity = 'daily'
        elif 'weekly' in name_lower:
            granularity = 'weekly'
        elif 'monthly' in name_lower:
            granularity = 'monthly'
        elif 'quarterly' in name_lower:
            granularity = 'quarterly'
        elif 'annual' in name_lower:
            granularity = 'annual'
        else:
            granularity = None
            
        return {
            'category': category,
            'type': data_type,
            'granularity': granularity
        }
    
    def _extract_key_metrics(self, columns: List[str]) -> List[str]:
        """Extract key metrics from column list"""
        key_metrics = []
        important_terms = [
            'revenue', 'ebitda', 'income', 'eps', 'ratio', 'return',
            'price', 'volume', 'segment', 'margin', 'growth'
        ]
        
        for col in columns:
            if any(term in col.lower() for term in important_terms):
                key_metrics.append(col)
                
        return key_metrics[:10]  # Limit to top 10
    
    def track_etl_run(self, pipeline_name: str, status: str, metrics: Dict) -> None:
        """Track ETL pipeline execution"""
        run_record = {
            'pipeline_name': pipeline_name,
            'start_time': metrics.get('start_time', datetime.now().isoformat()),
            'end_time': metrics.get('end_time', datetime.now().isoformat()),
            'status': status,
            'records_processed': metrics.get('records_processed', 0),
            'records_inserted': metrics.get('records_inserted', 0),
            'records_updated': metrics.get('records_updated', 0),
            'records_failed': metrics.get('records_failed', 0),
            'execution_time_seconds': metrics.get('execution_time_seconds', 0),
            'tickers_processed': metrics.get('tickers_processed', []),
            'triggered_by': metrics.get('triggered_by', 'manual')
        }
        
        try:
            self.supabase.table('etl_run_history').insert(run_record).execute()
            logger.info(f"Tracked ETL run for {pipeline_name}: {status}")
        except Exception as e:
            logger.error(f"Failed to track ETL run: {e}")
    
    def validate_lineage(self, pipeline_name: str) -> Dict:
        """Validate data lineage for a pipeline"""
        try:
            lineage = self.supabase.table('data_lineage').select('*').eq('pipeline_name', pipeline_name).order('step_number').execute()
            
            issues = []
            for step in lineage.data:
                # Check source exists
                source_check = self.supabase.table('data_catalog').select('table_name').eq('table_name', step['source_table']).execute()
                if not source_check.data:
                    issues.append(f"Step {step['step_number']}: Source table {step['source_table']} not in catalog")
                
                # Check destination exists
                dest_check = self.supabase.table('data_catalog').select('table_name').eq('table_name', step['destination_table']).execute()
                if not dest_check.data:
                    issues.append(f"Step {step['step_number']}: Destination table {step['destination_table']} not in catalog")
            
            return {
                'pipeline': pipeline_name,
                'valid': len(issues) == 0,
                'issues': issues,
                'steps': len(lineage.data)
            }
            
        except Exception as e:
            return {'error': str(e)}
    
    def get_query_recommendation(self, user_request: str) -> str:
        """
        Get recommended query based on user request
        This is the main entry point for intelligent query routing
        """
        request_lower = user_request.lower()
        
        recommendations = {
            'segment revenue': {
                'query': """
                    SELECT segment_name, revenue, percentage_of_total
                    FROM segment_data 
                    WHERE company_id = '2a3912e3-9752-4b2b-8a7d-c48232a71bad'
                    ORDER BY revenue DESC
                """,
                'note': 'Returns AAPL product segments (iPhone, Services, etc.)'
            },
            'ev/ebitda' : {
                'query': """
                    -- For 1 year or less
                    SELECT date, ev_ebitda 
                    FROM company_financials_analytics_daily 
                    WHERE ticker = 'AAPL' AND date >= CURRENT_DATE - INTERVAL '1 year'
                    
                    -- For 2-5 years use weekly table
                    -- For 5+ years use monthly table
                """,
                'note': 'Adjust table based on timeframe for optimal performance'
            },
            'peer comparison': {
                'query': """
                    SELECT ticker, ev_ebitda, pe_ratio, price_to_sales
                    FROM company_financials_analytics_daily
                    WHERE date = (SELECT MAX(date) FROM company_financials_analytics_daily)
                      AND ticker IN ('AAPL', 'MSFT', 'GOOGL', 'AMZN')
                """,
                'note': 'Compare latest metrics across companies'
            }
        }
        
        for key, info in recommendations.items():
            if key in request_lower:
                return f"Recommended Query:\n{info['query']}\n\nNote: {info['note']}"
        
        return f"No specific recommendation found. Try: {self.discover_data(user_request)}"

def catalog_all_tables():
    """Auto-discover and catalog all tables"""
    manager = DataCatalogManager()
    
    known_tables = [
        'companies', 'market_data', 'mv_financials_simple', 'fx_rates_current',
        'market_data_daily', 'segment_data',
        'company_financials_analytics_daily', 'company_financials_analytics_quarterly',
        'company_financials_analytics_annual', 'company_financials_analytics_weekly',
        'company_financials_analytics_monthly'
    ]
    
    results = []
    for table in known_tables:
        result = manager.update_catalog(table, auto_discover=True)
        results.append(result)
        print(f"Cataloged {table}: {result}")
    
    return results

def main():
    """Demo the catalog manager"""
    manager = DataCatalogManager()
    
    print("🔍 TDB DATA CATALOG MANAGER")
    print("="*50)
    
    # Test discovery
    print("\n📊 Testing Data Discovery:")
    queries = [
        "Where is segment revenue data?",
        "How do I get EV/EBITDA for AAPL?",
        "What table has market prices?"
    ]
    
    for query in queries:
        print(f"\nQuery: {query}")
        result = manager.discover_data(query)
        print(f"Result: {json.dumps(result, indent=2)}")
    
    # Test recommendations
    print("\n💡 Testing Query Recommendations:")
    print(manager.get_query_recommendation("segment revenue"))
    
    # Validate lineage
    print("\n🔄 Testing Lineage Validation:")
    print(manager.validate_lineage("daily_analytics"))
    
    # Catalog all tables
    print("\n📚 Cataloging All Tables:")
    catalog_all_tables()

if __name__ == "__main__":
    main()