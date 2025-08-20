import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime, timedelta
from supabase import create_client
import numpy as np
import os

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def create_forward_pe_chart(ticker, company_id, save_dir='charts'):
    """Create rolling forward P/E chart for a company"""
    
    print(f"  Creating Forward P/E chart for {ticker}...", end='')
    
    # Get analyst estimates
    estimates = supabase.table('analyst_estimates') \
        .select('estimate_date, period_end, estimated_eps_avg') \
        .eq('company_id', company_id) \
        .order('estimate_date', desc=False) \
        .execute()
    
    # Get market data for stock prices
    market_data = supabase.table('market_data') \
        .select('date, close') \
        .eq('company_id', company_id) \
        .gte('date', '2020-01-01') \
        .order('date', desc=False) \
        .execute()
    
    if not estimates.data or not market_data.data:
        print(" ⚠️ Insufficient data")
        return False
    
    # Create estimate lookup by date
    estimates_by_date = {}
    for est in estimates.data:
        est_date = est['estimate_date']
        eps_avg = est['estimated_eps_avg']
        if eps_avg and eps_avg > 0:
            estimates_by_date[est_date] = eps_avg
    
    if not estimates_by_date:
        print(" ⚠️ No valid EPS estimates")
        return False
    
    # Calculate forward P/E for each trading day
    dates = []
    forward_pe_values = []
    stock_prices = []
    
    for price_data in market_data.data:
        date_str = price_data['date']
        stock_price = price_data['close']
        
        # Find the most recent estimate available on this date
        relevant_eps = None
        for est_date in sorted(estimates_by_date.keys(), reverse=True):
            if est_date <= date_str:
                relevant_eps = estimates_by_date[est_date]
                break
        
        if relevant_eps and relevant_eps > 0:
            forward_pe = stock_price / relevant_eps
            
            # Filter outliers
            if 0 < forward_pe < 200:
                dates.append(datetime.strptime(date_str, '%Y-%m-%d'))
                forward_pe_values.append(forward_pe)
                stock_prices.append(stock_price)
    
    if len(dates) < 50:
        print(f" ⚠️ Insufficient data points ({len(dates)})")
        return False
    
    # Create chart
    fig, ax = plt.subplots(figsize=(12, 6))
    
    ax.plot(dates, forward_pe_values, color='#1f77b4', linewidth=1.5, alpha=0.9)
    ax.set_ylabel('Forward P/E (NTM)', fontweight='bold')
    ax.set_xlabel('Date', fontweight='bold')
    ax.set_title(f'{ticker} - Rolling Forward P/E (Next Twelve Months)', fontweight='bold', fontsize=14)
    ax.grid(True, alpha=0.3)
    
    # Add average line
    avg_pe = np.mean(forward_pe_values)
    ax.axhline(y=avg_pe, color='red', linestyle='--', alpha=0.7, linewidth=1.5)
    ax.text(dates[0], avg_pe + 0.5, f'Avg: {avg_pe:.1f}x', 
             color='red', fontweight='bold', fontsize=9)
    
    # Set reasonable y-axis limits
    y_min = max(0, np.percentile(forward_pe_values, 5) - 2)
    y_max = min(100, np.percentile(forward_pe_values, 95) + 2)
    ax.set_ylim(y_min, y_max)
    
    plt.xticks(rotation=45)
    plt.tight_layout()
    
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    filename = f'{save_dir}/{ticker}_forward_pe.png'
    plt.savefig(filename, dpi=200, bbox_inches='tight')
    plt.close()
    
    print(f" ✅ Range: {min(forward_pe_values):.1f}x-{max(forward_pe_values):.1f}x, Avg: {avg_pe:.1f}x")
    
    return True

print("📊 CREATING ROLLING FORWARD P/E CHARTS FOR ALL COMPANIES")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Companies with analyst estimates
target_companies = ['AAPL', 'AMZN', 'BA', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                   'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

success_count = 0
failed_tickers = []

for ticker in target_companies:
    if ticker in companies:
        company_id = companies[ticker]
        
        if create_forward_pe_chart(ticker, company_id):
            success_count += 1
        else:
            failed_tickers.append(ticker)
    else:
        print(f"  {ticker}: ❌ Not found in database")
        failed_tickers.append(ticker)

print(f"\n{'=' * 80}")
print(f"✅ Forward P/E Charts Created: {success_count}/{len(target_companies)}")

if failed_tickers:
    print(f"❌ Failed: {', '.join(failed_tickers)}")

# Create comparison chart
print(f"\n📊 Creating Forward P/E comparison chart...")

# Get current forward P/E for all companies
current_forward_pe = {}

for ticker in target_companies:
    if ticker in companies:
        company_id = companies[ticker]
        
        # Get current stock price
        company_info = supabase.table('companies') \
            .select('price') \
            .eq('ticker', ticker) \
            .single() \
            .execute()
        
        # Get most recent analyst estimate
        latest_estimate = supabase.table('analyst_estimates') \
            .select('estimated_eps_avg') \
            .eq('company_id', company_id) \
            .order('estimate_date', desc=True) \
            .limit(1) \
            .execute()
        
        if (company_info.data and company_info.data['price'] and 
            latest_estimate.data and latest_estimate.data[0]['estimated_eps_avg']):
            
            price = company_info.data['price']
            eps = latest_estimate.data[0]['estimated_eps_avg']
            
            if eps > 0:
                forward_pe = price / eps
                current_forward_pe[ticker] = forward_pe

# Create comparison chart
if current_forward_pe:
    fig, ax = plt.subplots(figsize=(14, 8))
    
    tickers = sorted(current_forward_pe.keys())
    pe_values = [current_forward_pe[t] for t in tickers]
    
    bars = ax.bar(range(len(tickers)), pe_values, color='steelblue', alpha=0.8)
    ax.set_xticks(range(len(tickers)))
    ax.set_xticklabels(tickers, rotation=45, ha='right')
    ax.set_ylabel('Forward P/E (NTM)', fontweight='bold')
    ax.set_title('Current Forward P/E Ratios - All Companies', fontweight='bold', fontsize=14)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Add value labels
    for bar, val in zip(bars, pe_values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, 
                f'{val:.1f}x', ha='center', va='bottom', fontsize=9)
    
    # Add average line
    avg_pe = np.mean(pe_values)
    ax.axhline(y=avg_pe, color='red', linestyle='--', alpha=0.7)
    ax.text(len(tickers) - 1, avg_pe + 1, f'Avg: {avg_pe:.1f}x', 
             color='red', fontweight='bold')
    
    plt.tight_layout()
    plt.savefig('charts/Forward_PE_Comparison.png', dpi=300, bbox_inches='tight')
    
    print(f"   ✅ Comparison chart saved")
    
    # Show summary
    print(f"\n📊 FORWARD P/E SUMMARY:")
    print(f"   Companies with Forward P/E: {len(current_forward_pe)}")
    print(f"   Range: {min(pe_values):.1f}x - {max(pe_values):.1f}x")
    print(f"   Average: {avg_pe:.1f}x")
    print(f"   Median: {np.median(pe_values):.1f}x")

print(f"\n✅ ALL FORWARD P/E ANALYSIS COMPLETE!")
print("Charts saved in 'charts' directory")
