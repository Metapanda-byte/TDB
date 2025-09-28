#!/usr/bin/env python3
"""
TDB Smart Query Router
Automatically routes queries to optimal table (daily/weekly/monthly) based on timeframe
"""

import time
from supabase import create_client
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import pandas as pd

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class SmartFinancialQuery:
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    
    def get_optimal_data(self, ticker: str, timeframe: str, metric: str = 'ev_ebitda') -> Dict:
        """
        Smart query routing based on timeframe
        Returns optimal data with performance metrics
        """
        start_time = time.time()
        
        # Determine optimal table and date range
        query_config = self._get_query_config(timeframe)
        
        # Route to appropriate table
        if query_config['table'] == 'daily':
            data = self._query_daily_data(ticker, query_config['start_date'], metric)
            granularity = 'Daily'
        elif query_config['table'] == 'weekly':
            data = self._query_weekly_data(ticker, query_config['start_date'], metric)
            granularity = 'Weekly'
        else:  # monthly
            data = self._query_monthly_data(ticker, query_config['start_date'], metric)
            granularity = 'Monthly'
        
        query_time = (time.time() - start_time) * 1000
        
        return {
            'data': data,
            'granularity': granularity,
            'query_time_ms': round(query_time, 1),
            'data_points': len(data) if data else 0,
            'table_used': query_config['table'],
            'timeframe': timeframe
        }
    
    def _get_query_config(self, timeframe: str) -> Dict:
        """Determine optimal table and date range based on timeframe"""
        now = datetime.now()
        
        timeframe_config = {
            '1D': {
                'table': 'daily',
                'start_date': (now - timedelta(days=1)).strftime('%Y-%m-%d')
            },
            '5D': {
                'table': 'daily', 
                'start_date': (now - timedelta(days=7)).strftime('%Y-%m-%d')
            },
            '1M': {
                'table': 'daily',
                'start_date': (now - timedelta(days=30)).strftime('%Y-%m-%d')
            },
            '3M': {
                'table': 'daily',
                'start_date': (now - timedelta(days=90)).strftime('%Y-%m-%d')
            },
            '6M': {
                'table': 'daily',
                'start_date': (now - timedelta(days=180)).strftime('%Y-%m-%d')
            },
            '1Y': {
                'table': 'daily',
                'start_date': (now - timedelta(days=365)).strftime('%Y-%m-%d')
            },
            '2Y': {
                'table': 'weekly',  # Switch to weekly for 2Y+
                'start_date': (now - timedelta(days=365*2)).strftime('%Y-%m-%d')
            },
            '3Y': {
                'table': 'weekly',
                'start_date': (now - timedelta(days=365*3)).strftime('%Y-%m-%d')
            },
            '5Y': {
                'table': 'weekly',
                'start_date': (now - timedelta(days=365*5)).strftime('%Y-%m-%d')
            },
            '10Y': {
                'table': 'monthly',  # Switch to monthly for 10Y+
                'start_date': (now - timedelta(days=365*10)).strftime('%Y-%m-%d')
            },
            'MAX': {
                'table': 'monthly',
                'start_date': '2020-01-01'  # Earliest data
            }
        }
        
        return timeframe_config.get(timeframe, timeframe_config['1Y'])
    
    def _query_daily_data(self, ticker: str, start_date: str, metric: str) -> List[Dict]:
        """Query daily analytics table"""
        try:
            result = self.supabase.table('company_financials_analytics_daily').select(
                f'date, {metric}, price_usd, financial_data_as_of_date'
            ).eq('ticker', ticker).gte('date', start_date).order('date').execute()
            
            return result.data if result.data else []
        except Exception as e:
            print(f"Error querying daily data: {e}")
            return []
    
    def _query_weekly_data(self, ticker: str, start_date: str, metric: str) -> List[Dict]:
        """Query weekly analytics table"""
        try:
            # Map daily metric names to weekly equivalents
            weekly_metric = metric
            if metric == 'price_usd':
                weekly_metric = 'week_close_price'
            elif metric == 'financial_data_as_of_date':
                weekly_metric = 'financial_data_as_of_date'
            
            result = self.supabase.table('company_financials_analytics_weekly').select(
                f'week_ending, {weekly_metric}, week_close_price, financial_data_as_of_date'
            ).eq('ticker', ticker).gte('week_ending', start_date).order('week_ending').execute()
            
            # Rename columns to match expected format
            for row in result.data:
                row['date'] = row.pop('week_ending')
                row['price_usd'] = row.pop('week_close_price')
                if weekly_metric != metric:
                    row[metric] = row.pop(weekly_metric)
            
            return result.data if result.data else []
        except Exception as e:
            print(f"Error querying weekly data: {e}")
            return []
    
    def _query_monthly_data(self, ticker: str, start_date: str, metric: str) -> List[Dict]:
        """Query monthly analytics table"""
        try:
            # Map daily metric names to monthly equivalents
            monthly_metric = metric
            if metric == 'price_usd':
                monthly_metric = 'month_close_price'
            elif metric == 'ev_ebitda':
                monthly_metric = 'avg_ev_ebitda'  # Use average for smoother long-term trends
            elif metric == 'pe_ratio':
                monthly_metric = 'avg_pe_ratio'
            elif metric == 'price_to_sales':
                monthly_metric = 'avg_price_to_sales'
            
            result = self.supabase.table('company_financials_analytics_monthly').select(
                f'month_ending, {monthly_metric}, month_close_price, financial_data_as_of_date'
            ).eq('ticker', ticker).gte('month_ending', start_date).order('month_ending').execute()
            
            # Rename columns to match expected format
            for row in result.data:
                row['date'] = row.pop('month_ending')
                row['price_usd'] = row.pop('month_close_price')
                if monthly_metric != metric:
                    row[metric] = row.pop(monthly_metric)
            
            return result.data if result.data else []
        except Exception as e:
            print(f"Error querying monthly data: {e}")
            return []
    
    def compare_performance(self, ticker: str, timeframes: List[str], metric: str = 'ev_ebitda'):
        """Compare query performance across different timeframes"""
        print(f"🚀 SMART QUERY PERFORMANCE TEST: {ticker} {metric.upper()}")
        print("="*70)
        print(f"{'Timeframe':<10} {'Table':<10} {'Points':<8} {'Query Time':<12} {'Status'}")
        print("-"*70)
        
        for timeframe in timeframes:
            result = self.get_optimal_data(ticker, timeframe, metric)
            
            # Performance assessment
            if result['query_time_ms'] < 100:
                status = "✅ Fast"
            elif result['query_time_ms'] < 200:
                status = "⚠️ OK"
            else:
                status = "❌ Slow"
            
            print(f"{timeframe:<10} {result['table_used']:<10} {result['data_points']:<8} {result['query_time_ms']}ms{'':<6} {status}")
        
        print("-"*70)

