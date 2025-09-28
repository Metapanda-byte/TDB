#!/usr/bin/env python3
"""
TDB Company Completeness Dashboard
Shows detailed per-company data scope and completeness scores
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

class CompanyCompletenessDashboard:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_company_completeness_data(self):
        """Get detailed completeness data for each company"""
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker, name, sector').execute()
        
        company_data = []
        
        for company in companies.data:
            ticker = company['ticker']
            company_id = company['id']
            
            # Get raw market data scope
            market_data = self.supabase.table('market_data').select('date, close').eq('company_id', company_id).order('date').execute()
            
            if market_data.data and len(market_data.data) > 0:
                market_start = market_data.data[0]['date']
                market_end = market_data.data[-1]['date']
                market_count = len(market_data.data)
            else:
                market_start = None
                market_end = None
                market_count = 0
            
            # Get daily processed data scope
            daily_data = self.supabase.table('market_data_daily').select('date, close_usd').eq('ticker', ticker).order('date').execute()
            
            if daily_data.data and len(daily_data.data) > 0:
                daily_start = daily_data.data[0]['date']
                daily_end = daily_data.data[-1]['date']
                daily_count = len(daily_data.data)
            else:
                daily_start = None
                daily_end = None
                daily_count = 0
            
            # Get financial statements
            fin_data = self.supabase.table('financial_statements').select('period_end').eq('company_id', company_id).execute()
            fin_count = len(fin_data.data) if fin_data.data else 0
            
            # Get analytics data
            analytics_data = self.supabase.table('company_financials_analytics_daily').select('date').eq('ticker', ticker).execute()
            analytics_count = len(analytics_data.data) if analytics_data.data else 0
            
            # Calculate completeness score (0-10)
            score = 0
            if market_count > 0:
                score += 3  # Has raw market data
            if market_count > 1000:
                score += 2  # Has deep historical data (5+ years)
            if daily_count > 0:
                score += 2  # Has processed daily data
            if fin_count > 0:
                score += 2  # Has financial statements
            if analytics_count > 0:
                score += 1  # Has analytics
            
            # Determine data status
            if analytics_count > 0:
                status = "Complete (10/10)"
                status_color = "🟢"
            elif daily_count > 0:
                status = "Daily Processed"
                status_color = "🟡"
            elif market_count > 0:
                status = "Raw Data Only"
                status_color = "🟠"
            else:
                status = "No Data"
                status_color = "🔴"
            
            company_data.append({
                'Ticker': ticker,
                'Company': company['name'][:30] if company['name'] else ticker,
                'Sector': company['sector'] if company['sector'] else 'Unknown',
                'Status': status_color,
                'Score': score,
                'Raw Records': market_count,
                'Raw Start': market_start,
                'Raw End': market_end,
                'Daily Records': daily_count,
                'Daily Start': daily_start,
                'Daily End': daily_end,
                'Financials': fin_count,
                'Analytics': analytics_count,
                'Full Status': status
            })
        
        return pd.DataFrame(company_data)

    def create_summary_metrics(self, df):
        """Create summary metrics"""
        total_companies = len(df)
        
        # Count by status
        complete_count = len(df[df['Full Status'] == 'Complete (10/10)'])
        daily_count = len(df[df['Full Status'] == 'Daily Processed'])
        raw_count = len(df[df['Full Status'] == 'Raw Data Only'])
        no_data_count = len(df[df['Full Status'] == 'No Data'])
        
        # Average metrics
        avg_score = df['Score'].mean()
        avg_raw_records = df['Raw Records'].mean()
        avg_daily_records = df['Daily Records'].mean()
        
        # Companies with deep data (>1000 raw records)
        deep_data_count = len(df[df['Raw Records'] > 1000])
        
        return {
            'total': total_companies,
            'complete': complete_count,
            'daily': daily_count,
            'raw_only': raw_count,
            'no_data': no_data_count,
            'avg_score': avg_score,
            'avg_raw': avg_raw_records,
            'avg_daily': avg_daily_records,
            'deep_data': deep_data_count
        }

def create_streamlit_app():
    """Create the Streamlit dashboard"""
    st.set_page_config(
        page_title="TDB Company Completeness",
        page_icon="📊",
        layout="wide"
    )
    
    st.title("📊 TDB Company Completeness Dashboard")
    st.markdown("Detailed view of data scope and completeness for each S&P 500 company")
    
    # Initialize dashboard
    dashboard = CompanyCompletenessDashboard()
    
    # Load data
    with st.spinner("Loading company data..."):
        df = dashboard.get_company_completeness_data()
        metrics = dashboard.create_summary_metrics(df)
    
    # Summary metrics row
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Total Companies", metrics['total'])
    with col2:
        st.metric("Avg Score", f"{metrics['avg_score']:.1f}/10")
    with col3:
        st.metric("Complete (10/10)", metrics['complete'])
    with col4:
        st.metric("With Daily Data", metrics['daily'])
    with col5:
        st.metric("Deep History (1000+)", metrics['deep_data'])
    
    # Tabs for different views
    tab1, tab2, tab3, tab4 = st.tabs(["📋 Company List", "📊 Score Distribution", "📈 Data Coverage", "🔍 Detailed View"])
    
    with tab1:
        st.subheader("Company Data Completeness List")
        
        # Filters
        col1, col2, col3 = st.columns(3)
        with col1:
            status_filter = st.selectbox(
                "Filter by Status",
                ["All"] + df['Full Status'].unique().tolist()
            )
        with col2:
            sector_filter = st.selectbox(
                "Filter by Sector",
                ["All"] + sorted(df['Sector'].unique().tolist())
            )
        with col3:
            score_filter = st.slider(
                "Minimum Score",
                0, 10, 0
            )
        
        # Apply filters
        filtered_df = df.copy()
        if status_filter != "All":
            filtered_df = filtered_df[filtered_df['Full Status'] == status_filter]
        if sector_filter != "All":
            filtered_df = filtered_df[filtered_df['Sector'] == sector_filter]
        filtered_df = filtered_df[filtered_df['Score'] >= score_filter]
        
        # Sort by score descending
        filtered_df = filtered_df.sort_values('Score', ascending=False)
        
        # Display columns to show
        display_columns = ['Status', 'Ticker', 'Company', 'Sector', 'Score', 
                          'Raw Records', 'Daily Records', 'Financials', 'Analytics']
        
        st.dataframe(
            filtered_df[display_columns],
            use_container_width=True,
            height=600
        )
        
        # Download button
        csv = filtered_df.to_csv(index=False)
        st.download_button(
            label="📥 Download CSV",
            data=csv,
            file_name=f"tdb_completeness_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv"
        )
    
    with tab2:
        st.subheader("Completeness Score Distribution")
        
        # Score distribution chart
        score_dist = df['Score'].value_counts().sort_index()
        
        fig_scores = go.Figure(data=[
            go.Bar(
                x=score_dist.index,
                y=score_dist.values,
                marker_color=['red' if x < 3 else 'orange' if x < 7 else 'yellow' if x < 10 else 'green' 
                             for x in score_dist.index],
                text=score_dist.values,
                textposition='auto'
            )
        ])
        fig_scores.update_layout(
            title="Distribution of Completeness Scores",
            xaxis_title="Completeness Score (0-10)",
            yaxis_title="Number of Companies",
            xaxis=dict(tickmode='linear', tick0=0, dtick=1)
        )
        st.plotly_chart(fig_scores, use_container_width=True)
        
        # Status distribution pie chart
        status_counts = df['Full Status'].value_counts()
        
        fig_status = px.pie(
            values=status_counts.values,
            names=status_counts.index,
            title="Companies by Processing Status",
            color_discrete_map={
                'Complete (10/10)': 'green',
                'Daily Processed': 'yellow',
                'Raw Data Only': 'orange',
                'No Data': 'red'
            }
        )
        st.plotly_chart(fig_status, use_container_width=True)
    
    with tab3:
        st.subheader("Data Coverage Analysis")
        
        # Raw vs Daily coverage scatter plot
        fig_coverage = px.scatter(
            df,
            x='Raw Records',
            y='Daily Records',
            color='Score',
            size='Score',
            hover_data=['Ticker', 'Company', 'Full Status'],
            title="Raw Data vs Daily Data Coverage",
            color_continuous_scale='RdYlGn',
            range_color=[0, 10]
        )
        fig_coverage.update_layout(
            xaxis_title="Raw Market Data Records",
            yaxis_title="Daily Processed Records",
            xaxis_type="log",
            yaxis_type="log"
        )
        st.plotly_chart(fig_coverage, use_container_width=True)
        
        # Sector analysis
        sector_stats = df.groupby('Sector').agg({
            'Score': 'mean',
            'Ticker': 'count',
            'Raw Records': 'mean',
            'Daily Records': 'mean'
        }).round(1).sort_values('Score', ascending=False)
        
        st.subheader("Completeness by Sector")
        st.dataframe(sector_stats, use_container_width=True)
    
    with tab4:
        st.subheader("Detailed Company View")
        
        # Company selector
        selected_ticker = st.selectbox(
            "Select Company",
            df.sort_values('Ticker')['Ticker'].tolist()
        )
        
        # Get selected company data
        company_info = df[df['Ticker'] == selected_ticker].iloc[0]
        
        # Display detailed info
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### Company Information")
            st.write(f"**Ticker:** {company_info['Ticker']}")
            st.write(f"**Name:** {company_info['Company']}")
            st.write(f"**Sector:** {company_info['Sector']}")
            st.write(f"**Status:** {company_info['Status']} {company_info['Full Status']}")
            st.write(f"**Completeness Score:** {company_info['Score']}/10")
        
        with col2:
            st.markdown("### Data Scope")
            st.write("**Raw Market Data:**")
            st.write(f"  - Records: {company_info['Raw Records']:,}")
            if company_info['Raw Start']:
                st.write(f"  - Period: {company_info['Raw Start']} to {company_info['Raw End']}")
            
            st.write("**Daily Processed Data:**")
            st.write(f"  - Records: {company_info['Daily Records']:,}")
            if company_info['Daily Start']:
                st.write(f"  - Period: {company_info['Daily Start']} to {company_info['Daily End']}")
            
            st.write("**Financial Data:**")
            st.write(f"  - Statements: {company_info['Financials']}")
            st.write(f"  - Analytics Records: {company_info['Analytics']}")
        
        # Progress bar for selected company
        st.markdown("### Completeness Progress")
        progress = company_info['Score'] / 10
        st.progress(progress)
        
        # Recommendations
        st.markdown("### Processing Recommendations")
        if company_info['Score'] == 10:
            st.success("✅ Fully processed - no action needed")
        else:
            if company_info['Raw Records'] == 0:
                st.warning("⚠️ Load raw market data first")
            elif company_info['Daily Records'] == 0:
                st.info("ℹ️ Process raw data to daily format")
            elif company_info['Analytics'] == 0:
                st.info("ℹ️ Run analytics ETL to generate metrics")
            if company_info['Financials'] == 0:
                st.info("ℹ️ Load financial statements")
    
    # Auto-refresh option
    if st.sidebar.checkbox("Auto-refresh (30s)", value=False):
        import time
        time.sleep(30)
        st.rerun()

if __name__ == "__main__":
    create_streamlit_app()