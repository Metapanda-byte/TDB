#!/usr/bin/env python3
"""
Real-time monitoring of FMP data loading progress
"""

import time
import os
import subprocess
import json
from datetime import datetime

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
ANON_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"
JOB_ID = "29dbacdd-57c3-4663-82b7-df24977e2d6e"

def get_progress():
    """Query the database for current progress"""
    sql_query = f"""
    SELECT 
        total_items,
        completed_items,
        failed_items,
        processing_items,
        pending_items,
        completion_pct,
        duration,
        estimated_time_remaining
    FROM v_batch_load_progress
    WHERE id = '{JOB_ID}'
    """
    
    # Use curl to query Supabase
    cmd = [
        'curl', '-s',
        f'{SUPABASE_URL}/rest/v1/rpc/execute_sql',
        '-H', f'apikey: {ANON_KEY}',
        '-H', f'Authorization: Bearer {ANON_KEY}',
        '-H', 'Content-Type: application/json',
        '-d', json.dumps({"query": sql_query})
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            data = json.loads(result.stdout)
            if data and len(data) > 0:
                return data[0]
    except:
        pass
    
    return None

def format_duration(duration_str):
    """Format duration string nicely"""
    if not duration_str:
        return "N/A"
    parts = duration_str.split(':')
    if len(parts) == 3:
        h, m, s = parts
        return f"{h}h {m}m {float(s):.0f}s"
    return duration_str

def main():
    print("📊 FMP Data Loading Progress Monitor")
    print("=" * 60)
    print(f"Job ID: {JOB_ID}")
    print("=" * 60)
    print("Press Ctrl+C to stop monitoring\n")
    
    try:
        while True:
            progress = get_progress()
            
            if progress:
                os.system('clear' if os.name == 'posix' else 'cls')
                
                print("📊 FMP Data Loading Progress Monitor")
                print("=" * 60)
                print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                print("=" * 60)
                
                total = progress.get('total_items', 0)
                completed = progress.get('completed_items', 0)
                failed = progress.get('failed_items', 0)
                processing = progress.get('processing_items', 0)
                pending = progress.get('pending_items', 0)
                pct = float(progress.get('completion_pct', 0))
                
                print(f"\n📈 Progress: {pct:.1f}% Complete")
                
                # Progress bar
                bar_length = 40
                filled = int(bar_length * pct / 100)
                bar = '█' * filled + '░' * (bar_length - filled)
                print(f"[{bar}] {completed}/{total}")
                
                print(f"\n📊 Status Breakdown:")
                print(f"  ✅ Completed:  {completed:>4}")
                print(f"  🔄 Processing: {processing:>4}")
                print(f"  ⏳ Pending:    {pending:>4}")
                print(f"  ❌ Failed:     {failed:>4}")
                
                duration = format_duration(progress.get('duration'))
                print(f"\n⏱️  Duration: {duration}")
                
                if progress.get('estimated_time_remaining'):
                    eta = format_duration(progress.get('estimated_time_remaining'))
                    print(f"⏳ Estimated Time Remaining: {eta}")
                
                # Estimate based on average processing time
                if completed > 0:
                    avg_time_per_item = progress.get('duration', '00:00:00')
                    # Simple calculation
                    total_seconds = sum(x * int(t) for x, t in zip([3600, 60, 1], avg_time_per_item.split(':')))
                    avg_seconds = total_seconds / completed
                    remaining_seconds = avg_seconds * pending
                    
                    hours = int(remaining_seconds // 3600)
                    minutes = int((remaining_seconds % 3600) // 60)
                    print(f"📅 Estimated completion: ~{hours}h {minutes}m")
                
                if completed == total:
                    print("\n✅ Data loading complete!")
                    break
            else:
                print("⚠️  Unable to fetch progress data")
            
            time.sleep(5)  # Update every 5 seconds
            
    except KeyboardInterrupt:
        print("\n\nMonitoring stopped.")

if __name__ == "__main__":
    main()
