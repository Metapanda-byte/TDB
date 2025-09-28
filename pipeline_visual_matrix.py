#!/usr/bin/env python3
"""
TDB Pipeline Visual Matrix Generator
Creates detailed visual matrices showing data availability across all companies
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from pipeline_monitor import TDBPipelineMonitor
import pandas as pd
from datetime import datetime
import numpy as np

class PipelineVisualMatrix:
    def __init__(self):
        self.monitor = TDBPipelineMonitor()
        
    def create_detailed_matrix(self, status_df: pd.DataFrame):
        """Create detailed visual matrix of all data points"""
        print("📊 DETAILED PIPELINE DATA MATRIX")
        print("="*120)
        print(f"🕐 Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"📈 Total Companies: {len(status_df):,}")
        
        # Add completeness score for ranking
        status_df['completeness_score'] = (
            status_df['financial_raw'].astype(int) * 4 +
            status_df['market_raw'].astype(int) * 3 +
            status_df['market_daily'].astype(int) * 2 +
            status_df['analytics'].astype(int) * 1
        )
        
        # Sort by completeness (highest to lowest), then by ticker
        sorted_df = status_df.sort_values(['completeness_score', 'ticker'], ascending=[False, True])
        
        print(f"\n{'='*120}")
        print(f"{'TICKER':<8} {'NAME':<25} {'FIN':<4} {'MKT':<4} {'DLY':<4} {'ANA':<4} {'SCORE':<6} {'STAGE':<25} {'NEXT ACTION':<20}")
        print(f"{'='*130}")
        
        # Color coding legend
        print("LEGEND: ✅=Available ❌=Missing | FIN=Financial_Raw MKT=Market_Raw DLY=Market_Daily ANA=Analytics | SCORE=Completeness(0-10)")
        print("SORTED: Highest completeness first → Lowest completeness last")
        print(f"{'='*130}")
        
        current_score = None
        score_groups = {}
        
        for _, company in sorted_df.iterrows():
            score = company['completeness_score']
            
            # Add section headers for each completeness score
            if score != current_score:
                current_score = score
                score_count = len(sorted_df[sorted_df['completeness_score'] == score])
                score_groups[score] = score_count
                
                # Score interpretation
                if score == 10:
                    score_desc = "COMPLETE (All Data Available)"
                elif score == 9:
                    score_desc = "READY FOR ANALYTICS (Missing Analytics Only)"
                elif score >= 7:
                    score_desc = "NEEDS MARKET PROCESSING (Has Raw Data)"
                elif score >= 4:
                    score_desc = "NEEDS MARKET DATA (Has Financial Only)"
                else:
                    score_desc = "MISSING DATA"
                
                print(f"\n🎯 COMPLETENESS SCORE {score}/10 - {score_desc} ({score_count} companies):")
                print("-" * 130)
            
            # Format data availability indicators
            fin_icon = "✅" if company['financial_raw'] else "❌"
            mkt_icon = "✅" if company['market_raw'] else "❌"
            dly_icon = "✅" if company['market_daily'] else "❌"
            ana_icon = "✅" if company['analytics'] else "❌"
            
            # Truncate long names
            name = company['name'][:23] + ".." if len(company['name']) > 25 else company['name']
            
            print(f"{company['ticker']:<8} {name:<25} {fin_icon:<4} {mkt_icon:<4} {dly_icon:<4} {ana_icon:<4} {score:<6} {company['pipeline_stage']:<25} {company['ready_for_next']:<20}")
        
        # Summary statistics
        print(f"\n{'='*130}")
        print("📊 COMPLETENESS SUMMARY (Highest to Lowest):")
        for score in sorted(score_groups.keys(), reverse=True):
            count = score_groups[score]
            percentage = (count / len(status_df)) * 100
            print(f"   Score {score:>2}/10: {count:>3} companies ({percentage:>5.1f}%)")
        
        return score_groups
    
    def create_s_and_p_500_focus_matrix(self, status_df: pd.DataFrame):
        """Create matrix focused on major S&P 500 companies"""
        print(f"\n{'='*120}")
        print("🏆 S&P 500 TOP COMPANIES FOCUS MATRIX")
        print("="*120)
        
        # Major S&P 500 companies by market cap
        sp500_major = [
            'NVDA', 'AAPL', 'MSFT', 'AMZN', 'META', 'GOOGL', 'GOOG', 'TSLA', 'AVGO', 'BRK.B',
            'LLY', 'JPM', 'UNH', 'XOM', 'V', 'PG', 'JNJ', 'MA', 'HD', 'COST',
            'NFLX', 'ABBV', 'CRM', 'CVX', 'WMT', 'ORCL', 'BAC', 'KO', 'AMD', 'PEP',
            'TMO', 'TMUS', 'ACN', 'MRK', 'NOW', 'LIN', 'DIS', 'DHR', 'NEE', 'VZ'
        ]
        
        # Filter for S&P 500 companies in our dataset
        sp500_df = status_df[status_df['ticker'].isin(sp500_major)].copy()
        
        if len(sp500_df) == 0:
            print("⚠️ No major S&P 500 companies found in dataset")
            return
        
        # Sort by completeness (complete first, then by ticker)
        sp500_df['completeness_score'] = (
            sp500_df['financial_raw'].astype(int) * 4 +
            sp500_df['market_raw'].astype(int) * 3 +
            sp500_df['market_daily'].astype(int) * 2 +
            sp500_df['analytics'].astype(int) * 1
        )
        sp500_df = sp500_df.sort_values(['completeness_score', 'ticker'], ascending=[False, True])
        
        print(f"{'TICKER':<8} {'FINANCIAL':<12} {'MARKET_RAW':<12} {'MARKET_DLY':<12} {'ANALYTICS':<12} {'STATUS':<20}")
        print("-" * 120)
        
        complete_count = 0
        processing_needed = 0
        missing_data = 0
        
        for _, company in sp500_df.iterrows():
            fin_status = "✅ Available" if company['financial_raw'] else "❌ Missing"
            mkt_status = "✅ Available" if company['market_raw'] else "❌ Missing"
            dly_status = "✅ Available" if company['market_daily'] else "❌ Missing"
            ana_status = "✅ Available" if company['analytics'] else "❌ Missing"
            
            # Status classification
            if company['pipeline_stage'] == 'COMPLETE':
                status = "🎉 COMPLETE"
                complete_count += 1
            elif company['ready_for_next'] in ['RUN_MARKET_PROCESSING', 'RUN_ANALYTICS_ETL']:
                status = "⚡ READY TO PROCESS"
                processing_needed += 1
            else:
                status = "📥 NEEDS DATA"
                missing_data += 1
            
            print(f"{company['ticker']:<8} {fin_status:<12} {mkt_status:<12} {dly_status:<12} {ana_status:<12} {status:<20}")
        
        print(f"\n📊 S&P 500 TOP 40 SUMMARY:")
        print(f"   🎉 Complete: {complete_count}/{len(sp500_df)} ({100*complete_count/len(sp500_df):.1f}%)")
        print(f"   ⚡ Ready to process: {processing_needed}/{len(sp500_df)} ({100*processing_needed/len(sp500_df):.1f}%)")
        print(f"   📥 Needs data: {missing_data}/{len(sp500_df)} ({100*missing_data/len(sp500_df):.1f}%)")
        
        return {
            'total': len(sp500_df),
            'complete': complete_count,
            'ready': processing_needed,
            'missing': missing_data
        }
    
    def create_processing_action_matrix(self, status_df: pd.DataFrame):
        """Create matrix organized by required processing actions"""
        print(f"\n{'='*120}")
        print("🎯 PROCESSING ACTION MATRIX")
        print("="*120)
        
        action_groups = status_df.groupby('ready_for_next')
        
        for action, group in action_groups:
            if action == 'NONE_COMPLETE':
                continue
                
            print(f"\n📋 {action} ({len(group)} companies):")
            print("-" * 80)
            
            # Sort by ticker for easy reference
            group_sorted = group.sort_values('ticker')
            
            # Show in rows of 8 for readability
            tickers = group_sorted['ticker'].tolist()
            for i in range(0, len(tickers), 8):
                row_tickers = tickers[i:i+8]
                print(f"   {' | '.join(f'{ticker:<6}' for ticker in row_tickers)}")
            
            # Show sample of what each action needs
            if action == 'RUN_MARKET_PROCESSING':
                print(f"   💡 Action: Transform market_data → market_data_daily")
            elif action == 'RUN_ANALYTICS_ETL':
                print(f"   💡 Action: Process financial + market → analytics")
            elif action == 'LOAD_MARKET_DATA':
                print(f"   💡 Action: Load market prices from FMP API")
    
    def create_data_quality_matrix(self, status_df: pd.DataFrame):
        """Create matrix showing data quality and completeness metrics"""
        print(f"\n{'='*120}")
        print("🔍 DATA QUALITY & COMPLETENESS MATRIX")
        print("="*120)
        
        # Calculate data completeness percentages
        total = len(status_df)
        
        quality_metrics = {
            'Financial Data': status_df['financial_raw'].sum(),
            'Market Data (Raw)': status_df['market_raw'].sum(),
            'Market Data (Daily)': status_df['market_daily'].sum(),
            'Analytics Data': status_df['analytics'].sum()
        }
        
        print(f"{'DATA TYPE':<25} {'COUNT':<8} {'TOTAL':<8} {'%':<8} {'VISUAL PROGRESS':<30}")
        print("-" * 80)
        
        for data_type, count in quality_metrics.items():
            percentage = (count / total) * 100
            
            # Create visual progress bar
            filled = int(percentage / 4)  # Scale to 25 chars
            progress_bar = "█" * filled + "░" * (25 - filled)
            
            print(f"{data_type:<25} {count:<8} {total:<8} {percentage:<7.1f}% {progress_bar}")
        
        # Gap analysis
        print(f"\n🔍 GAP ANALYSIS:")
        
        # Companies that should have market data but don't
        should_have_market = status_df['financial_raw'] == True
        has_market = status_df['market_raw'] == True
        market_gap = should_have_market.sum() - has_market.sum()
        
        # Companies that should have daily market data but don't  
        should_have_daily = status_df['market_raw'] == True
        has_daily = status_df['market_daily'] == True
        daily_gap = should_have_daily.sum() - has_daily.sum()
        
        # Companies that should have analytics but don't
        should_have_analytics = (status_df['financial_raw'] == True) & (status_df['market_daily'] == True)
        has_analytics = status_df['analytics'] == True
        analytics_gap = should_have_analytics.sum() - has_analytics.sum()
        
        print(f"   📊 Market data gap: {market_gap} companies with financial data lack market data")
        print(f"   📊 Daily processing gap: {daily_gap} companies with raw market data lack daily processing")
        print(f"   📊 Analytics gap: {analytics_gap} companies ready for analytics but not processed")
        
        return quality_metrics

def main():
    """Generate comprehensive visual matrices"""
    print("🎨 TDB PIPELINE VISUAL MATRIX GENERATOR")
    print("="*120)
    
    # Get pipeline status
    monitor = TDBPipelineMonitor()
    print("📊 Loading pipeline status...")
    status_df = monitor.get_pipeline_status()
    
    # Create visual matrix generator
    matrix = PipelineVisualMatrix()
    
    # Generate all matrices
    print("\n🎯 Generating comprehensive visual matrices...")
    
    # 1. Detailed company-by-company matrix
    stage_counts = matrix.create_detailed_matrix(status_df)
    
    # 2. S&P 500 focus matrix
    sp500_summary = matrix.create_s_and_p_500_focus_matrix(status_df)
    
    # 3. Processing action matrix
    matrix.create_processing_action_matrix(status_df)
    
    # 4. Data quality matrix
    quality_metrics = matrix.create_data_quality_matrix(status_df)
    
    # Export detailed CSV
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    detailed_file = f"pipeline_detailed_matrix_{timestamp}.csv"
    
    # Add additional computed columns for export and sort by completeness
    export_df = status_df.copy()
    export_df['financial_icon'] = export_df['financial_raw'].apply(lambda x: '✅' if x else '❌')
    export_df['market_raw_icon'] = export_df['market_raw'].apply(lambda x: '✅' if x else '❌')
    export_df['market_daily_icon'] = export_df['market_daily'].apply(lambda x: '✅' if x else '❌')
    export_df['analytics_icon'] = export_df['analytics'].apply(lambda x: '✅' if x else '❌')
    export_df['completeness_score'] = (
        export_df['financial_raw'].astype(int) * 4 +
        export_df['market_raw'].astype(int) * 3 +
        export_df['market_daily'].astype(int) * 2 +
        export_df['analytics'].astype(int) * 1
    )
    
    # Sort by completeness (highest to lowest), then by ticker
    export_df = export_df.sort_values(['completeness_score', 'ticker'], ascending=[False, True])
    
    filepath = f"/Users/gabrielblehaut/Desktop/TDB/{detailed_file}"
    export_df.to_csv(filepath, index=False)
    
    print(f"\n{'='*120}")
    print("✅ VISUAL MATRIX GENERATION COMPLETE")
    print(f"💾 Detailed matrix saved to: {detailed_file}")
    print(f"📊 Total companies analyzed: {len(status_df):,}")
    print(f"🎯 Ready for processing: {len(status_df[status_df['ready_for_next'].isin(['RUN_MARKET_PROCESSING', 'RUN_ANALYTICS_ETL'])]):,}")
    
    return export_df

if __name__ == "__main__":
    matrix_df = main()