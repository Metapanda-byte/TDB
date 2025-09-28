#!/usr/bin/env python3
"""
TDB ETL Data Transformation - Point-in-Time Version
Transforms raw financial data into lightning-fast analytics tables with historical accuracy
"""

import pandas as pd
from supabase import create_client, Client
from datetime import datetime, timedelta
import logging
import numpy as np
from typing import List, Dict, Optional
import time

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class PointInTimeTDBETL:
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.companies_data = None
        self.fx_rates = {}
        
    def load_reference_data(self):
        """Load companies and FX rates data"""
        logger.info("Loading reference data...")
        
        # Load companies
        companies_result = self.supabase.table('companies').select("*").execute()
        if companies_result.data:
            self.companies_data = pd.DataFrame(companies_result.data)
            logger.info(f"Loaded {len(self.companies_data)} companies")
        
        # Load FX rates
        fx_result = self.supabase.table('fx_rates_current').select("*").execute()
        if fx_result.data:
            for rate in fx_result.data:
                self.fx_rates[rate['from_currency']] = rate['rate']
            logger.info(f"Loaded {len(self.fx_rates)} FX rates")
    
    def get_point_in_time_ltm(self, ticker: str, as_of_date: datetime, financials_df: pd.DataFrame) -> Optional[Dict]:
        """
        Calculate LTM metrics as they would have been known on a specific date
        Returns the 4 most recent quarters available as of that date
        """
        try:
            # Get financial data available as of this date
            available_data = financials_df[
                (financials_df['ticker'] == ticker) & 
                (financials_df['period_end'] <= as_of_date)
            ].sort_values('period_end')
            
            if len(available_data) < 4:
                return None
            
            # Get the 4 most recent quarters
            recent_quarters = available_data.tail(4)
            
            # Calculate LTM by summing 4 quarters (handle NaN values)
            revenue_values = recent_quarters['revenue'].dropna()
            ebitda_values = recent_quarters['ebitda'].dropna()
            net_income_values = recent_quarters['net_income'].dropna()
            
            ltm_data = {
                'ltm_revenue': revenue_values.sum() if len(revenue_values) >= 3 else None,  # Allow 3+ quarters
                'ltm_ebitda': ebitda_values.sum() if len(ebitda_values) >= 3 else None,
                'ltm_net_income': net_income_values.sum() if len(net_income_values) >= 3 else None,
                'latest_quarter_end': recent_quarters['period_end'].iloc[-1],
                'total_debt': recent_quarters['total_debt'].iloc[-1],  # Most recent balance sheet
                'cash': recent_quarters['cash'].iloc[-1],
                'shares_outstanding': recent_quarters['shares_outstanding'].iloc[-1]
            }
            
            return ltm_data
        except Exception as e:
            logger.warning(f"Error calculating LTM for {ticker} as of {as_of_date}: {e}")
            return None
    
    def populate_daily_analytics_point_in_time(self):
        """
        Populate daily analytics with point-in-time accuracy
        For every market date, use only financial data available as of that date
        """
        logger.info("\n⚡ Populating daily analytics with POINT-IN-TIME accuracy...")
        
        try:
            # Load market data from the FAST ticker-based table (no JOINs!)
            logger.info("Loading market data from fast ticker-based table...")
            all_market_data = []
            page_size = 1000
            offset = 0
            
            while True:
                market_result = self.supabase.table('market_data_daily').select("*").range(offset, offset + page_size - 1).execute()
                if not market_result.data:
                    break
                all_market_data.extend(market_result.data)
                if len(market_result.data) < page_size:
                    break
                offset += page_size
            
            if not all_market_data:
                logger.error("No market data found")
                return
            
            market_df = pd.DataFrame(all_market_data)
            market_df['date'] = pd.to_datetime(market_df['date'])
            logger.info(f"Loaded {len(market_df)} market data records from fast ticker table")
            
            # Load ALL financial data (need all quarters for point-in-time calculations)
            logger.info("Loading ALL financial data...")
            all_financials = []
            offset = 0
            
            while True:
                financials_result = self.supabase.table('mv_financials_simple').select(
                    "ticker, period_end, revenue, ebitda, net_income, total_debt, cash, shares_outstanding"
                ).eq('statement_type', 'income').range(offset, offset + page_size - 1).execute()
                
                if not financials_result.data:
                    break
                all_financials.extend(financials_result.data)
                if len(financials_result.data) < page_size:
                    break
                offset += page_size
            
            if not all_financials:
                logger.error("No financial data found")
                return
                
            financials_df = pd.DataFrame(all_financials)
            financials_df['period_end'] = pd.to_datetime(financials_df['period_end'])
            logger.info(f"Loaded {len(all_financials)} financial records")
            
            # Process each ticker separately for efficiency
            daily_analytics_data = []
            tickers = market_df['ticker'].unique()
            
            for i, ticker in enumerate(tickers):
                try:
                    logger.info(f"Processing {ticker} ({i+1}/{len(tickers)})...")
                    
                    # Get market data for this ticker
                    ticker_market = market_df[market_df['ticker'] == ticker].sort_values('date')
                    ticker_financials = financials_df[financials_df['ticker'] == ticker]
                    
                    if ticker_financials.empty:
                        logger.warning(f"No financial data for {ticker}")
                        continue
                    
                    # Get company info for currency conversion
                    company_info = self.companies_data[self.companies_data['ticker'] == ticker]
                    if company_info.empty:
                        logger.warning(f"No company info for {ticker}")
                        continue
                    
                    reporting_currency = company_info.iloc[0].get('reporting_currency', 'USD')
                    fx_rate = self.fx_rates.get(reporting_currency, 1.0)
                    
                    # Process each market date with point-in-time accuracy
                    for _, market_row in ticker_market.iterrows():
                        market_date = market_row['date']
                        price = market_row['close_usd']
                        volume = market_row['volume']
                        
                        if not price or pd.isna(price):
                            continue
                        
                        # CRITICAL: Get LTM data as it would have been known on this market date
                        ltm_data = self.get_point_in_time_ltm(ticker, market_date, ticker_financials)
                        
                        if not ltm_data:
                            continue  # Need at least 4 quarters
                        
                        # Convert financials to USD
                        ltm_revenue_usd = (ltm_data['ltm_revenue'] * fx_rate) if ltm_data['ltm_revenue'] else None
                        ltm_ebitda_usd = (ltm_data['ltm_ebitda'] * fx_rate) if ltm_data['ltm_ebitda'] else None
                        ltm_net_income_usd = (ltm_data['ltm_net_income'] * fx_rate) if ltm_data['ltm_net_income'] else None
                        total_debt_usd = (ltm_data['total_debt'] * fx_rate) if ltm_data['total_debt'] else None
                        cash_usd = (ltm_data['cash'] * fx_rate) if ltm_data['cash'] else None
                        
                        # Calculate market cap using point-in-time shares outstanding
                        shares_outstanding = ltm_data['shares_outstanding']
                        if shares_outstanding and pd.notna(shares_outstanding) and shares_outstanding > 0:
                            # Convert shares (often in millions)
                            if shares_outstanding < 1000:
                                shares_outstanding = shares_outstanding * 1000000
                        else:
                            shares_outstanding = market_row.get('shares_outstanding')
                        
                        market_cap_usd = price * shares_outstanding if shares_outstanding else None
                        
                        # Calculate enterprise value
                        net_debt = (total_debt_usd - cash_usd) if (total_debt_usd and cash_usd) else total_debt_usd
                        enterprise_value = market_cap_usd + net_debt if (market_cap_usd and net_debt) else market_cap_usd
                        
                        # Calculate ratios using point-in-time LTM data
                        ev_ebitda = enterprise_value / ltm_ebitda_usd if (enterprise_value and ltm_ebitda_usd and ltm_ebitda_usd > 0) else None
                        pe_ratio = market_cap_usd / ltm_net_income_usd if (market_cap_usd and ltm_net_income_usd and ltm_net_income_usd > 0) else None
                        price_to_sales = market_cap_usd / ltm_revenue_usd if (market_cap_usd and ltm_revenue_usd and ltm_revenue_usd > 0) else None
                        
                        # Create analytics record
                        daily_record = {
                            'ticker': ticker,
                            'date': str(market_date.date()),
                            'financial_data_as_of_date': str(ltm_data['latest_quarter_end'].date()),
                            'ltm_revenue_pit': float(ltm_revenue_usd) if ltm_revenue_usd else None,
                            'ltm_ebitda_pit': float(ltm_ebitda_usd) if ltm_ebitda_usd else None,
                            'ltm_net_income_pit': float(ltm_net_income_usd) if ltm_net_income_usd else None,
                            'total_debt_pit': float(total_debt_usd) if total_debt_usd else None,
                            'cash_pit': float(cash_usd) if cash_usd else None,
                            'net_debt_pit': float(net_debt) if net_debt else None,
                            'price_usd': float(price),
                            'market_cap_usd': float(market_cap_usd) if market_cap_usd else None,
                            'volume': int(volume) if volume and pd.notna(volume) else None,
                            'shares_outstanding': int(shares_outstanding) if shares_outstanding else None,
                            'enterprise_value': float(enterprise_value) if enterprise_value else None,
                            'ev_ebitda': float(ev_ebitda) if ev_ebitda else None,
                            'pe_ratio': float(pe_ratio) if pe_ratio else None,
                            'price_to_sales': float(price_to_sales) if price_to_sales else None,
                            'stock_return_1d': None,
                            'stock_return_ytd': None, 
                            'stock_return_1y': None,
                            'volatility_30d': None
                        }
                        
                        daily_analytics_data.append(daily_record)
                    
                    logger.info(f"Processed {len(ticker_market)} market dates for {ticker}")
                
                except Exception as e:
                    logger.error(f"Error processing {ticker}: {e}")
                    continue
            
            if not daily_analytics_data:
                logger.error("No daily analytics data generated")
                return
            
            logger.info(f"Generated {len(daily_analytics_data)} daily analytics records")
            
            # Calculate stock returns
            daily_analytics_data = self.calculate_stock_returns(daily_analytics_data)
            
            # Clean data and fix timestamp serialization
            daily_df = pd.DataFrame(daily_analytics_data)
            daily_df = daily_df.drop_duplicates(subset=['ticker', 'date'], keep='last')
            daily_df = daily_df.replace([np.inf, -np.inf, np.nan], None)
            
            # Convert any datetime columns to strings
            for col in daily_df.columns:
                if daily_df[col].dtype == 'datetime64[ns]' or col in ['date', 'financial_data_as_of_date']:
                    daily_df[col] = daily_df[col].astype(str)
            
            daily_analytics_data = daily_df.to_dict('records')
            
            # Clear existing data
            logger.info("Clearing existing daily analytics data...")
            try:
                self.supabase.table('company_financials_analytics_daily').delete().neq('ticker', '').execute()
            except Exception as e:
                logger.warning(f"Error clearing data: {e}")
            
            # Insert in batches
            logger.info("Inserting point-in-time daily analytics data...")
            batch_size = 1000
            for i in range(0, len(daily_analytics_data), batch_size):
                batch = daily_analytics_data[i:i+batch_size]
                try:
                    self.supabase.table('company_financials_analytics_daily').insert(batch).execute()
                    logger.info(f"Inserted batch {i//batch_size + 1}/{(len(daily_analytics_data)-1)//batch_size + 1}")
                except Exception as e:
                    logger.error(f"Error inserting batch: {e}")
            
            logger.info("✅ Point-in-time daily analytics population complete!")
            
        except Exception as e:
            logger.error(f"Error in point-in-time daily analytics: {e}")
    
    def calculate_stock_returns(self, data: List[Dict]) -> List[Dict]:
        """Calculate stock returns and volatility"""
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values(['ticker', 'date'])
        
        # Calculate 1-day returns
        df['prev_price'] = df.groupby('ticker')['price_usd'].shift(1)
        df['stock_return_1d'] = (df['price_usd'] - df['prev_price']) / df['prev_price']
        
        # Calculate YTD returns
        df['year'] = df['date'].dt.year
        df['jan_1_price'] = df.groupby(['ticker', 'year'])['price_usd'].transform('first')
        df['stock_return_ytd'] = (df['price_usd'] - df['jan_1_price']) / df['jan_1_price']
        
        # Calculate 1-year returns (252 trading days)
        df['price_1y_ago'] = df.groupby('ticker')['price_usd'].shift(252)
        df['stock_return_1y'] = (df['price_usd'] - df['price_1y_ago']) / df['price_1y_ago']
        
        # Calculate 30-day volatility
        df['volatility_30d'] = df.groupby('ticker')['stock_return_1d'].rolling(window=30, min_periods=10).std().reset_index(0, drop=True)
        
        # Clean up and return
        df = df.drop(['prev_price', 'year', 'jan_1_price', 'price_1y_ago'], axis=1)
        return df.to_dict('records')
    
    def run_point_in_time_transformation(self):
        """Run the complete point-in-time ETL transformation"""
        logger.info("="*60)
        logger.info("POINT-IN-TIME TDB ETL TRANSFORMATION")
        logger.info("="*60)
        
        start_time = time.time()
        
        # Load reference data
        self.load_reference_data()
        
        # Run point-in-time daily analytics
        self.populate_daily_analytics_point_in_time()
        
        end_time = time.time()
        duration = end_time - start_time
        
        logger.info("="*60)
        logger.info(f"POINT-IN-TIME ETL COMPLETE: {duration:.2f} seconds")
        logger.info("="*60)

def main():
    """Main execution"""
    etl = PointInTimeTDBETL()
    etl.run_point_in_time_transformation()

if __name__ == "__main__":
    main()