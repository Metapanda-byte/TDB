#!/usr/bin/env python3
"""
Complete Analytics ETL - Process all 400 companies with financial data
Works directly with financial_statements table instead of mv_financials_simple
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
import pandas as pd
from datetime import datetime
import logging
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CompleteAnalyticsETL:
    def __init__(self):
        self.supabase = get_supabase()
        self.companies_map = {}
        self.ticker_to_company = {}
        
    def load_companies_mapping(self):
        """Load company ID to ticker mapping"""
        logger.info("Loading companies mapping...")
        companies = self.supabase.table('companies').select('id, ticker').execute()
        
        for company in companies.data:
            self.companies_map[company['id']] = company['ticker']
            self.ticker_to_company[company['ticker']] = company['id']
        
        logger.info(f"Loaded {len(self.companies_map)} company mappings")
    
    def process_all_companies(self):
        """Process analytics for all companies with financial data"""
        logger.info("=" * 80)
        logger.info("COMPLETE ANALYTICS ETL - ALL 400 COMPANIES")
        logger.info("=" * 80)
        
        # Load mappings
        self.load_companies_mapping()
        
        # Load all market data with pagination
        logger.info("Loading market data...")
        all_market_data = []
        offset = 0
        
        while True:
            batch = self.supabase.table('market_data_daily').select('*').range(offset, offset + 999).execute()
            if not batch.data:
                break
            all_market_data.extend(batch.data)
            if len(batch.data) < 1000:
                break
            offset += 1000
            if offset % 10000 == 0:
                logger.info(f"  Loaded {len(all_market_data)} market records...")
        
        market_df = pd.DataFrame(all_market_data)
        market_df['date'] = pd.to_datetime(market_df['date'])
        logger.info(f"Total market data: {len(market_df)} records")
        
        # Load all financial data with pagination
        logger.info("Loading financial data...")
        all_financials = []
        offset = 0
        
        while True:
            batch = self.supabase.table('financial_statements').select('*').eq('statement_type', 'income').range(offset, offset + 999).execute()
            if not batch.data:
                break
            all_financials.extend(batch.data)
            if len(batch.data) < 1000:
                break
            offset += 1000
        
        logger.info(f"Total financial records: {len(all_financials)}")
        
        # Transform financial data to ticker-based
        logger.info("Transforming financial data...")
        financials_by_ticker = {}
        
        for record in all_financials:
            company_id = record['company_id']
            ticker = self.companies_map.get(company_id)
            
            if not ticker:
                continue
            
            if ticker not in financials_by_ticker:
                financials_by_ticker[ticker] = []
            
            # Extract metrics from data field
            data = record.get('data', {})
            
            fin_record = {
                'ticker': ticker,
                'period_end': pd.to_datetime(record.get('period_end')),
                'revenue': data.get('revenue'),
                'ebitda': data.get('ebitda'),
                'net_income': data.get('netIncome'),
                'total_debt': data.get('totalDebt'),
                'cash': data.get('cashAndCashEquivalents'),
                'shares_outstanding': data.get('weightedAverageShsOut')
            }
            
            financials_by_ticker[ticker].append(fin_record)
        
        logger.info(f"Companies with financials: {len(financials_by_ticker)}")
        
        # Process analytics for each company
        analytics_records = []
        companies_processed = 0
        
        for ticker in financials_by_ticker:
            try:
                ticker_market = market_df[market_df['ticker'] == ticker].sort_values('date')
                
                if ticker_market.empty:
                    continue
                
                ticker_financials = pd.DataFrame(financials_by_ticker[ticker])
                ticker_financials = ticker_financials.sort_values('period_end')
                
                # For each market date, calculate point-in-time metrics
                for _, market_row in ticker_market.iterrows():
                    market_date = market_row['date']
                    price = market_row['close_usd']
                    
                    if not price or pd.isna(price):
                        continue
                    
                    # Get most recent financial data before this date
                    available_fins = ticker_financials[ticker_financials['period_end'] <= market_date]
                    
                    if available_fins.empty:
                        continue
                    
                    # Get most recent data
                    latest_fin = available_fins.iloc[-1]
                    
                    # Calculate metrics
                    revenue = latest_fin.get('revenue')
                    ebitda = latest_fin.get('ebitda')
                    net_income = latest_fin.get('net_income')
                    shares = latest_fin.get('shares_outstanding')
                    
                    # Adjust shares if needed
                    if shares and shares < 1000:
                        shares = shares * 1000000
                    
                    market_cap = price * shares if shares else None
                    
                    # Calculate ratios
                    pe_ratio = market_cap / net_income if (market_cap and net_income and net_income > 0) else None
                    ev_ebitda = market_cap / ebitda if (market_cap and ebitda and ebitda > 0) else None
                    
                    # Create analytics record
                    analytics_record = {
                        'ticker': ticker,
                        'date': str(market_date.date()),
                        'price_usd': float(price),
                        'market_cap_usd': float(market_cap) if market_cap else None,
                        'pe_ratio': float(pe_ratio) if pe_ratio else None,
                        'ev_ebitda': float(ev_ebitda) if ev_ebitda else None,
                        'ltm_revenue_pit': float(revenue) if revenue else None,
                        'ltm_ebitda_pit': float(ebitda) if ebitda else None,
                        'ltm_net_income_pit': float(net_income) if net_income else None,
                        'financial_data_as_of_date': str(latest_fin['period_end'].date())
                    }
                    
                    analytics_records.append(analytics_record)
                
                companies_processed += 1
                
                if companies_processed % 25 == 0:
                    logger.info(f"Processed {companies_processed}/{len(financials_by_ticker)} companies...")
                    logger.info(f"  Generated {len(analytics_records)} analytics records so far")
                
            except Exception as e:
                logger.error(f"Error processing {ticker}: {str(e)}")
                continue
        
        logger.info(f"\\nTotal analytics records generated: {len(analytics_records)}")
        logger.info(f"Companies processed: {companies_processed}")
        
        # Insert analytics records in batches
        if analytics_records:
            logger.info("\\nInserting analytics records...")
            batch_size = 500
            total_inserted = 0
            
            for i in range(0, len(analytics_records), batch_size):
                batch = analytics_records[i:i+batch_size]
                try:
                    result = self.supabase.table('company_financials_analytics_daily').upsert(
                        batch,
                        on_conflict='ticker,date'
                    ).execute()
                    if result.data:
                        total_inserted += len(result.data)
                        if (i // batch_size + 1) % 10 == 0:
                            logger.info(f"  Inserted {total_inserted} records...")
                except Exception as e:
                    logger.error(f"Error inserting batch: {str(e)[:100]}")
            
            logger.info(f"\\n✅ ANALYTICS ETL COMPLETE!")
            logger.info(f"   Total records inserted: {total_inserted}")
            logger.info(f"   Companies with analytics: {companies_processed}")
        
        return companies_processed

def main():
    etl = CompleteAnalyticsETL()
    result = etl.process_all_companies()
    
    # Final check
    supabase = get_supabase()
    analytics_tickers = set()
    offset = 0
    
    while True:
        batch = supabase.table('company_financials_analytics_daily').select('ticker').range(offset, offset + 999).execute()
        if not batch.data:
            break
        for record in batch.data:
            analytics_tickers.add(record['ticker'])
        if len(batch.data) < 1000:
            break
        offset += 1000
    
    print(f"\\n🎯 FINAL RESULT: {len(analytics_tickers)}/500 companies have analytics data")
    
    if len(analytics_tickers) >= 400:
        print("🎉 TRUE 10/10 COMPLETENESS ACHIEVED FOR 400+ COMPANIES!")
    elif len(analytics_tickers) >= 200:
        print("✅ GOOD PROGRESS - 200+ companies with complete analytics!")

if __name__ == "__main__":
    main()