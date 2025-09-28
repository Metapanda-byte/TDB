#!/usr/bin/env python3
"""
TDB ETL Data Transformation
Populate analytics tables with pre-computed data
"""

import pandas as pd
from supabase import create_client, Client
from datetime import datetime, timedelta
import numpy as np
from typing import Dict, List, Optional
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

class TDBETLProcessor:
    def __init__(self):
        self.supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        self.companies_data = None
        self.fx_rates = None
        
    def load_reference_data(self):
        """Load companies and FX rates for processing"""
        logger.info("Loading reference data...")
        
        # Load companies
        result = self.supabase.table('companies').select("*").execute()
        self.companies_data = pd.DataFrame(result.data)
        logger.info(f"Loaded {len(self.companies_data)} companies")
        
        # Load FX rates
        result = self.supabase.table('fx_rates_current').select("*").execute()
        fx_df = pd.DataFrame(result.data)
        self.fx_rates = dict(zip(fx_df['from_currency'], fx_df['rate']))
        logger.info(f"Loaded {len(self.fx_rates)} FX rates")

    def populate_market_data_daily(self):
        """Transform existing market_data to ticker-based market_data_daily"""
        logger.info("Populating market_data_daily...")
        
        # Get existing market data - FIXED: Get ALL records with pagination
        all_market_data = []
        page_size = 1000
        offset = 0
        
        while True:
            market_result = self.supabase.table('market_data').select("*").range(offset, offset + page_size - 1).execute()
            
            if not market_result.data:
                break
                
            all_market_data.extend(market_result.data)
            logger.info(f"Loaded market data batch: {len(market_result.data)} records (total: {len(all_market_data)})")
            
            # If we got less than page_size, we're done
            if len(market_result.data) < page_size:
                break
                
            offset += page_size
        
        if not all_market_data:
            logger.warning("No market data found")
            return
            
        market_df = pd.DataFrame(all_market_data)
        logger.info(f"Total market data loaded: {len(all_market_data)} records")
        
        # Merge with companies data to get ticker and currency
        df = market_df.merge(
            self.companies_data[['id', 'ticker', 'market_currency']], 
            left_on='company_id', 
            right_on='id', 
            how='inner'
        )
        
        if df.empty:
            logger.warning("No market data found")
            return
        
        # Convert to USD using FX rates
        def convert_to_usd(row):
            currency = row['market_currency'] or 'USD'
            fx_rate = self.fx_rates.get(currency, 1.0)
            return {
                'ticker': row['ticker'],
                'date': row['date'],
                'open_usd': row['open'] * fx_rate if row['open'] else None,
                'high_usd': row['high'] * fx_rate if row['high'] else None,
                'low_usd': row['low'] * fx_rate if row['low'] else None,
                'close_usd': row['close'] * fx_rate if row['close'] else None,
                'volume': row['volume'],
                'market_cap_usd': None,  # Will calculate separately
                'shares_outstanding': None,  # Will get from financials
            }
        
        # Transform data
        market_data_usd = df.apply(convert_to_usd, axis=1).tolist()
        
        # Insert in batches
        batch_size = 1000
        for i in range(0, len(market_data_usd), batch_size):
            batch = market_data_usd[i:i+batch_size]
            try:
                self.supabase.table('market_data_daily').upsert(batch).execute()
                logger.info(f"Inserted batch {i//batch_size + 1}/{(len(market_data_usd)-1)//batch_size + 1}")
            except Exception as e:
                logger.error(f"Error inserting batch {i//batch_size + 1}: {e}")

    def fiscal_to_calendar_quarter(self, period_end: str, fiscal_year_end_month: int) -> str:
        """Convert fiscal quarter to calendar quarter"""
        period_date = pd.to_datetime(period_end)
        period_month = period_date.month
        period_year = period_date.year
        
        # Calculate calendar quarter based on fiscal year end
        if fiscal_year_end_month == 12:  # Calendar year company
            if period_month in [1, 2, 3]:
                return f"{period_year}-Q1"
            elif period_month in [4, 5, 6]:
                return f"{period_year}-Q2"
            elif period_month in [7, 8, 9]:
                return f"{period_year}-Q3"
            else:
                return f"{period_year}-Q4"
        
        elif fiscal_year_end_month == 9:  # Sept year-end (like Apple)
            if period_month in [10, 11, 12]:
                return f"{period_year}-Q4"
            elif period_month in [1, 2, 3]:
                return f"{period_year + 1}-Q1"
            elif period_month in [4, 5, 6]:
                return f"{period_year + 1}-Q2"
            else:  # Jul, Aug, Sep
                return f"{period_year + 1}-Q3"
        
        elif fiscal_year_end_month == 6:  # June year-end (like Microsoft)
            if period_month in [7, 8, 9]:
                return f"{period_year}-Q3"
            elif period_month in [10, 11, 12]:
                return f"{period_year}-Q4"
            elif period_month in [1, 2, 3]:
                return f"{period_year}-Q1"
            else:  # Apr, May, Jun
                return f"{period_year}-Q2"
        
        elif fiscal_year_end_month == 1:  # Jan year-end (like Walmart)
            if period_month in [2, 3, 4]:
                return f"{period_year}-Q1"
            elif period_month in [5, 6, 7]:
                return f"{period_year}-Q2" 
            elif period_month in [8, 9, 10]:
                return f"{period_year}-Q3"
            else:  # Nov, Dec, Jan
                return f"{period_year}-Q4" if period_month >= 11 else f"{period_year + 1}-Q4"
        
        # Default fallback
        return f"{period_year}-Q{((period_month-1)//3)+1}"

    def populate_daily_analytics(self):
        """Populate daily analytics with pre-computed financial ratios"""
        logger.info("Populating daily analytics...")
        
        try:
            # Get market data daily - FIXED: Get ALL records with pagination
            all_market_daily = []
            page_size = 1000
            offset = 0
            
            while True:
                market_result = self.supabase.table('market_data_daily').select("*").range(offset, offset + page_size - 1).execute()
                
                if not market_result.data:
                    break
                    
                all_market_daily.extend(market_result.data)
                logger.info(f"Loaded daily market batch: {len(market_result.data)} records (total: {len(all_market_daily)})")
                
                if len(market_result.data) < page_size:
                    break
                    
                offset += page_size
            
            if not all_market_daily:
                logger.warning("No market data daily found")
                return
                
            market_df = pd.DataFrame(all_market_daily)
            logger.info(f"Total daily market data loaded: {len(all_market_daily)} records")
            
            # Get latest financial data for each company (for point-in-time ratios)
            # CRITICAL FIX: Filter for income statements only (they contain revenue/EBITDA)
            all_financials = []
            page_size = 1000
            offset = 0
            
            while True:
                financials_result = self.supabase.table('mv_financials_simple').select(
                    "ticker, period_end, revenue, ebitda, net_income, total_debt, cash, shares_outstanding"
                ).eq('statement_type', 'income').range(offset, offset + page_size - 1).execute()
                
                if not financials_result.data:
                    break
                    
                all_financials.extend(financials_result.data)
                logger.info(f"Loaded financial batch: {len(financials_result.data)} records (total: {len(all_financials)})")
                
                if len(financials_result.data) < page_size:
                    break
                    
                offset += page_size
            
            if not all_financials:
                logger.warning("No financial data found")
                return
                
            financials_df = pd.DataFrame(all_financials)
            logger.info(f"Total financial data loaded: {len(all_financials)} records")
            
            # Get most recent financial data for each ticker
            financials_df['period_end'] = pd.to_datetime(financials_df['period_end'])
            latest_financials = financials_df.sort_values('period_end').groupby('ticker').last().reset_index()
            
            # Merge market data with financial data
            daily_analytics_data = []
            
            for _, market_row in market_df.iterrows():
                ticker = market_row['ticker']
                date = market_row['date']
                price = market_row['close_usd']
                volume = market_row['volume']
                
                # Get financial data for this ticker
                fin_data = latest_financials[latest_financials['ticker'] == ticker]
                
                if fin_data.empty or not price:
                    continue
                    
                fin_row = fin_data.iloc[0]
                
                # Convert financials to USD
                company_info = self.companies_data[self.companies_data['ticker'] == ticker]
                if company_info.empty:
                    continue
                    
                reporting_currency = company_info.iloc[0].get('reporting_currency', 'USD')
                fx_rate = self.fx_rates.get(reporting_currency, 1.0)
                
                # Financial metrics in USD
                revenue_usd = (fin_row['revenue'] * fx_rate) if fin_row['revenue'] else None
                ebitda_usd = (fin_row['ebitda'] * fx_rate) if fin_row['ebitda'] else None
                net_income_usd = (fin_row['net_income'] * fx_rate) if fin_row['net_income'] else None
                total_debt_usd = (fin_row['total_debt'] * fx_rate) if fin_row['total_debt'] else None
                cash_usd = (fin_row['cash'] * fx_rate) if fin_row['cash'] else None
                
                # Calculate market cap using shares outstanding from financial data
                # Try financial data first, then market data as fallback
                shares_outstanding = fin_row.get('shares_outstanding') or market_row.get('shares_outstanding')
                
                if shares_outstanding and pd.notna(shares_outstanding) and shares_outstanding > 0:
                    # Convert to proper number (financial data is often in millions)
                    if shares_outstanding < 1000:  # Likely in millions
                        shares_outstanding = shares_outstanding * 1000000
                else:
                    shares_outstanding = None
                
                market_cap_usd = price * shares_outstanding if (shares_outstanding and price) else None
                
                # Calculate enterprise value
                net_debt = (total_debt_usd - cash_usd) if (total_debt_usd and cash_usd) else total_debt_usd
                enterprise_value = market_cap_usd + net_debt if (market_cap_usd and net_debt) else market_cap_usd
                
                # Calculate ratios
                ev_ebitda = enterprise_value / (ebitda_usd * 4) if (enterprise_value and ebitda_usd and ebitda_usd > 0) else None
                pe_ratio = market_cap_usd / (net_income_usd * 4) if (market_cap_usd and net_income_usd and net_income_usd > 0) else None
                price_to_sales = market_cap_usd / (revenue_usd * 4) if (market_cap_usd and revenue_usd and revenue_usd > 0) else None
                
                daily_record = {
                    'ticker': ticker,
                    'date': str(date),
                    'financial_data_as_of_date': fin_row['period_end'].strftime('%Y-%m-%d') if pd.notna(fin_row['period_end']) else None,
                    'ltm_revenue_pit': float(revenue_usd * 4) if revenue_usd else None,  # Annualized
                    'ltm_ebitda_pit': float(ebitda_usd * 4) if ebitda_usd else None,
                    'ltm_net_income_pit': float(net_income_usd * 4) if net_income_usd else None,
                    'total_debt_pit': float(total_debt_usd) if total_debt_usd else None,
                    'cash_pit': float(cash_usd) if cash_usd else None,
                    'net_debt_pit': float(net_debt) if net_debt else None,
                    'price_usd': float(price) if price else None,
                    'market_cap_usd': float(market_cap_usd) if market_cap_usd else None,
                    'volume': int(volume) if volume and pd.notna(volume) else None,
                    'shares_outstanding': int(shares_outstanding) if shares_outstanding and pd.notna(shares_outstanding) else None,
                    'enterprise_value': float(enterprise_value) if enterprise_value else None,
                    'ev_ebitda': float(ev_ebitda) if ev_ebitda else None,
                    'pe_ratio': float(pe_ratio) if pe_ratio else None,
                    'price_to_sales': float(price_to_sales) if price_to_sales else None,
                    # Stock returns will be calculated separately
                    'stock_return_1d': None,
                    'stock_return_ytd': None,
                    'stock_return_1y': None,
                    'volatility_30d': None,
                }
                
                daily_analytics_data.append(daily_record)
            
            if not daily_analytics_data:
                logger.warning("No daily analytics data to insert")
                return
            
            # Calculate stock returns
            daily_analytics_data = self.calculate_stock_returns(daily_analytics_data)
            
            # Remove duplicates and clean data
            daily_df = pd.DataFrame(daily_analytics_data)
            daily_df = daily_df.drop_duplicates(subset=['ticker', 'date'], keep='last')
            daily_df = daily_df.replace([np.inf, -np.inf, np.nan], None)
            daily_analytics_data = daily_df.to_dict('records')
            
            # Clear existing data first
            try:
                self.supabase.table('company_financials_analytics_daily').delete().neq('ticker', '').execute()
            except:
                pass
            
            # Insert in batches
            batch_size = 1000
            for i in range(0, len(daily_analytics_data), batch_size):
                batch = daily_analytics_data[i:i+batch_size]
                try:
                    self.supabase.table('company_financials_analytics_daily').insert(batch).execute()
                    logger.info(f"Inserted daily analytics batch {i//batch_size + 1}/{(len(daily_analytics_data)-1)//batch_size + 1}")
                except Exception as e:
                    logger.error(f"Error inserting daily analytics batch: {e}")
                    
        except Exception as e:
            logger.error(f"Error in daily analytics population: {e}")

    def calculate_stock_returns(self, data: List[Dict]) -> List[Dict]:
        """Calculate stock returns and volatility"""
        df = pd.DataFrame(data)
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values(['ticker', 'date'])
        
        # Calculate 1-day returns
        df['prev_price'] = df.groupby('ticker')['price_usd'].shift(1)
        df['stock_return_1d'] = (df['price_usd'] - df['prev_price']) / df['prev_price']
        
        # Calculate YTD returns (from January 1st of same year)
        df['year'] = df['date'].dt.year
        df['jan_1_price'] = df.groupby(['ticker', 'year'])['price_usd'].transform('first')
        df['stock_return_ytd'] = (df['price_usd'] - df['jan_1_price']) / df['jan_1_price']
        
        # Calculate 1-year returns
        df['price_1y_ago'] = df.groupby('ticker')['price_usd'].shift(252)  # ~252 trading days in a year
        df['stock_return_1y'] = (df['price_usd'] - df['price_1y_ago']) / df['price_1y_ago']
        
        # Calculate 30-day volatility
        df['volatility_30d'] = df.groupby('ticker')['stock_return_1d'].rolling(window=30, min_periods=10).std().reset_index(0, drop=True)
        
        # Clean up intermediate columns
        df = df.drop(['prev_price', 'year', 'jan_1_price', 'price_1y_ago'], axis=1)
        
        # Convert date back to string for JSON serialization
        df['date'] = df['date'].dt.strftime('%Y-%m-%d')
        
        return df.to_dict('records')

    def populate_quarterly_analytics(self):
        """Populate quarterly analytics with fiscal/calendar alignment"""
        logger.info("Populating quarterly analytics...")
        
        # Get financial statements with company info
        query = """
        SELECT 
            c.ticker,
            c.fiscal_year_end_month,
            c.reporting_currency,
            fs.period_end,
            fs.period_type,
            fs.revenue,
            fs.ebitda,
            fs.net_income,
            fs.eps,
            fs.gross_profit,
            fs.operating_income,
            fs.revenue_usd,
            fs.ebitda_usd,
            fs.net_income_usd,
            fs.segment_type,
            fs.segment_name,
            fs.segment_revenue,
            fs.segment_percentage
        FROM financial_statements fs
        JOIN companies c ON fs.company_id = c.id
        WHERE fs.period_type = 'quarterly'
        ORDER BY c.ticker, fs.period_end
        """
        
        try:
            # Use direct table access instead of RPC
            # CRITICAL FIX: Filter for income statements only (they contain revenue/EBITDA)
            all_quarterly_data = []
            page_size = 1000
            offset = 0
            
            while True:
                result = self.supabase.table('mv_financials_simple').select(
                    "ticker, period_end, revenue, ebitda, net_income, eps, gross_profit, operating_income"
                ).eq('statement_type', 'income').range(offset, offset + page_size - 1).execute()
                
                if not result.data:
                    break
                    
                all_quarterly_data.extend(result.data)
                logger.info(f"Loaded quarterly financial batch: {len(result.data)} records (total: {len(all_quarterly_data)})")
                
                if len(result.data) < page_size:
                    break
                    
                offset += page_size
            
            if not all_quarterly_data:
                logger.warning("No financial data found")
                return
                
            result = type('obj', (object,), {'data': all_quarterly_data})()
            logger.info(f"Total quarterly financial data loaded: {len(all_quarterly_data)} records")
                
            df = pd.DataFrame(result.data)
            
            # Merge with companies data for fiscal year info
            df = df.merge(
                self.companies_data[['ticker', 'fiscal_year_end_month', 'reporting_currency']], 
                on='ticker', 
                how='left'
            )
            
            quarterly_data = []
            
            for _, row in df.iterrows():
                ticker = row['ticker']
                period_end = row['period_end']
                fiscal_year_end = row['fiscal_year_end_month'] or 12
                
                # Calculate fiscal quarter
                period_date = pd.to_datetime(period_end)
                quarter_num = ((period_date.month - fiscal_year_end - 1) % 12) // 3 + 1
                fiscal_quarter = f"Q{quarter_num}"
                fiscal_period = f"{period_date.year}-FY-{fiscal_quarter}"
                
                # Calculate calendar quarter
                calendar_quarter = self.fiscal_to_calendar_quarter(period_end, fiscal_year_end)
                
                # Convert to USD
                reporting_currency = row['reporting_currency'] or 'USD'
                fx_rate = self.fx_rates.get(reporting_currency, 1.0)
                
                quarterly_record = {
                    'ticker': ticker,
                    'period_end': str(period_end) if pd.notna(period_end) else None,
                    'fiscal_quarter': fiscal_quarter,
                    'fiscal_period': fiscal_period,
                    'calendar_quarter': calendar_quarter,
                    'revenue_original': row['revenue'],
                    'revenue_usd': row['revenue'] * fx_rate if row['revenue'] else None,
                    'ebitda_original': row['ebitda'],
                    'ebitda_usd': row['ebitda'] * fx_rate if row['ebitda'] else None,
                    'net_income_original': row['net_income'],
                    'net_income_usd': row['net_income'] * fx_rate if row['net_income'] else None,
                    'eps_original': row['eps'],
                    'eps_usd': row['eps'] * fx_rate if row['eps'] else None,
                    'reporting_currency': reporting_currency,
                    # Calculate margins
                    'ebitda_margin': row['ebitda'] / row['revenue'] if (row['ebitda'] and row['revenue']) else None,
                    'net_margin': row['net_income'] / row['revenue'] if (row['net_income'] and row['revenue']) else None,
                    'gross_margin': row['gross_profit'] / row['revenue'] if (row['gross_profit'] and row['revenue']) else None,
                }
                
                quarterly_data.append(quarterly_record)
            
            # Calculate growth rates
            quarterly_data = self.calculate_growth_rates(quarterly_data)
            
            # Remove duplicates based on primary key (ticker, period_end)
            quarterly_df = pd.DataFrame(quarterly_data)
            quarterly_df = quarterly_df.drop_duplicates(subset=['ticker', 'period_end'], keep='last')
            
            # Final cleanup of NaN and infinite values
            quarterly_df = quarterly_df.replace([np.inf, -np.inf, np.nan], None)
            
            quarterly_data = quarterly_df.to_dict('records')
            
            # Clear existing data first
            try:
                self.supabase.table('company_financials_analytics_quarterly').delete().neq('ticker', '').execute()
            except:
                pass  # Table might be empty
            
            # Insert in batches
            batch_size = 500
            for i in range(0, len(quarterly_data), batch_size):
                batch = quarterly_data[i:i+batch_size]
                try:
                    self.supabase.table('company_financials_analytics_quarterly').insert(batch).execute()
                    logger.info(f"Inserted quarterly batch {i//batch_size + 1}/{(len(quarterly_data)-1)//batch_size + 1}")
                except Exception as e:
                    logger.error(f"Error inserting quarterly batch: {e}")
                    
        except Exception as e:
            logger.error(f"Error in quarterly analytics population: {e}")

    def calculate_growth_rates(self, data: List[Dict]) -> List[Dict]:
        """Calculate YoY and QoQ growth rates"""
        df = pd.DataFrame(data)
        df['period_end'] = pd.to_datetime(df['period_end'])
        df = df.sort_values(['ticker', 'period_end'])
        
        # Calculate YoY growth (4 quarters ago)
        df['revenue_growth_yoy'] = df.groupby('ticker')['revenue_usd'].pct_change(periods=4, fill_method=None)
        df['ebitda_growth_yoy'] = df.groupby('ticker')['ebitda_usd'].pct_change(periods=4, fill_method=None)
        
        # Calculate QoQ growth (1 quarter ago)
        df['revenue_growth_qoq'] = df.groupby('ticker')['revenue_usd'].pct_change(periods=1, fill_method=None)
        df['ebitda_growth_qoq'] = df.groupby('ticker')['ebitda_usd'].pct_change(periods=1, fill_method=None)
        
        # Convert datetime back to strings for JSON serialization
        df['period_end'] = df['period_end'].dt.strftime('%Y-%m-%d')
        
        # Replace NaN and infinite values with None for JSON serialization
        df = df.replace([np.inf, -np.inf, np.nan], None)
        
        return df.to_dict('records')

    def populate_annual_analytics(self):
        """Populate annual analytics with strategic metrics"""
        logger.info("Populating annual analytics...")
        
        # Get quarterly data and aggregate to annual
        result = self.supabase.table('company_financials_analytics_quarterly').select("*").execute()
        
        if not result.data:
            logger.warning("No quarterly data found for annual aggregation")
            return
            
        df = pd.DataFrame(result.data)
        df['period_end'] = pd.to_datetime(df['period_end'])
        df['calendar_year'] = df['calendar_quarter'].str[:4].astype(int)
        
        # Aggregate to annual
        annual_agg = df.groupby(['ticker', 'calendar_year']).agg({
            'revenue_usd': 'sum',
            'ebitda_usd': 'sum', 
            'net_income_usd': 'sum',
            'ebitda_margin': 'mean',
            'net_margin': 'mean',
        }).reset_index()
        
        # Calculate annual growth rates
        annual_agg = annual_agg.sort_values(['ticker', 'calendar_year'])
        annual_agg['revenue_growth_yoy'] = annual_agg.groupby('ticker')['revenue_usd'].pct_change(fill_method=None)
        annual_agg['ebitda_growth_yoy'] = annual_agg.groupby('ticker')['ebitda_usd'].pct_change(fill_method=None)
        
        # Prepare data for insertion
        annual_data = []
        for _, row in annual_agg.iterrows():
            annual_record = {
                'ticker': row['ticker'],
                'calendar_year': row['calendar_year'],
                'fiscal_year': row['calendar_year'],  # Simplified for now
                'annual_revenue_usd': row['revenue_usd'],
                'annual_ebitda_usd': row['ebitda_usd'],
                'annual_net_income_usd': row['net_income_usd'],
                'avg_ebitda_margin': row['ebitda_margin'],
                'avg_net_margin': row['net_margin'],
                'revenue_growth_yoy': row['revenue_growth_yoy'],
                'ebitda_growth_yoy': row['ebitda_growth_yoy'],
            }
            annual_data.append(annual_record)
        
        # Clean up NaN and infinite values
        annual_df = pd.DataFrame(annual_data)
        annual_df = annual_df.replace([np.inf, -np.inf, np.nan], None)
        annual_data = annual_df.to_dict('records')
        
        # Insert data
        try:
            self.supabase.table('company_financials_analytics_annual').upsert(annual_data).execute()
            logger.info(f"Inserted {len(annual_data)} annual records")
        except Exception as e:
            logger.error(f"Error inserting annual data: {e}")

    def run_etl(self):
        """Run complete ETL process"""
        logger.info("Starting TDB ETL process...")
        
        try:
            # Load reference data
            self.load_reference_data()
            
            # Populate speed tables
            self.populate_market_data_daily()
            self.populate_daily_analytics()
            self.populate_quarterly_analytics()  
            self.populate_annual_analytics()
            
            logger.info("ETL process completed successfully!")
            
        except Exception as e:
            logger.error(f"ETL process failed: {e}")
            raise

def main():
    """Main execution"""
    etl = TDBETLProcessor()
    etl.run_etl()

if __name__ == "__main__":
    main()