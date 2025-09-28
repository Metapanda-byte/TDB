#!/usr/bin/env python3
"""
Add short_description column to companies table
"""

import os
from supabase import create_client, Client
import pandas as pd
from datetime import datetime

# Supabase configuration
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

# Short descriptions for each company (concise, informative)
company_descriptions = {
    "AAPL": "Global leader in consumer electronics, software, and digital services including iPhone, Mac, and App Store",
    "MSFT": "Leading software, cloud computing, and productivity solutions provider with Azure, Office, and Windows",
    "GOOGL": "Dominant search engine and digital advertising platform, plus cloud services and Android ecosystem",
    "NVDA": "Premier designer of graphics processors (GPUs) and AI computing hardware for gaming and data centers",
    "META": "World's largest social media network operator including Facebook, Instagram, and WhatsApp",
    "CRM": "Leading cloud-based customer relationship management (CRM) software and enterprise solutions provider",
    "TSM": "World's largest contract semiconductor manufacturer producing chips for major tech companies",
    
    "JPM": "Largest U.S. bank providing investment banking, asset management, and consumer banking services",
    "BRK.B": "Diversified holding company with insurance, energy, railroad, and consumer goods subsidiaries",
    "MA": "Global payment processing network facilitating electronic payments between banks and merchants",
    "V": "World's largest payment processing network enabling secure digital payments globally",
    "GS": "Premier investment banking and financial services firm serving institutions and high-net-worth clients",
    
    "AMZN": "E-commerce giant and cloud computing leader with AWS, Prime, and digital streaming services",
    "HD": "Largest home improvement retailer in the U.S. serving DIY and professional customers",
    "WMT": "World's largest retailer operating supercenters, discount stores, and e-commerce platforms",
    "TSLA": "Electric vehicle manufacturer and clean energy company producing EVs, batteries, and solar products",
    "KO": "World's largest beverage company with 500+ brands including Coca-Cola, Sprite, and Fanta",
    "PG": "Consumer goods conglomerate producing household and personal care brands like Tide and Gillette",
    
    "JNJ": "Healthcare conglomerate developing pharmaceuticals, medical devices, and consumer health products",
    "UNH": "Largest health insurer in the U.S. providing health benefits and care delivery services",
    "PFE": "Global pharmaceutical company developing vaccines, medicines, and therapies including COVID-19 vaccine",
    
    "CVX": "Integrated energy company engaged in oil & gas exploration, production, and refining globally",
    "XOM": "One of the world's largest oil & gas companies with upstream, downstream, and chemical operations",
    
    "BA": "Aerospace manufacturer producing commercial airplanes, defense systems, and space vehicles",
    "CAT": "World's largest construction and mining equipment manufacturer and diesel engine producer",
    
    "DIS": "Entertainment conglomerate operating theme parks, movie studios, streaming services, and TV networks",
    "NFLX": "Pioneer streaming entertainment service producing and distributing original and licensed content globally"
}

def connect_to_database():
    """Establish connection to Supabase database"""
    try:
        supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("✅ Connected to Supabase database")
        return supabase
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        return None

