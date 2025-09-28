#!/usr/bin/env python3
"""
TDB 3-Tier Aggregation ETL
Creates weekly and monthly aggregated data for fast long-term queries
"""

import pandas as pd
from supabase import create_client, Client
from datetime import datetime, timedelta
import logging
import numpy as np
from typing import List, Dict
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class TDBAggregationETL:
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        
    def load_daily_data(self) -> pd.DataFrame:
        """Load all daily analytics data"""
        logger.info("Loading daily analytics data...")
        
        all_daily_data = []
        page_size = 1000
        offset = 0
        
        while True:
            result = self.supabase.table('company_financials_analytics_daily').select("*").range(offset, offset + page_size - 1).execute()
            if not result.data:
                break
            all_daily_data.extend(result.data)
            if len(result.data) < page_size:
                break
            offset += page_size
        
        if not all_daily_data:
            logger.error("No daily data found")
            return pd.DataFrame()
            
        df = pd.DataFrame(all_daily_data)
        df['date'] = pd.to_datetime(df['date'])
        logger.info(f"Loaded {len(df)} daily records")
        return df
    
    def create_weekly_aggregates(self, daily_df: pd.DataFrame) -> List[Dict]:
        """Aggregate daily data into weekly summaries"""
        logger.info("Creating weekly aggregates...")
        
        weekly_data = []
        
        for ticker in daily_df['ticker'].unique():
            ticker_data = daily_df[daily_df['ticker'] == ticker].copy()
            ticker_data = ticker_data.set_index('date').sort_index()
            
            # Resample to weekly (Friday close - 'W-FRI')
            weekly_groups = ticker_data.groupby(pd.Grouper(freq='W-FRI'))
            
            for week_ending, week_data in weekly_groups:
                if len(week_data) == 0:
                    continue
                
                # Calculate weekly metrics with NaN/Inf handling
                def safe_float(value):
                    """Convert to float, handling NaN/Inf values"""
                    if pd.isna(value) or np.isinf(value):
                        return None
                    return float(value)
                
                week_record = {
                    'ticker': ticker,
                    'week_ending': str(week_ending.date()),
                    
                    # Weekly OHLC (Open = Monday, Close = Friday, High/Low = week extremes)
                    'week_open_price': safe_float(week_data['price_usd'].iloc[0]) if not week_data.empty else None,
                    'week_close_price': safe_float(week_data['price_usd'].iloc[-1]) if not week_data.empty else None,
                    'week_high_price': safe_float(week_data['price_usd'].max()) if not week_data.empty else None,
                    'week_low_price': safe_float(week_data['price_usd'].min()) if not week_data.empty else None,
                    'week_volume': int(week_data['volume'].sum()) if week_data['volume'].notna().any() and not pd.isna(week_data['volume'].sum()) else None,
                    
                    # Market cap and enterprise value (Friday's values)
                    'market_cap_usd': safe_float(week_data['market_cap_usd'].iloc[-1]) if week_data['market_cap_usd'].notna().any() else None,
                    'enterprise_value': safe_float(week_data['enterprise_value'].iloc[-1]) if week_data['enterprise_value'].notna().any() else None,
                    
                    # Ratios (Friday's values for point-in-time accuracy)
                    'pe_ratio': safe_float(week_data['pe_ratio'].iloc[-1]) if week_data['pe_ratio'].notna().any() else None,
                    'ev_ebitda': safe_float(week_data['ev_ebitda'].iloc[-1]) if week_data['ev_ebitda'].notna().any() else None,
                    'price_to_sales': safe_float(week_data['price_to_sales'].iloc[-1]) if week_data['price_to_sales'].notna().any() else None,
                    
                    # LTM financials (Friday's point-in-time values)
                    'ltm_revenue_pit': safe_float(week_data['ltm_revenue_pit'].iloc[-1]) if week_data['ltm_revenue_pit'].notna().any() else None,
                    'ltm_ebitda_pit': safe_float(week_data['ltm_ebitda_pit'].iloc[-1]) if week_data['ltm_ebitda_pit'].notna().any() else None,
                    'ltm_net_income_pit': safe_float(week_data['ltm_net_income_pit'].iloc[-1]) if week_data['ltm_net_income_pit'].notna().any() else None,
                    
                    # Performance metrics
                    'week_return': safe_float((week_data['price_usd'].iloc[-1] - week_data['price_usd'].iloc[0]) / week_data['price_usd'].iloc[0]) if len(week_data) > 1 and week_data['price_usd'].notna().any() else None,
                    'week_volatility': safe_float(week_data['stock_return_1d'].std()) if week_data['stock_return_1d'].notna().sum() > 1 else None,
                    
                    # Meta information
                    'trading_days_in_week': len(week_data),
                    'financial_data_as_of_date': week_data['financial_data_as_of_date'].iloc[-1] if week_data['financial_data_as_of_date'].notna().any() else None,
                }
                
                weekly_data.append(week_record)
        
        logger.info(f"Created {len(weekly_data)} weekly records")
        return weekly_data
    
    def create_monthly_aggregates(self, daily_df: pd.DataFrame) -> List[Dict]:
        """Aggregate daily data into monthly summaries"""
        logger.info("Creating monthly aggregates...")
        
        monthly_data = []
        
        for ticker in daily_df['ticker'].unique():
            ticker_data = daily_df[daily_df['ticker'] == ticker].copy()
            ticker_data = ticker_data.set_index('date').sort_index()
            
            # Resample to monthly (last business day of month - 'M')
            monthly_groups = ticker_data.groupby(pd.Grouper(freq='M'))
            
            for month_ending, month_data in monthly_groups:
                if len(month_data) == 0:
                    continue
                
                # Calculate monthly metrics with NaN/Inf handling
                def safe_float(value):
                    """Convert to float, handling NaN/Inf values"""
                    if pd.isna(value) or np.isinf(value):
                        return None
                    return float(value)
                
                month_record = {
                    'ticker': ticker,
                    'month_ending': str(month_ending.date()),
                    
                    # Monthly OHLC
                    'month_open_price': safe_float(month_data['price_usd'].iloc[0]) if not month_data.empty else None,
                    'month_close_price': safe_float(month_data['price_usd'].iloc[-1]) if not month_data.empty else None,
                    'month_high_price': safe_float(month_data['price_usd'].max()) if not month_data.empty else None,
                    'month_low_price': safe_float(month_data['price_usd'].min()) if not month_data.empty else None,
                    'month_volume': int(month_data['volume'].sum()) if month_data['volume'].notna().any() and not pd.isna(month_data['volume'].sum()) else None,
                    
                    # Monthly averages
                    'avg_market_cap_usd': safe_float(month_data['market_cap_usd'].mean()) if month_data['market_cap_usd'].notna().any() else None,
                    'avg_enterprise_value': safe_float(month_data['enterprise_value'].mean()) if month_data['enterprise_value'].notna().any() else None,
                    
                    # End-of-month ratios (for trend analysis)
                    'pe_ratio': safe_float(month_data['pe_ratio'].iloc[-1]) if month_data['pe_ratio'].notna().any() else None,
                    'ev_ebitda': safe_float(month_data['ev_ebitda'].iloc[-1]) if month_data['ev_ebitda'].notna().any() else None,
                    'price_to_sales': safe_float(month_data['price_to_sales'].iloc[-1]) if month_data['price_to_sales'].notna().any() else None,
                    
                    # Average ratios (for smoothed long-term trends)
                    'avg_pe_ratio': safe_float(month_data['pe_ratio'].mean()) if month_data['pe_ratio'].notna().any() else None,
                    'avg_ev_ebitda': safe_float(month_data['ev_ebitda'].mean()) if month_data['ev_ebitda'].notna().any() else None,
                    'avg_price_to_sales': safe_float(month_data['price_to_sales'].mean()) if month_data['price_to_sales'].notna().any() else None,
                    
                    # LTM financials (month-end values)
                    'ltm_revenue_pit': safe_float(month_data['ltm_revenue_pit'].iloc[-1]) if month_data['ltm_revenue_pit'].notna().any() else None,
                    'ltm_ebitda_pit': safe_float(month_data['ltm_ebitda_pit'].iloc[-1]) if month_data['ltm_ebitda_pit'].notna().any() else None,
                    'ltm_net_income_pit': safe_float(month_data['ltm_net_income_pit'].iloc[-1]) if month_data['ltm_net_income_pit'].notna().any() else None,
                    
                    # Performance metrics
                    'month_return': safe_float((month_data['price_usd'].iloc[-1] - month_data['price_usd'].iloc[0]) / month_data['price_usd'].iloc[0]) if len(month_data) > 1 and month_data['price_usd'].notna().any() else None,
                    'month_volatility': safe_float(month_data['stock_return_1d'].std()) if month_data['stock_return_1d'].notna().sum() > 1 else None,
                    
                    # Max drawdown calculation
                    'max_drawdown': self.calculate_max_drawdown(month_data['price_usd']) if month_data['price_usd'].notna().any() else None,
                    
                    # Meta information
                    'trading_days_in_month': len(month_data),
                    'financial_data_as_of_date': month_data['financial_data_as_of_date'].iloc[-1] if month_data['financial_data_as_of_date'].notna().any() else None,
                }
                
                monthly_data.append(month_record)
        
        logger.info(f"Created {len(monthly_data)} monthly records")
        return monthly_data
    
    def calculate_max_drawdown(self, prices: pd.Series) -> float:
        """Calculate maximum drawdown for a price series"""
        if len(prices) < 2 or prices.isna().all():
            return None
            
        # Calculate running maximum
        running_max = prices.expanding().max()
        
        # Calculate drawdown
        drawdown = (prices - running_max) / running_max
        
        # Return maximum drawdown (most negative value)
        return float(drawdown.min())
    
    def save_weekly_data(self, weekly_data: List[Dict]):
        """Save weekly aggregated data to database"""
        logger.info(f"Saving {len(weekly_data)} weekly records...")
        
        # Clear existing weekly data
        try:
            self.supabase.table('company_financials_analytics_weekly').delete().neq('ticker', '').execute()
        except Exception as e:
            logger.warning(f"Error clearing weekly data: {e}")
        
        # Insert in batches
        batch_size = 1000
        for i in range(0, len(weekly_data), batch_size):
            batch = weekly_data[i:i+batch_size]
            try:
                self.supabase.table('company_financials_analytics_weekly').insert(batch).execute()
                logger.info(f"Inserted weekly batch {i//batch_size + 1}/{(len(weekly_data)-1)//batch_size + 1}")
            except Exception as e:
                logger.error(f"Error inserting weekly batch: {e}")
    
    def save_monthly_data(self, monthly_data: List[Dict]):
        """Save monthly aggregated data to database"""
        logger.info(f"Saving {len(monthly_data)} monthly records...")
        
        # Clear existing monthly data
        try:
            self.supabase.table('company_financials_analytics_monthly').delete().neq('ticker', '').execute()
        except Exception as e:
            logger.warning(f"Error clearing monthly data: {e}")
        
        # Insert in batches
        batch_size = 1000
        for i in range(0, len(monthly_data), batch_size):
            batch = monthly_data[i:i+batch_size]
            try:
                self.supabase.table('company_financials_analytics_monthly').insert(batch).execute()
                logger.info(f"Inserted monthly batch {i//batch_size + 1}/{(len(monthly_data)-1)//batch_size + 1}")
            except Exception as e:
                logger.error(f"Error inserting monthly batch: {e}")
    
    def run_aggregation_etl(self):
        """Run the complete aggregation ETL process"""
        logger.info("="*60)
        logger.info("TDB 3-TIER AGGREGATION ETL")
        logger.info("="*60)
        
        start_time = time.time()
        
        try:
            # Load daily data
            daily_df = self.load_daily_data()
            if daily_df.empty:
                logger.error("No daily data to process")
                return
            
            # Create weekly aggregates
            weekly_data = self.create_weekly_aggregates(daily_df)
            if weekly_data:
                self.save_weekly_data(weekly_data)
            
            # Create monthly aggregates
            monthly_data = self.create_monthly_aggregates(daily_df)
            if monthly_data:
                self.save_monthly_data(monthly_data)
            
            end_time = time.time()
            duration = end_time - start_time
            
            logger.info("="*60)
            logger.info(f"AGGREGATION ETL COMPLETE: {duration:.2f} seconds")
            logger.info(f"Weekly records: {len(weekly_data) if weekly_data else 0}")
            logger.info(f"Monthly records: {len(monthly_data) if monthly_data else 0}")
            logger.info("="*60)
            
        except Exception as e:
            logger.error(f"Error in aggregation ETL: {e}")

def main():
    """Main execution"""
    etl = TDBAggregationETL()
    etl.run_aggregation_etl()

if __name__ == "__main__":
    main()