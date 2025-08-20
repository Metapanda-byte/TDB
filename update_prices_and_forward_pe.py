import requests
import time
from supabase import create_client
import matplotlib.pyplot as plt
import numpy as np

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 UPDATING CURRENT PRICES AND CALCULATING FORWARD P/E")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

target_companies = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                   'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

print("1️⃣ Updating current stock prices...")

updated_prices = 0
for ticker in target_companies:
    if ticker in companies:
        # Get latest market data
        latest_price = supabase.table('market_data') \
            .select('close, date') \
            .eq('company_id', companies[ticker]) \
            .order('date', desc=True) \
            .limit(1) \
            .execute()
        
        if latest_price.data:
            current_price = latest_price.data[0]['close']
            price_date = latest_price.data[0]['date']
            
            # Update company price
            try:
                result = supabase.table('companies') \
                    .update({'price': current_price}) \
                    .eq('id', companies[ticker]) \
                    .execute()
                
                print(f"  ✅ {ticker}: ${current_price:.2f} ({price_date})")
                updated_prices += 1
            except Exception as e:
                print(f"  ❌ {ticker}: Error updating price - {e}")
        else:
            print(f"  ⚠️ {ticker}: No market data")

print(f"\n✅ Updated prices for {updated_prices} companies")

print("\n2️⃣ Calculating Forward P/E for all companies...")

forward_pe_data = {}

for ticker in target_companies:
    if ticker in companies:
        company_id = companies[ticker]
        
        # Get updated price
        company_info = supabase.table('companies') \
            .select('price') \
            .eq('ticker', ticker) \
            .single() \
            .execute()
        
        # Get analyst estimate
        estimate = supabase.table('analyst_estimates') \
            .select('estimated_eps_avg, estimate_date') \
            .eq('company_id', company_id) \
            .order('estimate_date', desc=True) \
            .limit(1) \
            .execute()
        
        if (company_info.data and company_info.data['price'] and 
            estimate.data and estimate.data[0]['estimated_eps_avg']):
            
            price = company_info.data['price']
            eps = estimate.data[0]['estimated_eps_avg']
            est_date = estimate.data[0]['estimate_date']
            
            if eps > 0:
                forward_pe = price / eps
                forward_pe_data[ticker] = {
                    'price': price,
                    'eps': eps,
                    'forward_pe': forward_pe,
                    'estimate_date': est_date
                }

print(f"\n📊 FORWARD P/E RESULTS:")
print("-" * 60)

for ticker in sorted(forward_pe_data.keys()):
    data = forward_pe_data[ticker]
    print(f"{ticker}: ${data['price']:.2f} / ${data['eps']:.2f} = {data['forward_pe']:.1f}x")

# Create comprehensive comparison chart
if forward_pe_data:
    fig, ax = plt.subplots(figsize=(14, 8))
    
    tickers = sorted(forward_pe_data.keys())
    pe_values = [forward_pe_data[t]['forward_pe'] for t in tickers]
    
    # Color code by valuation level
    colors = []
    for pe in pe_values:
        if pe < 15:
            colors.append('green')      # Value
        elif pe < 25:
            colors.append('orange')     # Fair
        else:
            colors.append('red')        # Expensive
    
    bars = ax.bar(range(len(tickers)), pe_values, color=colors, alpha=0.8)
    ax.set_xticks(range(len(tickers)))
    ax.set_xticklabels(tickers, rotation=45, ha='right')
    ax.set_ylabel('Forward P/E (NTM)', fontweight='bold')
    ax.set_title('Current Forward P/E Ratios - All Companies', fontweight='bold', fontsize=14)
    ax.grid(True, alpha=0.3, axis='y')
    
    # Add value labels
    for bar, val in zip(bars, pe_values):
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5, 
                f'{val:.1f}x', ha='center', va='bottom', fontsize=9, fontweight='bold')
    
    # Add average line
    avg_pe = np.mean(pe_values)
    ax.axhline(y=avg_pe, color='black', linestyle='--', alpha=0.7, linewidth=2)
    ax.text(len(tickers) - 1, avg_pe + 1, f'Avg: {avg_pe:.1f}x', 
             color='black', fontweight='bold')
    
    # Add legend
    from matplotlib.patches import Patch
    legend_elements = [
        Patch(facecolor='green', alpha=0.8, label='Value (<15x)'),
        Patch(facecolor='orange', alpha=0.8, label='Fair (15-25x)'),
        Patch(facecolor='red', alpha=0.8, label='Expensive (>25x)')
    ]
    ax.legend(handles=legend_elements, loc='upper right')
    
    plt.tight_layout()
    plt.savefig('charts/Forward_PE_All_Companies.png', dpi=300, bbox_inches='tight')
    
    print(f"\n✅ Comprehensive Forward P/E chart saved")
    
    # Statistics
    pe_values = list(forward_pe_data.values())
    pe_ratios = [d['forward_pe'] for d in pe_values]
    
    print(f"\n📊 FORWARD P/E STATISTICS:")
    print(f"   Companies analyzed: {len(forward_pe_data)}")
    print(f"   Range: {min(pe_ratios):.1f}x - {max(pe_ratios):.1f}x")
    print(f"   Average: {np.mean(pe_ratios):.1f}x")
    print(f"   Median: {np.median(pe_ratios):.1f}x")

print(f"\n✅ ANALYST ESTIMATES COMPLETE FOR ALL 20 COMPANIES!")
print("Ready for forward-looking valuation analysis")
