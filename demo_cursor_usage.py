#!/usr/bin/env python3
"""
Demo: Using TDB governance in Cursor or any IDE
Shows how ANY environment can instantly access data without searching
"""

# 🎯 THE MAGIC LINE - Works in ANY environment (Claude, Cursor, VS Code, Terminal)
from tdb_context import get_context, get_aapl_id, discover, get_supabase

def demo_segment_analysis():
    """Demo: Get AAPL segment revenue without knowing table structure"""
    
    print("📊 AAPL SEGMENT ANALYSIS - Cursor/IDE Demo")
    print("="*60)
    
    # ✅ No need to search for data - discovery knows where it lives
    segment_info = discover("segment revenue")
    print(f"Found segment data: {segment_info['found']}")
    print(f"Table: {segment_info['table']}")
    print(f"Note: {segment_info['note']}")
    
    # ✅ No need to hardcode company ID
    aapl_id = get_aapl_id()
    print(f"\nAAPL Company ID: {aapl_id}")
    
    # ✅ Get configured client automatically
    supabase = get_supabase()
    
    # ✅ Query using discovered information
    segments = supabase.table(segment_info['table']).select(
        'segment_name, revenue, percentage_of_total'
    ).eq('company_id', aapl_id).eq('segment_type', 'product').execute()
    
    print(f"\n📈 AAPL Product Segments:")
    for seg in segments.data:
        revenue_b = seg['revenue'] / 1e9 if seg['revenue'] else 0
        print(f"  {seg['segment_name']}: ${revenue_b:.1f}B ({seg['percentage_of_total']}%)")
    
    return segments.data

def demo_ev_ebitda_chart():
    """Demo: Get EV/EBITDA data using smart routing"""
    
    print(f"\n📊 EV/EBITDA Chart Data")
    print("-" * 30)
    
    # ✅ Discovery knows about 3-tier system
    ebitda_info = discover("ev ebitda")
    print(f"Available tables: {list(ebitda_info['tables'].keys())}")
    print(f"Routing rule: {ebitda_info['note']}")
    
    # ✅ Get 1-year data using optimal table
    supabase = get_supabase()
    daily_table = ebitda_info['tables']['daily']
    
    data = supabase.table(daily_table).select(
        'date, ev_ebitda'
    ).eq('ticker', 'AAPL').gte('date', '2024-01-01').order('date').limit(5).execute()
    
    print(f"\nSample EV/EBITDA data (from {daily_table}):")
    for point in data.data:
        print(f"  {point['date']}: {point['ev_ebitda']}")
    
    return data.data

def main():
    """Main demo showing governance in action"""
    
    print("🚀 TDB GOVERNANCE DEMO - ANY IDE/ENVIRONMENT")
    print("="*70)
    
    # ✅ Context automatically initialized on import
    ctx = get_context()
    print(f"Environment: {ctx._detect_environment()}")
    print(f"Catalog Status: {ctx._check_catalog_status()}")
    
    # ✅ No searching required - everything is discoverable
    segments = demo_segment_analysis()
    chart_data = demo_ev_ebitda_chart()
    
    print(f"\n" + "="*70)
    print("✅ SUCCESS - Retrieved data without:")
    print("   • Searching through tables")
    print("   • Hardcoding company IDs") 
    print("   • Guessing table names")
    print("   • Manual database configuration")
    
    print(f"\n💡 This works identically in:")
    print("   • Claude sessions")
    print("   • Cursor IDE")
    print("   • VS Code")
    print("   • Terminal")
    print("   • Jupyter notebooks")
    
    return {
        'segments': len(segments),
        'chart_points': len(chart_data),
        'aapl_id': get_aapl_id(),
        'governance_active': True
    }

if __name__ == "__main__":
    result = main()
    print(f"\nResult: {result}")