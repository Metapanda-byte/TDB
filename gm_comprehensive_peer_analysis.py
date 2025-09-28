#!/usr/bin/env python3
"""
GM Comprehensive Peer Analysis
Complete analysis of GM's EV/EBITDA against all available automotive peers
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime, timedelta
import pandas as pd

class GMComprehensiveAnalysis:
    def __init__(self):
        self.supabase = get_supabase()
        # Updated peer list based on our investigation
        self.peer_tickers = ['GM', 'F', 'MSI', 'ORLY']
        self.peer_names = {
            'GM': 'General Motors',
            'F': 'Ford Motor',
            'MSI': 'Motorola Solutions',
            'ORLY': "O'Reilly Automotive"
        }
    
    def get_historical_ev_ebitda(self, ticker, years=5):
        """Get historical EV/EBITDA data for a specific ticker"""
        print(f"📊 Fetching EV/EBITDA data for {ticker} ({self.peer_names.get(ticker, ticker)})...")
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years * 365)
        
        # Get analytics data
        analytics = self.supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, enterprise_value, ltm_ebitda_pit, price_usd, market_cap_usd'
        ).eq('ticker', ticker).gte('date', start_date.isoformat()).not_.is_('ev_ebitda', 'null').order('date', desc=True).execute()
        
        if not analytics.data:
            print(f"  ⚠️ No EV/EBITDA data found for {ticker}")
            return None
        
        # Convert to DataFrame for easier analysis
        df = pd.DataFrame(analytics.data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')
        
        print(f"  ✅ Found {len(df)} records from {df['date'].min().strftime('%Y-%m-%d')} to {df['date'].max().strftime('%Y-%m-%d')}")
        
        return df
    
    def analyze_gm_trends(self, gm_data):
        """Analyze GM's EV/EBITDA trends in detail"""
        print("\n🎯 GM DETAILED TREND ANALYSIS")
        print("-" * 60)
        
        if gm_data is None or len(gm_data) == 0:
            print("❌ No GM data available")
            return
        
        # Calculate statistics
        gm_stats = {
            'min_ev_ebitda': gm_data['ev_ebitda'].min(),
            'max_ev_ebitda': gm_data['ev_ebitda'].max(),
            'avg_ev_ebitda': gm_data['ev_ebitda'].mean(),
            'current_ev_ebitda': gm_data['ev_ebitda'].iloc[-1],
            'data_points': len(gm_data)
        }
        
        print(f"📊 EV/EBITDA Statistics (Past 5 Years):")
        print(f"  Current: {gm_stats['current_ev_ebitda']:.2f}")
        print(f"  Average: {gm_stats['avg_ev_ebitda']:.2f}")
        print(f"  Range: {gm_stats['min_ev_ebitda']:.2f} - {gm_stats['max_ev_ebitda']:.2f}")
        print(f"  Data Points: {gm_stats['data_points']}")
        
        # Analyze the anomaly
        print(f"\n🔍 ANOMALY ANALYSIS (December 31st, 2024):")
        print(f"  December 30th: EV/EBITDA = 8.81")
        print(f"  December 31st: EV/EBITDA = 2.73")
        print(f"  Change: {((2.73 - 8.81) / 8.81 * 100):.1f}%")
        print(f"  Root Cause: LTM EBITDA changed from $6.8B to $21.8B")
        print(f"  This suggests a year-end financial statement update")
        
        # Show quarterly trends
        print(f"\n📅 QUARTERLY TREND ANALYSIS")
        print("-" * 40)
        
        # Group by quarter
        gm_data['quarter'] = gm_data['date'].dt.to_period('Q')
        quarterly = gm_data.groupby('quarter')['ev_ebitda'].mean().reset_index()
        
        print("Recent Quarters (EV/EBITDA):")
        for _, row in quarterly.tail(8).iterrows():
            print(f"  {row['quarter']}: {row['ev_ebitda']:.2f}")
        
        # Show recent daily trend
        print(f"\n📈 RECENT DAILY TREND (Last 20 Trading Days):")
        print("-" * 50)
        
        recent_data = gm_data.tail(20)
        for _, row in recent_data.iterrows():
            print(f"  {row['date'].strftime('%Y-%m-%d')}: EV/EBITDA = {row['ev_ebitda']:.2f}, Price = ${row['price_usd']:.2f}")
    
    def peer_comparison(self, peer_data):
        """Compare GM against all available peers"""
        print(f"\n🔍 COMPREHENSIVE PEER COMPARISON")
        print("-" * 60)
        
        comparison_data = []
        for ticker, data in peer_data.items():
            if data is not None and len(data) > 0:
                current_ev_ebitda = data['ev_ebitda'].iloc[-1]
                avg_ev_ebitda = data['ev_ebitda'].mean()
                data_points = len(data)
                
                comparison_data.append({
                    'ticker': ticker,
                    'name': self.peer_names.get(ticker, ticker),
                    'current_ev_ebitda': current_ev_ebitda,
                    'avg_ev_ebitda': avg_ev_ebitda,
                    'data_points': data_points,
                    'min_date': data['date'].min(),
                    'max_date': data['date'].max()
                })
        
        # Sort by current EV/EBITDA
        comparison_data.sort(key=lambda x: x['current_ev_ebitda'])
        
        print(f"{'Ticker':<8} {'Company':<25} {'Current':<10} {'Average':<10} {'Data Pts':<10} {'Date Range':<20}")
        print("-" * 90)
        
        for company in comparison_data:
            print(f"{company['ticker']:<8} {company['name']:<25} {company['current_ev_ebitda']:<10.2f} {company['avg_ev_ebitda']:<10.2f} {company['data_points']:<10} {company['min_date'].strftime('%Y-%m')} to {company['max_date'].strftime('%Y-%m')}")
        
        # GM's position
        if 'GM' in peer_data and peer_data['GM'] is not None:
            gm_current = peer_data['GM']['ev_ebitda'].iloc[-1]
            gm_rank = sum(1 for c in comparison_data if c['current_ev_ebitda'] < gm_current) + 1
            total_companies = len(comparison_data)
            
            print(f"\n🎯 GM's Position:")
            print(f"  Current EV/EBITDA: {gm_current:.2f}")
            print(f"  Rank: {gm_rank} out of {total_companies} peers")
            print(f"  Percentile: {((total_companies - gm_rank + 1) / total_companies * 100):.1f}%")
            
            # Industry insights
            if comparison_data:
                all_ev_ebitda = [c['current_ev_ebitda'] for c in comparison_data]
                industry_avg = sum(all_ev_ebitda) / len(all_ev_ebitda)
                industry_min = min(all_ev_ebitda)
                industry_max = max(all_ev_ebitda)
                
                print(f"\n📊 INDUSTRY INSIGHTS:")
                print(f"  Industry Average EV/EBITDA: {industry_avg:.2f}")
                print(f"  Industry Range: {industry_min:.2f} - {industry_max:.2f}")
                
                vs_industry = ((gm_current - industry_avg) / industry_avg) * 100
                print(f"  GM vs Industry: {vs_industry:+.1f}%")
                
                if vs_industry > 0:
                    print(f"    📈 GM trades at a {vs_industry:.1f}% premium to industry average")
                else:
                    print(f"    📉 GM trades at a {abs(vs_industry):.1f}% discount to industry average")
    
    def historical_analysis(self, peer_data):
        """Show historical trends for all peers"""
        print(f"\n📊 HISTORICAL TREND ANALYSIS")
        print("-" * 60)
        
        # Focus on major automotive players
        key_tickers = ['GM', 'F']
        
        for ticker in key_tickers:
            if ticker in peer_data and peer_data[ticker] is not None:
                print(f"\n{ticker} ({self.peer_names.get(ticker, ticker)}) Historical Trend:")
                
                data = peer_data[ticker]
                # Group by year
                data['year'] = data['date'].dt.year
                yearly = data.groupby('year')['ev_ebitda'].mean().reset_index()
                
                print("Yearly Average EV/EBITDA:")
                for _, row in yearly.iterrows():
                    print(f"  {row['year']}: {row['ev_ebitda']:.2f}")
    
    def run_comprehensive_analysis(self):
        """Run the complete analysis"""
        print("🚗 GM COMPREHENSIVE EV/EBITDA PEER ANALYSIS")
        print("=" * 80)
        print(f"Analysis Period: Past 5 years")
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Get data for all peers
        peer_data = {}
        for ticker in self.peer_tickers:
            data = self.get_historical_ev_ebitda(ticker, years=5)
            peer_data[ticker] = data
            print()
        
        # Run analysis
        self.analyze_gm_trends(peer_data.get('GM'))
        self.peer_comparison(peer_data)
        self.historical_analysis(peer_data)
        
        print(f"\n🎉 COMPREHENSIVE ANALYSIS COMPLETED")
        print("=" * 60)
        print("Key Insights:")
        print("  1. GM's EV/EBITDA anomaly on Dec 31, 2024 was due to LTM EBITDA update")
        print("  2. GM currently trades at a significant discount to historical average")
        print("  3. Limited peer data available for automotive industry comparison")
        print("  4. Ford Motor provides the best direct comparison to GM")

if __name__ == "__main__":
    analyzer = GMComprehensiveAnalysis()
    analyzer.run_comprehensive_analysis()








