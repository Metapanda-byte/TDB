import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 Creating REAL Daily EV/EBITDA Chart with Changing LTM EBITDA")
print("=" * 80)

# Get Apple data
company = supabase.table('companies').select('*').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Get comprehensive data with proper joins
query = """
WITH daily_metrics AS (
    SELECT 
        md.date,
        md.close as stock_price,
        -- Get the most recent LTM EBITDA as of this date
        (SELECT ltm.ltm_ebitda 
         FROM ltm_time_series ltm 
         WHERE ltm.company_id = md.company_id 
         AND ltm.as_of_date <= md.date 
         ORDER BY ltm.as_of_date DESC 
         LIMIT 1) as ltm_ebitda,
        -- Get the most recent balance sheet data as of this date
        (SELECT (bs.data->>'totalDebt')::numeric 
         FROM financial_statements bs 
         WHERE bs.company_id = md.company_id 
         AND bs.statement_type = 'balance' 
         AND bs.period_end <= md.date 
         ORDER BY bs.period_end DESC 
         LIMIT 1) as total_debt,
        (SELECT (bs.data->>'cashAndCashEquivalents')::numeric 
         FROM financial_statements bs 
         WHERE bs.company_id = md.company_id 
         AND bs.statement_type = 'balance' 
         AND bs.period_end <= md.date 
         ORDER BY bs.period_end DESC 
         LIMIT 1) as cash
    FROM market_data md
    JOIN companies c ON md.company_id = c.id
    WHERE c.ticker = 'AAPL'
    AND md.date >= '2023-01-01'
    ORDER BY md.date
)
SELECT 
    date,
    stock_price,
    ltm_ebitda/1e9 as ltm_ebitda_b,
    total_debt/1e9 as debt_b,
    cash/1e9 as cash_b,
    -- Calculate Enterprise Value
    (stock_price * 15.5e9 + total_debt - cash)/1e9 as enterprise_value_b,
    -- Calculate EV/EBITDA
    CASE 
        WHEN ltm_ebitda > 0 THEN (stock_price * 15.5e9 + total_debt - cash) / ltm_ebitda
        ELSE NULL
    END as ev_ebitda_multiple
FROM daily_metrics
WHERE ltm_ebitda IS NOT NULL 
AND total_debt IS NOT NULL 
AND cash IS NOT NULL
AND ltm_ebitda > 0;
"""

result = supabase.rpc('execute_sql', {'query': query}).execute()
data = result.data

print(f"📈 Retrieved {len(data)} daily data points with real changing fundamentals")

if len(data) > 0:
    # Convert to lists for plotting
    dates = [datetime.strptime(row['date'], '%Y-%m-%d') for row in data]
    stock_prices = [row['stock_price'] for row in data]
    ltm_ebitda_values = [row['ltm_ebitda_b'] for row in data]
    debt_values = [row['debt_b'] for row in data]
    cash_values = [row['cash_b'] for row in data]
    ev_values = [row['enterprise_value_b'] for row in data]
    ev_ebitda_values = [row['ev_ebitda_multiple'] for row in data if row['ev_ebitda_multiple']]
    
    # Create comprehensive 4-panel chart
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))
    
    # 1. EV/EBITDA Multiple (TOP LEFT)
    ax1.plot(dates[:len(ev_ebitda_values)], ev_ebitda_values, color='#1f77b4', linewidth=1.5, alpha=0.8)
    ax1.set_ylabel('EV/EBITDA Multiple', fontweight='bold')
    ax1.set_title('Apple EV/EBITDA Multiple (Real Changing Data)', fontweight='bold')
    ax1.grid(True, alpha=0.3)
    
    if ev_ebitda_values:
        avg_ev_ebitda = sum(ev_ebitda_values) / len(ev_ebitda_values)
        ax1.axhline(y=avg_ev_ebitda, color='red', linestyle='--', alpha=0.7)
        ax1.text(dates[len(dates)//4], avg_ev_ebitda + 0.5, f'Avg: {avg_ev_ebitda:.1f}x', color='red')
    
    # 2. LTM EBITDA (TOP RIGHT) - This should change over time!
    ax2.plot(dates, ltm_ebitda_values, color='#ff7f0e', linewidth=2, alpha=0.8)
    ax2.set_ylabel('LTM EBITDA ($B)', fontweight='bold')
    ax2.set_title('Apple LTM EBITDA (Changes Quarterly)', fontweight='bold')
    ax2.grid(True, alpha=0.3)
    
    # 3. Stock Price (BOTTOM LEFT)
    ax3.plot(dates, stock_prices, color='#2ca02c', linewidth=1.5, alpha=0.8)
    ax3.set_ylabel('Stock Price ($)', fontweight='bold')
    ax3.set_title('Apple Stock Price', fontweight='bold')
    ax3.grid(True, alpha=0.3)
    
    # 4. Debt vs Cash (BOTTOM RIGHT)
    ax4.plot(dates, debt_values, color='#d62728', linewidth=2, alpha=0.8, label='Total Debt')
    ax4.plot(dates, cash_values, color='#17becf', linewidth=2, alpha=0.8, label='Cash')
    ax4.set_ylabel('Amount ($B)', fontweight='bold')
    ax4.set_title('Apple Debt vs Cash (Changes Quarterly)', fontweight='bold')
    ax4.grid(True, alpha=0.3)
    ax4.legend()
    
    # Format all x-axes
    for ax in [ax1, ax2, ax3, ax4]:
        ax.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    plt.savefig('apple_real_daily_ev_ebitda.png', dpi=300, bbox_inches='tight')
    
    print(f"\n📊 REAL DATA ANALYSIS:")
    if ev_ebitda_values:
        print(f"   EV/EBITDA Range: {min(ev_ebitda_values):.1f}x - {max(ev_ebitda_values):.1f}x")
        print(f"   Average EV/EBITDA: {sum(ev_ebitda_values)/len(ev_ebitda_values):.1f}x")
    print(f"   LTM EBITDA Range: ${min(ltm_ebitda_values):.1f}B - ${max(ltm_ebitda_values):.1f}B")
    print(f"   EBITDA Growth: {((max(ltm_ebitda_values)/min(ltm_ebitda_values))-1)*100:.1f}%")
    
    # Check if LTM EBITDA is actually changing
    unique_ebitda = len(set(ltm_ebitda_values))
    print(f"\n🔍 LTM EBITDA Verification:")
    print(f"   Unique EBITDA values: {unique_ebitda}")
    if unique_ebitda == 1:
        print("   ⚠️  WARNING: LTM EBITDA is not changing - need more historical quarters!")
    else:
        print("   ✅ LTM EBITDA is properly changing over time")
    
    print(f"\n✅ Chart saved as 'apple_real_daily_ev_ebitda.png'")
    plt.show()
    
else:
    print("❌ No data retrieved - checking what's missing...")
    
    # Debug what we have
    ltm_count = supabase.table('ltm_time_series').select('*', count='exact').eq('company_id', aapl_id).execute()
    balance_count = supabase.table('financial_statements').select('*', count='exact').eq('company_id', aapl_id).eq('statement_type', 'balance').execute()
    
    print(f"LTM records: {ltm_count.count}")
    print(f"Balance sheet records: {balance_count.count}")
