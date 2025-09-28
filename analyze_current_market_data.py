#!/usr/bin/env python3
"""
Analyze current market data storage and price chart capabilities
"""

from supabase import create_client, Client
import pandas as pd

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

def connect_to_database():
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        return supabase
    except Exception as e:
        print(f"❌ Failed to connect: {e}")
        return None

def check_current_price_data(supabase):
    """Check where current prices are stored"""
    
    print("=" * 80)
    print("CURRENT PRICE DATA ANALYSIS")
    print("=" * 80)
    
    # Check companies table for current prices
    try:
        print("\n🔍 Checking companies table for price data...")
        result = supabase.table('companies').select("ticker, name, price, mkt_cap, vol_avg").execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            
            # Price data availability
            has_price = df['price'].notna().sum()
            has_mkt_cap = df['mkt_cap'].notna().sum()
            has_volume = df['vol_avg'].notna().sum()
            
            print(f"   Companies with current price: {has_price}/{len(df)}")
            print(f"   Companies with market cap: {has_mkt_cap}/{len(df)}")
            print(f"   Companies with volume data: {has_volume}/{len(df)}")
            
            # Show sample current prices
            print("\n📊 Sample Current Prices:")
            price_data = df[df['price'].notna()][['ticker', 'price', 'mkt_cap']].head(10)
            for _, row in price_data.iterrows():
                price = f"${row['price']:.2f}" if pd.notna(row['price']) else "N/A"
                mkt_cap = f"${row['mkt_cap']/1e9:.1f}B" if pd.notna(row['mkt_cap']) else "N/A"
                print(f"   • {row['ticker']}: {price} (Market Cap: {mkt_cap})")
        
    except Exception as e:
        print(f"❌ Error checking companies table: {e}")

def check_ltm_view_prices(supabase):
    """Check v_ltm_metrics_simple for price data"""
    
    print("\n🔍 Checking v_ltm_metrics_simple for price data...")
    
    try:
        result = supabase.table('v_ltm_metrics_simple').select("ticker, price, mkt_cap, vol_avg").execute()
        
        if result.data:
            df = pd.DataFrame(result.data)
            
            has_price = df['price'].notna().sum()
            has_mkt_cap = df['mkt_cap'].notna().sum()
            
            print(f"   Companies with price in LTM view: {has_price}/{len(df)}")
            print(f"   Companies with market cap: {has_mkt_cap}/{len(df)}")
            
            # Show sample
            print("\n📈 Sample from LTM view:")
            price_data = df[df['price'].notna()][['ticker', 'price', 'mkt_cap']].head(5)
            for _, row in price_data.iterrows():
                price = f"${row['price']:.2f}" if pd.notna(row['price']) else "N/A"
                mkt_cap = f"${row['mkt_cap']/1e9:.1f}B" if pd.notna(row['mkt_cap']) else "N/A"
                print(f"   • {row['ticker']}: {price} (Market Cap: {mkt_cap})")
        
    except Exception as e:
        print(f"❌ Error checking LTM view: {e}")

def check_historical_price_storage(supabase):
    """Check for any historical price data storage"""
    
    print("\n🔍 Searching for historical price data...")
    
    # Try various possible table names for market data
    possible_market_tables = [
        'market_data',
        'stock_prices', 
        'daily_prices',
        'price_history',
        'market_history',
        'stock_data'
    ]
    
    found_market_tables = []
    
    for table_name in possible_market_tables:
        try:
            result = supabase.table(table_name).select("*").limit(3).execute()
            if result.data:
                print(f"\n✅ FOUND: {table_name}")
                found_market_tables.append(table_name)
                
                # Analyze structure
                sample = result.data[0]
                columns = list(sample.keys())
                print(f"   Columns: {', '.join(columns)}")
                
                # Sample data
                print("   Sample records:")
                for record in result.data[:2]:
                    print(f"     {record}")
                
        except Exception as e:
            continue
    
    if not found_market_tables:
        print("   ❌ No dedicated historical market data tables found")
    
    return found_market_tables

def analyze_price_chart_capability(supabase):
    """Analyze current capability to generate price charts"""
    
    print("\n" + "=" * 80)
    print("PRICE CHART CAPABILITY ANALYSIS")
    print("=" * 80)
    
    print("\n📊 CURRENT STATE:")
    print("   ✅ Point-in-time prices: Available in companies & LTM view")
    print("   ❌ Historical prices: No dedicated storage found")
    print("   ❌ OHLCV data: Not available for candlestick charts")
    print("   ❌ Volume history: Only current average volume")
    
    print("\n📈 CHART TYPES CURRENTLY POSSIBLE:")
    print("   ✅ Current price comparisons (bar charts)")
    print("   ✅ Market cap comparisons") 
    print("   ❌ Price performance over time")
    print("   ❌ Stock price trend charts")
    print("   ❌ Volume analysis charts")
    print("   ❌ Technical analysis charts")
    
    print("\n🔧 TO ENABLE PRICE CHARTS, YOU NEED:")
    print("   1. market_data_daily table with historical prices")
    print("   2. Daily data loading process")
    print("   3. OHLCV (Open, High, Low, Close, Volume) data")
    
def check_web_app_endpoints(supabase):
    """Check what the current web app can do with market data"""
    
    print("\n" + "=" * 80)
    print("CURRENT WEB APP CAPABILITIES")
    print("=" * 80)
    
    # From our earlier exploration, we know about the Express server
    print("\n🌐 Current API Endpoints (from server.js):")
    print("   • /api/companies - Get company list with current prices")
    print("   • /api/charts/peer-comparison - Compare companies (uses LTM data)")
    print("   • /api/charts/historical-trends - Historical financials (not prices)")
    
    print("\n📊 Current Chart Types:")
    print("   ✅ Financial metrics over time (revenue, EBITDA trends)")
    print("   ✅ Company comparisons (bar charts)")
    print("   ❌ Stock price charts (no historical data)")
    print("   ❌ Market performance charts")

def main():
    print("=" * 80)
    print("MARKET DATA & PRICE CHART ANALYSIS")
    print("=" * 80)
    
    supabase = connect_to_database()
    if not supabase:
        return
    
    # Check current price data sources
    check_current_price_data(supabase)
    check_ltm_view_prices(supabase)
    
    # Check for historical data
    found_tables = check_historical_price_storage(supabase)
    
    # Analyze capabilities
    analyze_price_chart_capability(supabase)
    check_web_app_endpoints(supabase)
    
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()