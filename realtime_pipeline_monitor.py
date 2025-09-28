#!/usr/bin/env python3
"""
Real-Time Pipeline Monitor
Shows current status of all data loading and processing
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_supabase
from datetime import datetime
import time

class RealtimePipelineMonitor:
    def __init__(self):
        self.supabase = get_supabase()
        
    def get_current_status(self):
        """Get comprehensive real-time status"""
        print("\n" + "="*100)
        print(f"📊 REAL-TIME PIPELINE STATUS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("="*100)
        
        # 1. Company count
        companies = self.supabase.table('companies').select('*', count='exact').execute()
        print(f"\n🏢 COMPANIES:")
        print(f"   Total in database: {companies.count}")
        print(f"   Gap to S&P 500: {500 - companies.count}")
        
        # 2. Market data status
        print(f"\n📈 MARKET DATA:")
        
        # Raw market data count
        market_sample = self.supabase.table('market_data').select('company_id').limit(1000).execute()
        if len(market_sample.data) == 1000:
            # Need to count properly
            companies_with_market = set()
            offset = 0
            while True:
                batch = self.supabase.table('market_data').select('company_id').range(offset, offset + 999).execute()
                if not batch.data:
                    break
                companies_with_market.update([r['company_id'] for r in batch.data])
                if len(batch.data) < 1000:
                    break
                offset += 1000
            print(f"   Companies with raw market data: {len(companies_with_market)}/{companies.count}")
        else:
            unique_companies = len(set([r['company_id'] for r in market_sample.data]))
            print(f"   Companies with raw market data: {unique_companies}/{companies.count}")
        
        # Daily market data
        daily_tickers = self.supabase.table('market_data_daily').select('ticker').execute()
        unique_daily = len(set([r['ticker'] for r in daily_tickers.data]))
        print(f"   Companies with daily market data: {unique_daily}/{companies.count}")
        
        # Get total record counts
        market_count = self.supabase.table('market_data').select('*', count='exact').execute()
        daily_count = self.supabase.table('market_data_daily').select('*', count='exact').execute()
        print(f"   Total raw market records: {market_count.count:,}")
        print(f"   Total daily market records: {daily_count.count:,}")
        
        # 3. Financial data status
        print(f"\n💰 FINANCIAL DATA:")
        fin_companies = self.supabase.table('financial_statements').select('company_id').execute()
        unique_fin = len(set([r['company_id'] for r in fin_companies.data]))
        fin_count = self.supabase.table('financial_statements').select('*', count='exact').execute()
        print(f"   Companies with financials: {unique_fin}/{companies.count}")
        print(f"   Total financial statements: {fin_count.count:,}")
        
        # 4. Analytics status
        print(f"\n📊 ANALYTICS:")
        analytics_tickers = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        unique_analytics = len(set([r['ticker'] for r in analytics_tickers.data]))
        analytics_count = self.supabase.table('company_financials_analytics_daily').select('*', count='exact').execute()
        print(f"   Companies with analytics: {unique_analytics}/{companies.count}")
        print(f"   Total analytics records: {analytics_count.count:,}")
        
        # 5. Completeness scores
        print(f"\n🎯 COMPLETENESS SCORES:")
        self.calculate_completeness_scores(companies.count, unique_fin, len(companies_with_market) if 'companies_with_market' in locals() else unique_companies, unique_daily, unique_analytics)
        
        return {
            'companies': companies.count,
            'with_financials': unique_fin,
            'with_market': len(companies_with_market) if 'companies_with_market' in locals() else unique_companies,
            'with_daily': unique_daily,
            'with_analytics': unique_analytics
        }
    
    def calculate_completeness_scores(self, total, financials, market, daily, analytics):
        """Calculate and display completeness scores"""
        
        # Score 10: Full analytics
        score_10 = analytics
        print(f"   Score 10 (Complete): {score_10} companies ({100*score_10/total:.1f}%)")
        
        # Score 9: Daily market data
        score_9 = daily - analytics
        print(f"   Score 9 (Daily data): {score_9} companies ({100*score_9/total:.1f}%)")
        
        # Score 7: Raw market data
        score_7 = market - daily
        print(f"   Score 7 (Raw market): {score_7} companies ({100*score_7/total:.1f}%)")
        
        # Score 5: Financial data only
        score_5 = financials - market
        if score_5 < 0:
            score_5 = 0
        print(f"   Score 5 (Financials): {score_5} companies ({100*score_5/total:.1f}%)")
        
        # Score 0: No data
        score_0 = total - max(financials, market)
        print(f"   Score 0 (No data): {score_0} companies ({100*score_0/total:.1f}%)")
        
        # Overall average
        total_score = (score_10 * 10 + score_9 * 9 + score_7 * 7 + score_5 * 5) / total
        print(f"\n   📈 AVERAGE COMPLETENESS SCORE: {total_score:.2f}/10")
        
        # Visual bar chart
        print(f"\n   📊 DISTRIBUTION:")
        max_width = 50
        for score, count in [(10, score_10), (9, score_9), (7, score_7), (5, score_5), (0, score_0)]:
            if count > 0:
                bar_width = int((count / total) * max_width)
                bar = "█" * bar_width
                print(f"   Score {score:2}: {bar} {count}")
    
    def monitor_continuous(self, interval=30):
        """Run continuous monitoring"""
        print("🔄 STARTING CONTINUOUS MONITORING (Updates every 30 seconds)")
        print("Press Ctrl+C to stop")
        
        try:
            while True:
                self.get_current_status()
                print(f"\n⏰ Next update in {interval} seconds...")
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\n👋 Monitoring stopped")

def main():
    monitor = RealtimePipelineMonitor()
    
    # Get single status update
    status = monitor.get_current_status()
    
    # Ask if user wants continuous monitoring
    print("\n" + "="*100)
    print("💡 Run continuous monitoring? (updates every 30 seconds)")
    print("   Enter 'y' for continuous, or any other key for single update")
    
    try:
        response = input("   Your choice: ").strip().lower()
        if response == 'y':
            monitor.monitor_continuous()
    except:
        pass
    
    return status

if __name__ == "__main__":
    results = main()