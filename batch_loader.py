#!/usr/bin/env python3
"""
FMP Batch Data Loader for Supabase

This script processes batch items to load 20 years of financial data for all companies.
It continuously calls the Edge Function to process pending items until all are complete.
"""

import requests
import time
import json
from datetime import datetime
import os
from typing import Optional

# Configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
EDGE_FUNCTION_URL = f"{SUPABASE_URL}/functions/v1/fmp-batch-loader"

# Get the anon key from environment or use the one from the project
ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4")

def process_batch_item() -> dict:
    """Process a single batch item via the Edge Function"""
    headers = {
        "Authorization": f"Bearer {ANON_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "action": "process_batch_item"
    }
    
    try:
        response = requests.post(EDGE_FUNCTION_URL, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}

def get_batch_progress() -> Optional[dict]:
    """Get current batch processing progress from the database"""
    # This would require direct database access or another edge function
    # For now, we'll just return None
    return None

def main():
    """Main processing loop"""
    print("Starting FMP Batch Data Loader")
    print("=" * 50)
    print(f"Edge Function URL: {EDGE_FUNCTION_URL}")
    print("=" * 50)
    
    consecutive_empty = 0
    max_consecutive_empty = 3
    total_processed = 0
    
    while True:
        try:
            # Process next item
            result = process_batch_item()
            
            # Check if we got an actual item to process
            if "message" in result and result["message"] == "No pending items":
                consecutive_empty += 1
                print(f"\nNo pending items (attempt {consecutive_empty}/{max_consecutive_empty})")
                
                if consecutive_empty >= max_consecutive_empty:
                    print("\nAll items processed or no more items available!")
                    break
                    
                # Wait before retrying
                time.sleep(10)
                continue
            
            # Reset counter if we processed something
            consecutive_empty = 0
            total_processed += 1
            
            # Print result
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n[{timestamp}] Processed item #{total_processed}")
            print(json.dumps(result, indent=2))
            
            # Rate limiting - wait between requests
            # Adjust this based on your needs and API limits
            time.sleep(2)
            
        except KeyboardInterrupt:
            print("\n\nStopping batch processor...")
            break
        except Exception as e:
            print(f"\nError: {e}")
            print("Waiting 30 seconds before retry...")
            time.sleep(30)
    
    print(f"\n\nBatch processing complete!")
    print(f"Total items processed: {total_processed}")
    print("\nTo check progress, run this SQL query in Supabase:")
    print("SELECT * FROM v_batch_load_progress;")
    print("\nTo see data completeness by year:")
    print("SELECT * FROM v_data_loading_by_year;")

if __name__ == "__main__":
    main()
