#!/usr/bin/env python3
"""
Test META EV/EBITDA Rolling 5-Year Analysis
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime, timedelta
import numpy as np

def analyze_meta_ev_ebitda():
    supabase = get_supabase()
    
    # Get META's EV/EBITDA for the past 5 years
    five_years_ago = (datetime.now() - timedelta(days=5*365)).strftime('%Y-%m-%d')
    print(f'📊 META Rolling EV/EBITDA Analysis - Past 5 Years')
    print(f'Fetching data from {five_years_ago} to present...')
    print('='*60)
    
    # Get all META data for the past 5 years
    offset = 0
    all_data = []
    
    while True:
        batch = supabase.table('company_financials_analytics_daily').select(
            'date, ev_ebitda, price_usd, market_cap_usd, enterprise_value, ltm_ebitda_pit'
        ).eq('ticker', 'META').gte('date', five_years_ago).range(offset, offset + 999).order('date').execute()
        
        if not batch.data:
            break
        
        all_data.extend(batch.data)
        
        if len(batch.data) < 1000:
            break
        
        offset += 1000
    
    if all_data:
        df = pd.DataFrame(all_data)
        df['date'] = pd.to_datetime(df['date'])
        
        # Filter out null EV/EBITDA values
        ev_ebitda_data = df.dropna(subset=['ev_ebitda'])
        
        print(f'✅ Found {len(ev_ebitda_data)} trading days with EV/EBITDA data')
        print(f'📅 Date range: {ev_ebitda_data["date"].min().strftime("%Y-%m-%d")} to {ev_ebitda_data["date"].max().strftime("%Y-%m-%d")}')
        print()
        
        if len(ev_ebitda_data) > 0:
            # Key statistics
            current_ev_ebitda = ev_ebitda_data.iloc[-1]['ev_ebitda']
            avg_ev_ebitda = ev_ebitda_data['ev_ebitda'].mean()
            max_ev_ebitda = ev_ebitda_data['ev_ebitda'].max()
            min_ev_ebitda = ev_ebitda_data['ev_ebitda'].min()
            
            print('📈 KEY METRICS:')
            print(f'   Current EV/EBITDA:    {current_ev_ebitda:.1f}x')
            print(f'   5-Year Average:       {avg_ev_ebitda:.1f}x')
            print(f'   5-Year High:          {max_ev_ebitda:.1f}x')
            print(f'   5-Year Low:           {min_ev_ebitda:.1f}x')
            print(f'   Volatility (StdDev):  {ev_ebitda_data["ev_ebitda"].std():.1f}x')
            
            # Find high and low dates
            high_date = ev_ebitda_data[ev_ebitda_data['ev_ebitda'] == max_ev_ebitda]['date'].iloc[0]
            low_date = ev_ebitda_data[ev_ebitda_data['ev_ebitda'] == min_ev_ebitda]['date'].iloc[0]
            print(f'   Peak occurred on:     {high_date.strftime("%Y-%m-%d")}')
            print(f'   Trough occurred on:   {low_date.strftime("%Y-%m-%d")}')
            print()
            
            # Annual averages for trend analysis
            df['year'] = df['date'].dt.year
            
            print('📅 ANNUAL TREND:')
            for year in range(2020, 2025):
                year_data = df[df['year'] == year]['ev_ebitda'].dropna()
                if len(year_data) > 0:
                    print(f'   {year}: {year_data.mean():.1f}x (Range: {year_data.min():.1f}x - {year_data.max():.1f}x)')
            print()
            
            # Recent trend
            recent_data = ev_ebitda_data[ev_ebitda_data['date'] >= (datetime.now() - timedelta(days=365))]
            if len(recent_data) > 0:
                print('📊 RECENT QUARTERLY TREND:')
                # Group by quarter for cleaner display
                recent_data = recent_data.copy()
                recent_data['quarter'] = recent_data['date'].dt.to_period('Q')
                quarterly_avg = recent_data.groupby('quarter')['ev_ebitda'].mean()
                
                for quarter in quarterly_avg.index[-4:]:  # Last 4 quarters
                    print(f'   {quarter}: {quarterly_avg[quarter]:.1f}x')
            
            # Performance context
            latest_data = ev_ebitda_data.iloc[-1]
            print()
            print('🔍 CURRENT POSITION:')
            print(f'   Latest Date:          {latest_data["date"].strftime("%Y-%m-%d")}')
            print(f'   Stock Price:          ${latest_data["price_usd"]:.2f}')
            if latest_data["market_cap_usd"]:
                print(f'   Market Cap:           ${latest_data["market_cap_usd"]/1e9:.1f}B')
            if latest_data["enterprise_value"]:
                print(f'   Enterprise Value:     ${latest_data["enterprise_value"]/1e9:.1f}B')
            if latest_data["ltm_ebitda_pit"]:
                print(f'   LTM EBITDA:           ${latest_data["ltm_ebitda_pit"]/1e9:.1f}B')
            
            # Relative valuation
            percentile = (ev_ebitda_data['ev_ebitda'] <= current_ev_ebitda).mean() * 100
            print(f'   Current EV/EBITDA Percentile: {percentile:.0f}% (vs 5-year history)')
            
            return {
                'current': current_ev_ebitda,
                'average': avg_ev_ebitda, 
                'high': max_ev_ebitda,
                'low': min_ev_ebitda,
                'records': len(ev_ebitda_data)
            }
        else:
            print('❌ No EV/EBITDA data available for META')
            return None
    else:
        print('❌ No META data found in the specified date range')
        return None

if __name__ == "__main__":
    analyze_meta_ev_ebitda()