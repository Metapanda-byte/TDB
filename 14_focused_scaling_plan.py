#!/usr/bin/env python3
"""
TDB Focused Scaling Plan
Based on actual data analysis - practical next steps
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_context, get_supabase
from datetime import datetime
import logging

logger = logging.getLogger(__name__)
ctx = get_context()

class FocusedScaling:
    """Practical scaling based on actual data gaps"""
    
    def __init__(self):
        self.supabase = get_supabase()
    
    def analyze_current_state(self) -> dict:
        """Analyze actual current state for scaling decisions"""
        
        print("📊 CURRENT STATE ANALYSIS")
        print("="*50)
        
        # Get all companies
        companies = self.supabase.table('companies').select('id, ticker').execute()
        all_tickers = [c['ticker'] for c in companies.data]
        
        # Check daily analytics coverage
        daily_analytics = self.supabase.table('company_financials_analytics_daily').select('ticker').execute()
        daily_tickers = list(set([d['ticker'] for d in daily_analytics.data if d['ticker']]))
        
        # Check segment coverage
        segments = self.supabase.table('segment_data').select('company_id').execute()
        segment_company_ids = list(set([s['company_id'] for s in segments.data]))
        segment_tickers = []
        for company in companies.data:
            if company['id'] in segment_company_ids:
                segment_tickers.append(company['ticker'])
        
        # Check market data coverage
        market_data = self.supabase.table('market_data_daily').select('ticker').execute()
        market_tickers = list(set([m['ticker'] for m in market_data.data if m['ticker']]))
        
        analysis = {
            'total_companies': len(all_tickers),
            'daily_analytics': {
                'covered': len(daily_tickers),
                'missing': len(all_tickers) - len(daily_tickers),
                'tickers': daily_tickers,
                'missing_tickers': [t for t in all_tickers if t not in daily_tickers]
            },
            'segment_data': {
                'covered': len(segment_tickers),
                'missing': len(all_tickers) - len(segment_tickers),
                'tickers': segment_tickers,
                'missing_tickers': [t for t in all_tickers if t not in segment_tickers]
            },
            'market_data': {
                'covered': len(market_tickers),
                'missing': len(all_tickers) - len(market_tickers),
                'tickers': market_tickers,
                'missing_tickers': [t for t in all_tickers if t not in market_tickers]
            }
        }
        
        # Print summary
        print(f"Total companies: {analysis['total_companies']}")
        print(f"Daily analytics: {analysis['daily_analytics']['covered']}/{analysis['total_companies']} companies")
        print(f"Segment data: {analysis['segment_data']['covered']}/{analysis['total_companies']} companies") 
        print(f"Market data: {analysis['market_data']['covered']}/{analysis['total_companies']} companies")
        
        return analysis
    
    def create_scaling_priorities(self, analysis: dict) -> dict:
        """Create prioritized scaling plan based on gaps"""
        
        print(f"\\n🎯 SCALING PRIORITIES")
        print("="*50)
        
        priorities = {
            'Priority 1 - Market Data Expansion': {
                'description': 'Expand market_data_daily from 1 to all 27 companies',
                'impact': 'Enables daily analytics for all companies',
                'effort': 'Medium - requires API connections',
                'timeline': '2-3 weeks',
                'companies_affected': analysis['market_data']['missing'],
                'records_added': analysis['market_data']['missing'] * 1000,  # ~1000 trading days per company
                'governance': 'Auto-catalog market_data_daily table'
            },
            'Priority 2 - Daily Analytics Completion': {
                'description': 'Run daily ETL for remaining 26 companies',
                'impact': 'Complete peer comparison and sector analysis',
                'effort': 'Low - ETL pipeline already exists',
                'timeline': '1 week',
                'companies_affected': analysis['daily_analytics']['missing'],
                'records_added': analysis['daily_analytics']['missing'] * 1000,
                'governance': 'Auto-update aggregation tables'
            },
            'Priority 3 - Segment Data Completion': {
                'description': 'Add segment breakdowns for 15 missing companies',
                'impact': 'Business unit analysis across portfolio',
                'effort': 'Medium - requires 10-K data parsing',
                'timeline': '3-4 weeks',
                'companies_affected': analysis['segment_data']['missing'],
                'records_added': analysis['segment_data']['missing'] * 6,  # ~6 segments per company
                'governance': 'Update segment_data catalog'
            },
            'Priority 4 - Historical Backfill': {
                'description': 'Extend history from 4-5 years to 10+ years',
                'impact': 'Long-term trend analysis and backtesting',
                'effort': 'High - large data volumes',
                'timeline': '4-6 weeks',
                'companies_affected': analysis['total_companies'],
                'records_added': analysis['total_companies'] * 1300,  # ~5 additional years
                'governance': 'Update date ranges in catalog'
            }
        }
        
        # Print priorities
        for priority, details in priorities.items():
            print(f"\\n{priority}:")
            print(f"  {details['description']}")
            print(f"  Impact: {details['impact']}")
            print(f"  Timeline: {details['timeline']}")
            print(f"  Companies: {len(details['companies_affected'])} affected")
            print(f"  Data: +{details['records_added']:,} records")
        
        return priorities
    
    def estimate_infrastructure_needs(self, priorities: dict) -> dict:
        """Estimate infrastructure requirements for scaling"""
        
        print(f"\\n🏗️ INFRASTRUCTURE REQUIREMENTS")
        print("="*50)
        
        # Calculate total data increase
        total_new_records = sum([p['records_added'] for p in priorities.values()])
        current_records = 31947 + 6668 + 1550  # daily + weekly + monthly
        
        infrastructure = {
            'storage': {
                'current_records': current_records,
                'new_records': total_new_records,
                'total_after_scaling': current_records + total_new_records,
                'storage_increase': f"{total_new_records * 1000 / 1024 / 1024:.1f} MB",  # Rough estimate
                'supabase_tier': 'Current free tier sufficient for now'
            },
            'api_costs': {
                'market_data_feed': '$200-500/month (Financial Modeling Prep or similar)',
                'segment_data': '$100-200/month (SEC EDGAR API + parsing)',
                'historical_backfill': '$500 one-time (bulk historical data)',
                'total_monthly': '$300-700/month'
            },
            'performance': {
                'query_speed': '3-tier system handles scale automatically',
                'indexing': 'Current indexes sufficient',
                'aggregation_impact': 'Weekly/monthly tables scale linearly',
                'bottlenecks': 'Network latency (100-200ms) dominates, not data size'
            },
            'governance_automation': {
                'catalog_updates': 'Auto-discover new tables/columns',
                'etl_tracking': 'All pipeline runs logged automatically',
                'quality_monitoring': 'Data completeness alerts',
                'documentation': 'CLAUDE.md updated automatically'
            }
        }
        
        print(f"Current data: {infrastructure['storage']['current_records']:,} records")
        print(f"After scaling: {infrastructure['storage']['total_after_scaling']:,} records")
        print(f"Storage increase: {infrastructure['storage']['storage_increase']}")
        print(f"\\nEstimated costs: {infrastructure['api_costs']['total_monthly']}")
        print(f"\\nPerformance: {infrastructure['performance']['query_speed']}")
        
        return infrastructure
    
    def create_execution_roadmap(self, priorities: dict) -> dict:
        """Create week-by-week execution plan"""
        
        print(f"\\n📅 EXECUTION ROADMAP")
        print("="*50)
        
        roadmap = {
            'Week 1': {
                'focus': 'Daily Analytics Completion',
                'tasks': [
                    'Verify market_data exists for all companies',
                    'Run daily ETL for 5 companies (test batch)',
                    'Update aggregation tables',
                    'Validate 3-tier performance'
                ],
                'deliverable': '5 additional companies with full analytics',
                'governance': 'Update catalog, track ETL runs'
            },
            'Week 2': {
                'focus': 'Complete Daily Analytics',
                'tasks': [
                    'Run daily ETL for remaining 21 companies',
                    'Rebuild weekly/monthly aggregations',
                    'Performance testing with full dataset',
                    'Update documentation'
                ],
                'deliverable': 'All 27 companies with daily analytics',
                'governance': 'Full catalog update, lineage documentation'
            },
            'Week 3-4': {
                'focus': 'Market Data Expansion',
                'tasks': [
                    'Set up API connections for market data',
                    'Backfill market_data_daily for all companies',
                    'Validate data quality',
                    'Update market data pipeline'
                ],
                'deliverable': 'Complete market data coverage',
                'governance': 'Auto-catalog market data feeds'
            },
            'Week 5-7': {
                'focus': 'Segment Data Completion',
                'tasks': [
                    'Parse 10-K filings for missing companies',
                    'Create segment data structure',
                    'Load segment breakdowns',
                    'Validate segment completeness'
                ],
                'deliverable': 'Business segments for all major companies',
                'governance': 'Update segment catalog and documentation'
            },
            'Week 8-12': {
                'focus': 'Historical Backfill',
                'tasks': [
                    'Procure historical data feeds',
                    'Backfill market data (2015-2020)',
                    'Backfill financial data',
                    'Rebuild all aggregations'
                ],
                'deliverable': '10+ years of historical data',
                'governance': 'Update date ranges, validate lineage'
            }
        }
        
        for week, plan in roadmap.items():
            print(f"\\n{week}: {plan['focus']}")
            print(f"  Deliverable: {plan['deliverable']}")
            print(f"  Key tasks: {len(plan['tasks'])} items")
        
        return roadmap
    
    def calculate_roi(self, analysis: dict, infrastructure: dict) -> dict:
        """Calculate return on investment for scaling"""
        
        print(f"\\n💰 SCALING ROI ANALYSIS")
        print("="*50)
        
        roi = {
            'costs': {
                'development_time': '40-60 hours @ $100/hour = $4,000-6,000',
                'data_feeds': '$300-700/month',
                'infrastructure': '$0 (current Supabase sufficient)',
                'total_first_year': '$7,600-14,400'
            },
            'benefits': {
                'complete_peer_analysis': 'Compare all 27 companies across metrics',
                'sector_rotation': 'Track sector performance and rotation',
                'risk_management': 'Portfolio diversification analysis',
                'backtesting': '10+ years for strategy validation',
                'business_intelligence': 'Segment-level competitive analysis',
                'time_savings': '10+ hours/week research time saved'
            },
            'use_cases_enabled': [
                'Multi-company peer analysis (27 vs 1)',
                'Sector ETF comparison and analysis',
                'Long-term trend analysis (10+ years)',
                'Business unit competitive analysis',
                'Portfolio optimization and rebalancing',
                'Risk factor identification',
                'Earnings season preparation',
                'Market timing strategies'
            ],
            'value_quantification': {
                'research_time_saved': '520 hours/year @ $100/hour = $52,000',
                'investment_performance': 'Better decisions worth 1-2% annual returns',
                'competitive_advantage': 'Proprietary analysis capabilities',
                'roi_multiple': '4-10x in first year'
            }
        }
        
        print(f"Investment: {roi['costs']['total_first_year']}")
        print(f"Time savings: {roi['value_quantification']['research_time_saved']}")
        print(f"ROI multiple: {roi['value_quantification']['roi_multiple']}")
        
        print(f"\\nKey use cases enabled:")
        for use_case in roi['use_cases_enabled'][:5]:
            print(f"  • {use_case}")
        
        return roi

def main():
    """Execute focused scaling analysis"""
    
    print("🚀 TDB FOCUSED SCALING ANALYSIS")
    print("="*60)
    
    scaler = FocusedScaling()
    
    # 1. Analyze current state
    analysis = scaler.analyze_current_state()
    
    # 2. Create scaling priorities
    priorities = scaler.create_scaling_priorities(analysis)
    
    # 3. Estimate infrastructure needs
    infrastructure = scaler.estimate_infrastructure_needs(priorities)
    
    # 4. Create execution roadmap
    roadmap = scaler.create_execution_roadmap(priorities)
    
    # 5. Calculate ROI
    roi = scaler.calculate_roi(analysis, infrastructure)
    
    print(f"\\n" + "="*60)
    print("✅ SCALING ANALYSIS COMPLETE")
    print(f"\\n🎯 Next Action: Start with Week 1 - Daily Analytics Completion")
    print(f"📊 Expected Outcome: 27 companies with full analytics coverage")
    print(f"🛡️ Governance: All scaling tracked and cataloged automatically")

if __name__ == "__main__":
    main()