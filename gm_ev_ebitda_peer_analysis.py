#!/usr/bin/env python3
"""
GM EV/EBITDA Peer Analysis
Analyze GM's historical EV/EBITDA against automotive peers over the past 5 years
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime, timedelta
import pandas as pd

class GMPeerAnalysis:
    def __init__(self):
        self.supabase = get_supabase()
        self.peer_tickers = ['GM', 'F', 'TM', 'HMC', 'STLA', 'BMWYY', 'MBGYY', 'VWAGY']
        self.peer_names = {
            'GM': 'General Motors',
            'F': 'Ford Motor',
            'TM': 'Toyota Motor',
            'HMC': 'Honda Motor',
            'STLA': 'Stellantis',
            'BMWYY': 'BMW Group',
            'MBGYY': 'Mercedes-Benz',
            'VWAGY': 'Volkswagen Group'
        }
    
    def get_historical_ev_ebitda(self, ticker, years=5):
        """Get historical EV/EBITDA data for a specific ticker"""
        print(f"📊 Fetching EV/EBITDA data for {ticker} ({self.peer_names.get(ticker, ticker)})...")
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=years * 365)
        
        # Get analytics data
        analytics = self.supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, enterprise_value, ltm_ebitda_pit, price_usd'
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
    
    def analyze_peer_group(self, years=5):
        """Analyze EV/EBITDA for GM and peer group"""
        print("🚗 GM EV/EBITDA PEER ANALYSIS")
        print("=" * 80)
        print(f"Analysis Period: Past {years} years")
        print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Get data for all peers
        peer_data = {}
        for ticker in self.peer_tickers:
            data = self.get_historical_ev_ebitda(ticker, years)
            if data is not None:
                peer_data[ticker] = data
            print()
        
        # Analyze GM specifically
        if 'GM' in peer_data:
            print("🎯 GM DETAILED ANALYSIS")
            print("-" * 50)
            gm_data = peer_data['GM']
            
            # Calculate statistics
            gm_stats = {
                'min_ev_ebitda': gm_data['ev_ebitda'].min(),
                'max_ev_ebitda': gm_data['ev_ebitda'].max(),
                'avg_ev_ebitda': gm_data['ev_ebitda'].mean(),
                'current_ev_ebitda': gm_data['ev_ebitda'].iloc[-1],
                'data_points': len(gm_data)
            }
            
            print(f"📊 EV/EBITDA Statistics:")
            print(f"  Current: {gm_stats['current_ev_ebitda']:.2f}")
            print(f"  Average: {gm_stats['avg_ev_ebitda']:.2f}")
            print(f"  Range: {gm_stats['min_ev_ebitda']:.2f} - {gm_stats['max_ev_ebitda']:.2f}")
            print(f"  Data Points: {gm_stats['data_points']}")
            
            # Show recent trend
            print(f"\n📈 Recent Trend (Last 10 data points):")
            recent_data = gm_data.tail(10)
            for _, row in recent_data.iterrows():
                print(f"  {row['date'].strftime('%Y-%m-%d')}: EV/EBITDA = {row['ev_ebitda']:.2f}, Price = ${row['price_usd']:.2f}")
        
        # Peer comparison
        print(f"\n🔍 PEER GROUP COMPARISON")
        print("-" * 50)
        
        comparison_data = []
        for ticker, data in peer_data.items():
            if len(data) > 0:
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
        
        print(f"{'Ticker':<8} {'Company':<20} {'Current':<10} {'Average':<10} {'Data Pts':<10} {'Date Range':<20}")
        print("-" * 80)
        
        for company in comparison_data:
            print(f"{company['ticker']:<8} {company['name']:<20} {company['current_ev_ebitda']:<10.2f} {company['avg_ev_ebitda']:<10.2f} {company['data_points']:<10} {company['min_date'].strftime('%Y-%m')} to {company['max_date'].strftime('%Y-%m')}")
        
        # GM's position
        if 'GM' in peer_data:
            gm_current = peer_data['GM']['ev_ebitda'].iloc[-1]
            gm_rank = sum(1 for c in comparison_data if c['current_ev_ebitda'] < gm_current) + 1
            total_companies = len(comparison_data)
            
            print(f"\n🎯 GM's Position:")
            print(f"  Current EV/EBITDA: {gm_current:.2f}")
            print(f"  Rank: {gm_rank} out of {total_companies} peers")
            print(f"  Percentile: {((total_companies - gm_rank + 1) / total_companies * 100):.1f}%")
        
        # Industry insights
        print(f"\n📊 INDUSTRY INSIGHTS")
        print("-" * 50)
        
        if comparison_data:
            all_ev_ebitda = [c['current_ev_ebitda'] for c in comparison_data]
            industry_avg = sum(all_ev_ebitda) / len(all_ev_ebitda)
            industry_min = min(all_ev_ebitda)
            industry_max = max(all_ev_ebitda)
            
            print(f"Industry Average EV/EBITDA: {industry_avg:.2f}")
            print(f"Industry Range: {industry_min:.2f} - {industry_max:.2f}")
            
            if 'GM' in peer_data:
                gm_current = peer_data['GM']['ev_ebitda'].iloc[-1]
                vs_industry = ((gm_current - industry_avg) / industry_avg) * 100
                print(f"GM vs Industry: {vs_industry:+.1f}%")
                
                if vs_industry > 0:
                    print(f"  📈 GM trades at a {vs_industry:.1f}% premium to industry average")
                else:
                    print(f"  📉 GM trades at a {abs(vs_industry):.1f}% discount to industry average")
    
    def show_quarterly_trends(self):
        """Show quarterly EV/EBITDA trends for key companies"""
        print(f"\n📅 QUARTERLY TREND ANALYSIS")
        print("-" * 50)
        
        # Focus on major players
        key_tickers = ['GM', 'F', 'TM']
        
        for ticker in key_tickers:
            if ticker in self.peer_data:
                print(f"\n{ticker} ({self.peer_names.get(ticker, ticker)}) Quarterly Trend:")
                
                data = self.peer_data[ticker]
                # Group by quarter
                data['quarter'] = data['date'].dt.to_period('Q')
                quarterly = data.groupby('quarter')['ev_ebitda'].mean().reset_index()
                
                for _, row in quarterly.tail(8).iterrows():  # Last 8 quarters
                    print(f"  {row['quarter']}: {row['ev_ebitda']:.2f}")
    
    def run_analysis(self):
        """Run the complete analysis"""
        try:
            self.analyze_peer_group(years=5)
        except Exception as e:
            print(f"❌ Error during analysis: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    analyzer = GMPeerAnalysis()
    analyzer.run_analysis()








