#!/usr/bin/env python3
"""
Apply database optimizations for web app performance
"""

from supabase import create_client
import os

SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

print("🚀 APPLYING WEB APP OPTIMIZATIONS")
print("=" * 60)

# Read the SQL file
with open('echarts-financial-app/create_database_functions.sql', 'r') as f:
    sql_content = f.read()

# Split into individual statements
statements = [s.strip() for s in sql_content.split(';') if s.strip()]

# Apply each statement
for i, statement in enumerate(statements, 1):
    if not statement:
        continue
        
    print(f"\n{i}. Applying: {statement[:60]}...")
    
    try:
        # Use RPC to execute SQL
        result = supabase.rpc('execute_sql', {
            'query': statement + ';'
        }).execute()
        print("   ✅ Success")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        # Continue with next statement

print("\n" + "=" * 60)
print("📊 TESTING OPTIMIZATIONS")
print("=" * 60)

# Test 1: Check if view exists
print("\n1. Testing v_ltm_metrics_with_ratios view...")
try:
    result = supabase.table('v_ltm_metrics_with_ratios').select('ticker').limit(1).execute()
    print("   ✅ View created successfully")
except Exception as e:
    print(f"   ❌ View not accessible: {e}")

# Test 2: Test correlation function
print("\n2. Testing correlation function...")
try:
    result = supabase.rpc('calculate_returns_correlation', {
        'p_tickers': ['AAPL', 'MSFT', 'GOOGL'],
        'p_period': '1M'
    }).execute()
    print("   ✅ Correlation function working")
except Exception as e:
    print(f"   ❌ Function error: {e}")

# Test 3: Test ranking function
print("\n3. Testing performance ranking function...")
try:
    result = supabase.rpc('get_performance_ranking', {
        'p_metric': 'revenue_growth',
        'p_limit': 5
    }).execute()
    print("   ✅ Ranking function working")
    if result.data:
        print(f"   Top performer: {result.data[0]['ticker']} with {result.data[0]['value']}% growth")
except Exception as e:
    print(f"   ❌ Function error: {e}")

print("\n" + "=" * 60)
print("📝 NEXT STEPS")
print("=" * 60)
print("1. Update the web app to use server-optimized.js")
print("2. Test the performance improvements")
print("3. Monitor query times and cache hit rates")
print("4. Consider implementing Redis for distributed caching")

# Create a simple script to switch to optimized server
switch_script = """#!/bin/bash
# Switch to optimized server

echo "Switching to optimized server..."
cd echarts-financial-app

# Backup original server.js
if [ ! -f server-original.js ]; then
    cp server.js server-original.js
    echo "✅ Backed up original server.js"
fi

# Use optimized version
cp server-optimized.js server.js
echo "✅ Switched to optimized server"

# Restart server
if command -v pm2 &> /dev/null; then
    pm2 restart server
    echo "✅ Restarted server with PM2"
else
    echo "⚠️  Please restart your server manually"
fi

echo "🚀 Optimization complete!"
"""

with open('switch_to_optimized.sh', 'w') as f:
    f.write(switch_script)

os.chmod('switch_to_optimized.sh', 0o755)
print("\n✅ Created switch_to_optimized.sh script")
print("   Run: ./switch_to_optimized.sh to activate optimizations")