def add_column_and_update_descriptions(supabase):
    """Add short_description column and update with descriptions"""
    
    print("\n📝 Adding short_description column to companies table...")
    print("-" * 60)
    
    try:
        # First, let's check current companies
        result = supabase.table('companies').select("ticker, name").execute()
        companies = pd.DataFrame(result.data)
        
        print(f"Found {len(companies)} companies to update")
        
        # Check if column already exists by trying to select it
        try:
            test = supabase.table('companies').select("short_description").limit(1).execute()
            print("ℹ️ Column 'short_description' already exists")
            column_exists = True
        except:
            print("📌 Column 'short_description' does not exist yet")
            column_exists = False
        
        # Update each company with its short description
        print("\n🔄 Updating companies with short descriptions...")
        
        success_count = 0
        error_count = 0
        
        for _, company in companies.iterrows():
            ticker = company['ticker']
            description = company_descriptions.get(ticker)
            
            if description:
                try:
                    # Try to update with the new description
                    update_data = {"short_description": description}
                    
                    result = supabase.table('companies').update(update_data).eq('ticker', ticker).execute()
                    
                    if result.data:
                        print(f"✅ {ticker}: {description[:60]}...")
                        success_count += 1
                    else:
                        print(f"⚠️ {ticker}: No data returned")
                        error_count += 1
                        
                except Exception as e:
                    if "column" in str(e).lower() and "does not exist" in str(e).lower():
                        print(f"\n❌ Column 'short_description' does not exist in the database.")
                        print("The column needs to be added through Supabase dashboard or with proper admin access.")
                        return False
                    else:
                        print(f"❌ {ticker}: Error - {e}")
                        error_count += 1
            else:
                print(f"⚠️ {ticker}: No description defined")
                error_count += 1
        
        print("\n" + "=" * 60)
        print(f"Update Summary:")
        print(f"  ✅ Successfully updated: {success_count} companies")
        print(f"  ❌ Errors/Skipped: {error_count} companies")
        
        return success_count > 0
        
    except Exception as e:
        print(f"❌ Error during update process: {e}")
        return False

def verify_update(supabase):
    """Verify the short_description column was added and populated"""
    
    print("\n🔍 Verifying update...")
    print("-" * 60)
    
    try:
        # Try to fetch companies with short_description
        result = supabase.table('companies').select("ticker, name, short_description").limit(5).execute()
        
        if result.data:
            print("✅ Successfully retrieved companies with short descriptions:\n")
            
            for company in result.data:
                ticker = company.get('ticker', 'N/A')
                name = company.get('name', 'N/A')
                description = company.get('short_description', 'No description')
                
                print(f"{ticker} - {name}")
                print(f"  📝 {description}\n")
            
            # Count how many have descriptions
            all_result = supabase.table('companies').select("ticker, short_description").execute()
            df = pd.DataFrame(all_result.data)
            
            if 'short_description' in df.columns:
                has_description = df['short_description'].notna().sum()
                total = len(df)
                print(f"Summary: {has_description}/{total} companies have short descriptions")
            
            return True
        else:
            print("⚠️ No data returned")
            return False
            
    except Exception as e:
        if "column" in str(e).lower():
            print(f"❌ Column verification failed: {e}")
        else:
            print(f"❌ Verification error: {e}")
        return False

def create_sql_script():
    """Create SQL script for manual execution if needed"""
    
    sql_script = """-- SQL Script to add short_description column to companies table
-- Run this in Supabase SQL Editor if the Python script cannot add the column

-- Step 1: Add the column (if it doesn't exist)
ALTER TABLE companies 
ADD COLUMN IF NOT EXISTS short_description TEXT;

-- Step 2: Update each company with its short description
"""
    
    for ticker, description in company_descriptions.items():
        # Escape single quotes in description
        escaped_desc = description.replace("'", "''")
        sql_script += f"""
UPDATE companies 
SET short_description = '{escaped_desc}'
WHERE ticker = '{ticker}';
"""
    
    sql_script += """
-- Step 3: Verify the update
SELECT ticker, name, short_description 
FROM companies 
ORDER BY ticker;
"""
    
    # Save SQL script
    with open('add_short_description.sql', 'w') as f:
        f.write(sql_script)
    
    print("\n📄 SQL script saved to 'add_short_description.sql'")
    print("   You can run this directly in Supabase SQL Editor if needed.")

def main():
    """Main function"""
    print("=" * 70)
    print("ADD SHORT DESCRIPTION COLUMN TO COMPANIES TABLE")
    print("=" * 70)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Connect to database
    supabase = connect_to_database()
    if not supabase:
        print("\n⚠️ Could not connect to database")
        create_sql_script()
        return
    
    # Try to add column and update descriptions
    success = add_column_and_update_descriptions(supabase)
    
    if success:
        # Verify the update
        verify_update(supabase)
    else:
        print("\n⚠️ Could not update through API. Creating SQL script for manual execution...")
        create_sql_script()
    
    print("\n" + "=" * 70)
    print("PROCESS COMPLETE")
    print("=" * 70)

if __name__ == "__main__":
    main()