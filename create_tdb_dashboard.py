#!/usr/bin/env python3
"""
TDB Comprehensive Dashboard
Real-time monitoring and visualization of the complete TDB pipeline
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import json

class TDBDashboard:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_comprehensive_status(self):
        """Get complete database status"""
        status = {
            'timestamp': datetime.now().isoformat(),
            'companies': {},
            'tables': {},
            'completeness': {},
            'pipeline': {}
        }
        
        # Company counts
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        status['companies']['total'] = companies.count
        
        # Table record counts
        tables = [
            'companies', 'market_data', 'market_data_daily', 
            'financial_statements', 'company_financials_analytics_daily'
        ]
        
        for table in tables:
            try:
                count = self.supabase.table(table).select('*', count='exact').execute()
                status['tables'][table] = count.count
            except:
                status['tables'][table] = 0
        
        # Data completeness analysis
        status['completeness'] = self.analyze_completeness()
        
        # Pipeline health
        status['pipeline'] = self.check_pipeline_health()
        
        return status
    
    def analyze_completeness(self):
        """Analyze data completeness across all companies"""
        completeness = {
            'scores': {},
            'coverage': {},
            'gaps': []
        }
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker').execute()
        total_companies = len(companies.data)
        
        # Market data coverage
        market_companies = set()
        try:
            # Paginate through market data
            offset = 0
            while True:
                batch = self.supabase.table('market_data').select('company_id').range(offset, offset + 999).execute()
                if not batch.data:
                    break
                market_companies.update([r['company_id'] for r in batch.data])
                if len(batch.data) < 1000:
                    break
                offset += 1000
        except:
            pass
        
        # Daily market data coverage
        daily_data = self.supabase.table('market_data_daily').select('ticker').execute()
        daily_tickers = set([r['ticker'] for r in daily_data.data])
        
        # Financial data coverage
        fin_data = self.supabase.table('financial_statements').select('company_id').execute()
        fin_companies = set([r['company_id'] for r in fin_data.data])
        
        # Analytics coverage
        analytics_data = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        analytics_tickers = set([r['ticker'] for r in analytics_data.data])
        
        # Calculate coverage percentages
        completeness['coverage'] = {
            'market_data': len(market_companies) / total_companies * 100,
            'daily_data': len(daily_tickers) / total_companies * 100,
            'financials': len(fin_companies) / total_companies * 100,
            'analytics': len(analytics_tickers) / total_companies * 100
        }
        
        # Calculate completeness scores
        score_10 = len(analytics_tickers)  # Complete analytics
        score_9 = len(daily_tickers) - len(analytics_tickers)  # Daily but no analytics
        score_7 = len(market_companies) - len(daily_tickers)  # Market but no daily
        score_5 = len(fin_companies) - len(market_companies)  # Financials but no market
        score_0 = total_companies - max(len(fin_companies), len(market_companies))  # No data
        
        completeness['scores'] = {
            '10_complete': score_10,
            '9_daily': max(0, score_9),
            '7_market': max(0, score_7),
            '5_financial': max(0, score_5),
            '0_none': max(0, score_0)
        }
        
        # Average completeness score
        total_score = (score_10 * 10 + max(0, score_9) * 9 + max(0, score_7) * 7 + max(0, score_5) * 5)
        completeness['average_score'] = total_score / total_companies if total_companies > 0 else 0
        
        return completeness
    
    def check_pipeline_health(self):
        """Check pipeline health and recent activity"""
        health = {
            'status': 'healthy',
            'last_updated': {},
            'issues': [],
            'metrics': {}
        }
        
        # Check last update times for each table
        tables_with_timestamps = ['companies', 'market_data', 'financial_statements']
        
        for table in tables_with_timestamps:
            try:
                # Get most recent record
                recent = self.supabase.table(table).select('created_at').order('created_at', desc=True).limit(1).execute()
                if recent.data:
                    health['last_updated'][table] = recent.data[0]['created_at']
            except:
                health['issues'].append(f"Cannot access {table} timestamps")
        
        # Data quality checks
        try:
            # Check for companies without market data
            companies_total = self.supabase.table('companies').select('*', count='exact').execute().count
            market_count = len(set([r['company_id'] for r in self.supabase.table('market_data').select('company_id').limit(1000).execute().data]))
            
            if market_count < companies_total * 0.95:  # Less than 95% coverage
                health['issues'].append(f"Market data coverage low: {market_count}/{companies_total}")
                health['status'] = 'warning'
        except:
            health['issues'].append("Cannot check market data coverage")
            health['status'] = 'error'
        
        return health
    
    def get_schema_info(self):
        """Get database schema information"""
        schema = {
            'tables': {},
            'relationships': [],
            'indexes': []
        }
        
        # Get sample data from each table to understand schemas
        tables = ['companies', 'market_data', 'market_data_daily', 'financial_statements']
        
        for table in tables:
            try:
                sample = self.supabase.table(table).select('*').limit(1).execute()
                if sample.data:
                    schema['tables'][table] = {
                        'columns': list(sample.data[0].keys()),
                        'sample_record': sample.data[0]
                    }
            except:
                schema['tables'][table] = {'error': 'Cannot access table'}
        
        # Define known relationships
        schema['relationships'] = [
            {'from': 'market_data', 'to': 'companies', 'key': 'company_id'},
            {'from': 'financial_statements', 'to': 'companies', 'key': 'company_id'},
            {'from': 'market_data_daily', 'to': 'companies', 'key': 'ticker'},
            {'from': 'company_financials_analytics_daily', 'to': 'companies', 'key': 'ticker'}
        ]
        
        return schema
    
    def create_visualizations(self, status):
        """Create comprehensive visualizations"""
        figs = {}
        
        # 1. Completeness Score Distribution
        scores = status['completeness']['scores']
        fig_completeness = go.Figure(data=[
            go.Bar(
                x=['Score 10\n(Complete)', 'Score 9\n(Daily)', 'Score 7\n(Market)', 'Score 5\n(Financial)', 'Score 0\n(None)'],
                y=[scores['10_complete'], scores['9_daily'], scores['7_market'], scores['5_financial'], scores['0_none']],
                marker_color=['green', 'lightgreen', 'orange', 'yellow', 'red']
            )
        ])
        fig_completeness.update_layout(
            title=f"Data Completeness Distribution (Avg Score: {status['completeness']['average_score']:.2f}/10)",
            xaxis_title="Completeness Level",
            yaxis_title="Number of Companies"
        )
        figs['completeness'] = fig_completeness
        
        # 2. Coverage Percentages
        coverage = status['completeness']['coverage']
        fig_coverage = go.Figure(data=[
            go.Bar(
                x=['Market Data', 'Daily Data', 'Financials', 'Analytics'],
                y=[coverage['market_data'], coverage['daily_data'], coverage['financials'], coverage['analytics']],
                marker_color=['blue', 'lightblue', 'purple', 'green']
            )
        ])
        fig_coverage.update_layout(
            title="Data Coverage Across S&P 500 Companies",
            xaxis_title="Data Type",
            yaxis_title="Coverage Percentage",
            yaxis=dict(range=[0, 100])
        )
        figs['coverage'] = fig_coverage
        
        # 3. Table Record Counts
        tables = status['tables']
        fig_tables = go.Figure(data=[
            go.Bar(
                x=list(tables.keys()),
                y=list(tables.values()),
                marker_color='lightcoral'
            )
        ])
        fig_tables.update_layout(
            title="Database Table Record Counts",
            xaxis_title="Tables",
            yaxis_title="Number of Records"
        )
        figs['tables'] = fig_tables
        
        return figs
    
    def generate_report(self):
        """Generate comprehensive status report"""
        status = self.get_comprehensive_status()
        schema = self.get_schema_info()
        
        report = {
            'generated_at': datetime.now().isoformat(),
            'summary': {
                'total_companies': status['companies']['total'],
                'total_records': sum(status['tables'].values()),
                'average_completeness': status['completeness']['average_score'],
                'pipeline_status': status['pipeline']['status']
            },
            'detailed_status': status,
            'schema_info': schema
        }
        
        return report

def create_streamlit_dashboard():
    """Create Streamlit dashboard"""
    st.set_page_config(
        page_title="TDB Pipeline Dashboard",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📊 TDB Pipeline Dashboard")
    st.markdown("Real-time monitoring of the complete S&P 500 database pipeline")
    
    # Initialize dashboard
    dashboard = TDBDashboard()
    
    # Sidebar controls
    st.sidebar.header("Controls")
    auto_refresh = st.sidebar.checkbox("Auto-refresh (30s)", value=False)
    if st.sidebar.button("Refresh Now"):
        st.rerun()
    
    # Main content
    with st.spinner("Loading dashboard data..."):
        status = dashboard.get_comprehensive_status()
        schema = dashboard.get_schema_info()
        figs = dashboard.create_visualizations(status)
    
    # Key metrics row
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Companies", status['companies']['total'], delta="Target: 500")
    with col2:
        st.metric("Avg Completeness", f"{status['completeness']['average_score']:.2f}/10")
    with col3:
        st.metric("Total Records", f"{sum(status['tables'].values()):,}")
    with col4:
        st.metric("Pipeline Status", status['pipeline']['status'].upper())
    
    # Visualizations
    st.plotly_chart(figs['completeness'], use_container_width=True)
    
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(figs['coverage'], use_container_width=True)
    with col2:
        st.plotly_chart(figs['tables'], use_container_width=True)
    
    # Detailed tables
    st.header("📋 Detailed Information")
    
    tab1, tab2, tab3 = st.tabs(["Coverage Details", "Schema Info", "Pipeline Health"])
    
    with tab1:
        coverage_df = pd.DataFrame([
            {"Data Type": k.replace('_', ' ').title(), "Coverage %": f"{v:.1f}%"}
            for k, v in status['completeness']['coverage'].items()
        ])
        st.dataframe(coverage_df, use_container_width=True)
    
    with tab2:
        for table_name, table_info in schema['tables'].items():
            st.subheader(f"Table: {table_name}")
            if 'columns' in table_info:
                st.write(f"Columns ({len(table_info['columns'])}): {', '.join(table_info['columns'])}")
            else:
                st.error(table_info.get('error', 'Unknown error'))
    
    with tab3:
        st.write("Pipeline Status:", status['pipeline']['status'])
        if status['pipeline']['issues']:
            st.warning("Issues Found:")
            for issue in status['pipeline']['issues']:
                st.write(f"- {issue}")
        else:
            st.success("No issues detected")
    
    # Auto-refresh
    if auto_refresh:
        time.sleep(30)
        st.rerun()

if __name__ == "__main__":
    # Check if running in Streamlit
    try:
        import streamlit as st
        create_streamlit_dashboard()
    except:
        # Command line usage
        dashboard = TDBDashboard()
        report = dashboard.generate_report()
        print(json.dumps(report, indent=2))