def demo_smart_queries():
    """Demonstrate the smart query system"""
    smart_query = SmartFinancialQuery()
    
    print("🎯 TDB SMART QUERY ROUTER DEMO")
    print("="*50)
    
    # Test different timeframes with AAPL
    timeframes = ['1M', '6M', '1Y', '2Y', '3Y', '5Y', '10Y']
    smart_query.compare_performance('AAPL', timeframes)
    
    print("\n📊 Sample Data Retrieval:")
    
    # Get 3-year data (should use weekly) 
    result = smart_query.get_optimal_data('AAPL', '3Y', 'ev_ebitda')
    
    print(f"Query: AAPL EV/EBITDA - 3 Years")
    print(f"Table used: {result['table_used']}")
    print(f"Granularity: {result['granularity']}")
    print(f"Data points: {result['data_points']}")
    print(f"Query time: {result['query_time_ms']}ms")
    
    if result['data']:
        sample_data = result['data'][:3]
        print("\nSample data:")
        for point in sample_data:
            print(f"  {point['date']}: {point.get('ev_ebitda', 'N/A')}")

def create_chart_data(ticker: str, timeframe: str, metric: str = 'ev_ebitda'):
    """Helper function for frontend integration"""
    smart_query = SmartFinancialQuery()
    result = smart_query.get_optimal_data(ticker, timeframe, metric)
    
    return {
        'chart_data': result['data'],
        'metadata': {
            'granularity': result['granularity'],
            'query_performance': f"{result['query_time_ms']}ms",
            'data_points': result['data_points'],
            'optimal_table': result['table_used']
        }
    }

if __name__ == "__main__":
    demo_smart_queries()