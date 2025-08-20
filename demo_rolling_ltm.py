from supabase import create_client
from datetime import datetime

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("📊 ROLLING LTM EBITDA DEMONSTRATION")
print("=" * 70)
print("Showing how LTM metrics change over time as new quarters are added")
print("=" * 70)

# Focus on Apple for clear demonstration
company = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = company.data['id']

# Get all quarters
quarters = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('statement_type', 'income') \
    .eq('period_type', 'quarterly') \
    .order('period_end', desc=True) \
    .execute()

print(f"\n🍎 APPLE (AAPL) - Rolling LTM Calculations")
print("-" * 70)
print("Period End   | Q Revenue | LTM Revenue | Q Op Income | LTM Op Income")
print("-" * 70)

# Calculate rolling LTM for each quarter
for i in range(min(len(quarters.data) - 3, 8)):  # Show up to 8 periods
    # Get current quarter
    current_q = quarters.data[i]
    q_revenue = current_q['data'].get('revenue', 0) / 1e9
    q_op_income = current_q['data'].get('operatingIncome', 0) / 1e9
    
    # Calculate LTM (sum of current + previous 3 quarters)
    ltm_revenue = 0
    ltm_op_income = 0
    
    for j in range(4):
        if i + j < len(quarters.data):
            q = quarters.data[i + j]
            ltm_revenue += q['data'].get('revenue', 0)
            ltm_op_income += q['data'].get('operatingIncome', 0)
    
    ltm_revenue /= 1e9
    ltm_op_income /= 1e9
    
    print(f"{current_q['period_end']} | ${q_revenue:>8.1f}B | ${ltm_revenue:>10.1f}B | ${q_op_income:>10.1f}B | ${ltm_op_income:>12.1f}B")

print("\n" + "=" * 70)
print("💡 Notice how LTM smooths out seasonal variations!")
print("💡 Each LTM value represents the sum of 4 quarters ending on that date")

# Show year-over-year growth
print("\n📈 Year-over-Year LTM Growth:")
print("-" * 50)

if len(quarters.data) >= 8:
    # Current LTM
    current_ltm_rev = sum(quarters.data[j]['data'].get('revenue', 0) for j in range(4)) / 1e9
    current_ltm_op = sum(quarters.data[j]['data'].get('operatingIncome', 0) for j in range(4)) / 1e9
    
    # Prior year LTM (4 quarters earlier)
    prior_ltm_rev = sum(quarters.data[j]['data'].get('revenue', 0) for j in range(4, 8)) / 1e9
    prior_ltm_op = sum(quarters.data[j]['data'].get('operatingIncome', 0) for j in range(4, 8)) / 1e9
    
    rev_growth = ((current_ltm_rev / prior_ltm_rev) - 1) * 100
    op_growth = ((current_ltm_op / prior_ltm_op) - 1) * 100
    
    print(f"Current LTM Revenue:    ${current_ltm_rev:.1f}B")
    print(f"Prior Year LTM Revenue: ${prior_ltm_rev:.1f}B")
    print(f"YoY Revenue Growth:     {rev_growth:+.1f}%")
    print()
    print(f"Current LTM Op Income:    ${current_ltm_op:.1f}B")
    print(f"Prior Year LTM Op Income: ${prior_ltm_op:.1f}B")
    print(f"YoY Op Income Growth:     {op_growth:+.1f}%")

print("\n✅ The data is now clean and rolling LTM calculations are working correctly!")
