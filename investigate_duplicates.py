from supabase import create_client

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🔍 Investigating duplicate/bad data for AAPL")
print("=" * 60)

# Get AAPL company ID
companies = supabase.table('companies').select('id').eq('ticker', 'AAPL').single().execute()
aapl_id = companies.data['id']

# Check for duplicates
duplicates = supabase.table('financial_statements') \
    .select('id, period_end, statement_type, data') \
    .eq('company_id', aapl_id) \
    .eq('period_type', 'quarterly') \
    .eq('statement_type', 'income') \
    .order('period_end', desc=True) \
    .limit(10) \
    .execute()

print("\n📊 AAPL Income Statements (checking for duplicates):")
for fs in duplicates.data:
    revenue = fs['data'].get('revenue', 0) if fs['data'] else 0
    print(f"ID: {fs['id'][:8]}... | {fs['period_end']} | Revenue: ${revenue/1e9:.2f}B")

# Count duplicates
period_counts = {}
for fs in duplicates.data:
    period = fs['period_end']
    period_counts[period] = period_counts.get(period, 0) + 1

print("\n🚨 Duplicate periods found:")
for period, count in period_counts.items():
    if count > 1:
        print(f"  {period}: {count} records")

# Clean up duplicates - keep only records with non-zero revenue
print("\n🧹 Cleaning up duplicates...")
for period, count in period_counts.items():
    if count > 1:
        # Get all records for this period
        records = supabase.table('financial_statements') \
            .select('id, data') \
            .eq('company_id', aapl_id) \
            .eq('period_end', period) \
            .eq('statement_type', 'income') \
            .eq('period_type', 'quarterly') \
            .execute()
        
        # Find the one with actual data
        keep_id = None
        delete_ids = []
        
        for record in records.data:
            revenue = record['data'].get('revenue', 0) if record['data'] else 0
            if revenue > 0 and not keep_id:
                keep_id = record['id']
            else:
                delete_ids.append(record['id'])
        
        # Delete the duplicates
        for del_id in delete_ids:
            supabase.table('financial_statements').delete().eq('id', del_id).execute()
            print(f"  ❌ Deleted duplicate record: {del_id[:8]}...")

print("\n✅ Cleanup complete! Verifying data...")

# Verify clean data
clean_data = supabase.table('financial_statements') \
    .select('period_end, data') \
    .eq('company_id', aapl_id) \
    .eq('period_type', 'quarterly') \
    .eq('statement_type', 'income') \
    .order('period_end', desc=True) \
    .limit(6) \
    .execute()

print("\n📊 Clean AAPL quarterly data:")
for fs in clean_data.data:
    revenue = fs['data'].get('revenue', 0) if fs['data'] else 0
    op_income = fs['data'].get('operatingIncome', 0) if fs['data'] else 0
    print(f"  {fs['period_end']}: Revenue ${revenue/1e9:.2f}B | Op Income ${op_income/1e9:.2f}B")

# Calculate clean LTM
if len(clean_data.data) >= 4:
    ltm_revenue = sum(fs['data'].get('revenue', 0) for fs in clean_data.data[:4])
    ltm_op_income = sum(fs['data'].get('operatingIncome', 0) for fs in clean_data.data[:4])
    print(f"\n💰 AAPL LTM (Last 4 Quarters):")
    print(f"   Revenue: ${ltm_revenue/1e9:.2f}B")
    print(f"   Operating Income: ${ltm_op_income/1e9:.2f}B")
