import requests
import time
from supabase import create_client
from datetime import datetime

FMP_API_KEY = "DHvCLRSIFXL5QJb3jrWw0txnP6ewRIDF"
SUPABASE_URL = "https://oszqfdvozfojbvunerdw.supabase.co"
SUPABASE_KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Im9zenFmZHZvemZvamJ2dW5lcmR3Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTU2MDQyNjUsImV4cCI6MjA3MTE4MDI2NX0.o6v85VZZvdfmd5OBdy7HW0EkcZXZZHoONNA4q1p5yJ4"

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

def load_analyst_estimates_for_company(ticker, company_id):
    """Load analyst estimates for a company"""
    
    url = f"https://financialmodelingprep.com/api/v3/analyst-estimates/{ticker}?apikey={FMP_API_KEY}"
    
    try:
        response = requests.get(url, timeout=30)
        if response.ok:
            data = response.json()
            loaded = 0
            
            for estimate in data:
                estimate_date = estimate.get('date')
                
                if not estimate_date:
                    continue
                
                # Check if record exists
                existing = supabase.table('analyst_estimates') \
                    .select('id') \
                    .eq('company_id', company_id) \
                    .eq('estimate_date', estimate_date) \
                    .execute()
                
                if not existing.data:
                    try:
                        # Determine estimate type based on period
                        period_end = estimate.get('date')  # FMP uses same date for estimate and period
                        
                        result = supabase.table('analyst_estimates').insert({
                            'company_id': company_id,
                            'estimate_date': estimate_date,
                            'period_end': period_end,
                            'estimate_type': 'annual',
                            'estimated_revenue_low': estimate.get('estimatedRevenueLow'),
                            'estimated_revenue_high': estimate.get('estimatedRevenueHigh'),
                            'estimated_revenue_avg': estimate.get('estimatedRevenueAvg'),
                            'estimated_eps_low': estimate.get('estimatedEpsLow'),
                            'estimated_eps_high': estimate.get('estimatedEpsHigh'),
                            'estimated_eps_avg': estimate.get('estimatedEpsAvg'),
                            'estimated_ebitda_low': estimate.get('estimatedEbitdaLow'),
                            'estimated_ebitda_high': estimate.get('estimatedEbitdaHigh'),
                            'estimated_ebitda_avg': estimate.get('estimatedEbitdaAvg'),
                            'estimated_net_income_low': estimate.get('estimatedNetIncomeLow'),
                            'estimated_net_income_high': estimate.get('estimatedNetIncomeHigh'),
                            'estimated_net_income_avg': estimate.get('estimatedNetIncomeAvg'),
                            'number_of_estimates': estimate.get('numberAnalystsEstimatedRevenue', 0),
                            'raw_data': estimate
                        }).execute()
                        loaded += 1
                    except Exception as e:
                        print(f"      Error inserting estimate: {e}")
            
            return loaded, len(data)
        else:
            return 0, 0
    except Exception as e:
        print(f"    Request error: {e}")
        return 0, 0

print("📊 LOADING ANALYST ESTIMATES FOR ALL 20 COMPANIES")
print("=" * 80)

# Get all companies
companies_result = supabase.table('companies').select('ticker,id').execute()
companies = {c['ticker']: c['id'] for c in companies_result.data}

# Target companies
target_companies = ['AAPL', 'AMZN', 'BA', 'BRK.B', 'CAT', 'CRM', 'CVX', 'DIS', 'GOOGL', 'GS', 
                   'HD', 'JNJ', 'JPM', 'KO', 'MA', 'META', 'MSFT', 'NFLX', 'NVDA', 'PG']

total_loaded = 0
successful_companies = []
failed_companies = []

for i, ticker in enumerate(target_companies):
    if ticker in companies:
        print(f"[{i+1}/20] {ticker}...", end='')
        company_id = companies[ticker]
        
        loaded, total = load_analyst_estimates_for_company(ticker, company_id)
        
        if loaded > 0:
            print(f" ✅ {loaded}/{total} estimates loaded")
            successful_companies.append(ticker)
            total_loaded += loaded
        elif total > 0:
            print(f" ⚠️ {total} estimates found but not loaded (duplicates)")
            successful_companies.append(ticker)
        else:
            print(f" ❌ No estimates available")
            failed_companies.append(ticker)
        
        time.sleep(0.5)  # Rate limiting
    else:
        print(f"[{i+1}/20] {ticker}... ❌ Not found in database")
        failed_companies.append(ticker)

print(f"\n" + "=" * 80)
print(f"✅ ANALYST ESTIMATES LOADING COMPLETE")
print(f"   Total estimates loaded: {total_loaded}")
print(f"   Successful companies: {len(successful_companies)}/20")
print(f"   Failed companies: {len(failed_companies)}/20")

if successful_companies:
    print(f"\n✅ Companies with estimates: {', '.join(successful_companies)}")

if failed_companies:
    print(f"\n❌ Companies without estimates: {', '.join(failed_companies)}")

# Verify the data
print(f"\n📊 VERIFICATION:")
verification = supabase.table('analyst_estimates') \
    .select('*', count='exact') \
    .execute()

print(f"   Total estimate records in database: {verification.count}")

# Test forward P/E calculation
print(f"\n📈 TESTING FORWARD P/E CALCULATIONS:")
forward_pe_test = supabase.table('v_forward_metrics') \
    .select('ticker, current_price, estimated_eps_avg, forward_pe') \
    .limit(5) \
    .execute()

for record in forward_pe_test.data:
    ticker = record['ticker']
    price = record['current_price']
    eps = record['estimated_eps_avg']
    fpe = record['forward_pe']
    print(f"   {ticker}: ${price:.2f} / ${eps:.2f} = {fpe:.1f}x Forward P/E")

print(f"\n✅ READY TO CREATE ROLLING FORWARD P/E CHARTS!")
