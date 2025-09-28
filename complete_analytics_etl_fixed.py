import logging
import pandas as pd
import numpy as np
from collections import defaultdict
from supabase import create_client

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s:%(name)s:%(message)s')
logger = logging.getLogger(__name__)

SUPABASE_URL = 'https://oszqfdvozfojbvunerdw.supabase.co'
SUPABASE_KEY = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4'

def get_supabase():
    return create_client(SUPABASE_URL, SUPABASE_KEY)

def safe_float(value):
    """Safely convert value to float, handling inf/nan"""
    try:
        if value is None or pd.isna(value):
            return None
        float_val = float(value)
        if np.isinf(float_val) or np.isnan(float_val):
            return None
        return float_val
    except (ValueError, TypeError):
        return None

def deduplicate_analytics_records(records):
    """
    Deduplicate analytics records by (ticker, date) key.
    Keep the record with the most recent financial_data_as_of_date.
    """
    logger.info(f"Deduplicating {len(records)} analytics records...")
    
    # Group records by (ticker, date) key
    grouped = defaultdict(list)
    for record in records:
        key = (record['ticker'], record['date'])
        grouped[key].append(record)
    
    # For each group, keep the record with most recent financial data
    deduplicated = []
    duplicates_found = 0
    
    for key, group_records in grouped.items():
        if len(group_records) == 1:
            # No duplicates for this key
            deduplicated.append(group_records[0])
        else:
            # Multiple records for same (ticker, date) - keep most recent financial data
            duplicates_found += len(group_records) - 1
            
            # Sort by financial_data_as_of_date (most recent first)
            group_records.sort(
                key=lambda x: pd.to_datetime(x['financial_data_as_of_date']), 
                reverse=True
            )
            
            # Keep the most recent
            deduplicated.append(group_records[0])
    
    logger.info(f"✅ Deduplication complete:")
    logger.info(f"   Original records: {len(records)}")
    logger.info(f"   Duplicates removed: {duplicates_found}")
    logger.info(f"   Final unique records: {len(deduplicated)}")
    
    return deduplicated

def validate_batch_for_duplicates(batch):
    """
    Validate that a batch has no duplicate (ticker, date) combinations.
    """
    keys = set()
    duplicates = []
    
    for record in batch:
        key = (record['ticker'], record['date'])
        if key in keys:
            duplicates.append(key)
        keys.add(key)
    
    if duplicates:
        logger.warning(f"⚠️  Batch contains {len(duplicates)} duplicate keys: {duplicates[:5]}")
        return False
    
    return True

class CompleteAnalyticsETLFixed:
    def __init__(self):
        self.supabase = get_supabase()
        self.companies_map = {}
    
    def process_all_companies(self):
        logger.info("="*80)
        logger.info("FIXED COMPLETE ANALYTICS ETL - WITH DEDUPLICATION")
        logger.info("="*80)
        
        # Load companies mapping
        logger.info("Loading companies mapping...")
        companies = self.supabase.table('companies').select('id, ticker').execute()
        for company in companies.data:
            self.companies_map[company['id']] = company['ticker']
        logger.info(f"Loaded {len(self.companies_map)} company mappings")
        
        # Load market data
        logger.info("Loading market data...")
        all_market = []
        offset = 0
        
        while True:
            batch = self.supabase.table('market_data_daily').select('*').range(offset, offset + 999).execute()
            if not batch.data:
                break
            all_market.extend(batch.data)
            offset += 1000
            if offset % 10000 == 0:
                logger.info(f"  Loaded {len(all_market)} market records...")
        
        logger.info(f"Total market data: {len(all_market)} records")
        
        # Convert to DataFrame
        market_df = pd.DataFrame(all_market)
        market_df['date'] = pd.to_datetime(market_df['date'])
        
        # Load financial data
        logger.info("Loading financial data...")
        all_financials = []
        offset = 0
        
        while True:
            batch = self.supabase.table('financial_statements').select('*').eq('statement_type', 'income').range(offset, offset + 999).execute()
            if not batch.data:
                break
            all_financials.extend(batch.data)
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
                        'price_usd': safe_float(price),
                        'market_cap_usd': safe_float(market_cap),
                        'pe_ratio': safe_float(pe_ratio),
                        'ev_ebitda': safe_float(ev_ebitda),
                        'ltm_revenue_pit': safe_float(revenue),
                        'ltm_ebitda_pit': safe_float(ebitda),
                        'ltm_net_income_pit': safe_float(net_income),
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
        
        # 🔧 CRITICAL FIX: Deduplicate records before database insert
        if analytics_records:
            logger.info("\\n🔧 DEDUPLICATING RECORDS...")
            analytics_records = deduplicate_analytics_records(analytics_records)
            
            logger.info("\\nInserting deduplicated analytics records...")
            batch_size = 500
            total_inserted = 0
            total_errors = 0
            
            for i in range(0, len(analytics_records), batch_size):
                batch = analytics_records[i:i+batch_size]
                
                # Validate batch for duplicates
                if not validate_batch_for_duplicates(batch):
                    logger.error(f"Batch {i//batch_size + 1} contains duplicates - skipping")
                    continue
                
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
                    logger.error(f"Error inserting batch {i//batch_size + 1}: {str(e)[:200]}")
                    total_errors += 1
                    
                    # If we get the same duplicate error, stop processing
                    if 'cannot affect row a second time' in str(e):
                        logger.error("Still getting duplicate errors after deduplication - stopping")
                        break
            
            logger.info(f"\\n✅ FIXED ANALYTICS ETL COMPLETE!")
            logger.info(f"   Total records processed: {len(analytics_records)}")
            logger.info(f"   Records successfully inserted: {total_inserted}")
            logger.info(f"   Batch errors encountered: {total_errors}")
            logger.info(f"   Companies with analytics: {companies_processed}")
        
        return companies_processed

def main():
    etl = CompleteAnalyticsETLFixed()
    result = etl.process_all_companies()
    
    # Final verification
    supabase = get_supabase()
    analytics_tickers = set()
    offset = 0
    
    while True:
        batch = supabase.table('company_financials_analytics_daily').select('ticker').range(offset, offset + 999).execute()
        if not batch.data:
            break
        for record in batch.data:
            analytics_tickers.add(record['ticker'])
        offset += 1000
        if len(batch.data) < 1000:
            break
    
    logger.info(f"\\n📊 FINAL VERIFICATION:")
    logger.info(f"   Unique companies in analytics: {len(analytics_tickers)}")
    logger.info(f"   Target coverage: 400 companies")
    logger.info(f"   Success rate: {len(analytics_tickers)/400*100:.1f}%")

if __name__ == "__main__":
    main()