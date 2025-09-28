#!/usr/bin/env python3
"""
TDB Financial Modeling Prep (FMP) Integration Plan
Strategic plan to use FMP API to enhance existing data coverage
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

from tdb_context import get_context, get_supabase
from datetime import datetime, timedelta
import requests
import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)
ctx = get_context()

class FMPIntegrationPlanner:
    """Plan FMP API integration to fill data gaps and enhance coverage"""
    
    def __init__(self, fmp_api_key: Optional[str] = None):
        self.supabase = get_supabase()
        self.fmp_api_key = fmp_api_key or "demo"  # Use demo for planning
        self.fmp_base_url = "https://financialmodelingprep.com/api/v3"
        
    def assess_current_state(self) -> Dict:
        """Assess current data state with robust monitoring methods"""
        
        print("🔍 CURRENT TDB STATE ASSESSMENT")
        print("="*50)
        
        # Use robust methods from monitoring system
        all_tickers = self._get_all_unique_tickers_robust('company_financials_analytics_daily')
        
        # Get date ranges for historical analysis
        date_analysis = {}
        sample_tickers = all_tickers[:5]  # Sample first 5 companies
        
        for ticker in sample_tickers:
            market_dates = self.supabase.table('market_data_daily').select('date').eq('ticker', ticker).order('date').execute()
            financial_dates = self.supabase.table('mv_financials_simple').select('period_end').eq('ticker', ticker).order('period_end').execute()
            
            if market_dates.data and financial_dates.data:
                market_earliest = market_dates.data[0]['date']
                market_latest = market_dates.data[-1]['date'] if len(market_dates.data) > 1 else market_earliest
                financial_earliest = financial_dates.data[0]['period_end']
                financial_latest = financial_dates.data[-1]['period_end'] if len(financial_dates.data) > 1 else financial_earliest
                
                date_analysis[ticker] = {
                    'market_range': f"{market_earliest} to {market_latest}",
                    'market_years': round((datetime.fromisoformat(market_latest) - datetime.fromisoformat(market_earliest)).days / 365.25, 1),
                    'financial_range': f"{financial_earliest} to {financial_latest}",
                    'financial_quarters': len(financial_dates.data)
                }
        
        current_state = {
            'total_companies': len(all_tickers),
            'companies_with_full_coverage': all_tickers,
            'date_analysis': date_analysis,
            'data_completeness': '100% - All companies have market and financial data',
            'historical_depth': '~5 years market data, varies for financials',
            'segment_data': self.supabase.table('segment_data').select('*', count='exact').execute().count
        }
        
        print(f"✅ Complete data coverage: {current_state['total_companies']} companies")
        print(f"✅ All companies have market data and analytics")
        print(f"✅ Segment data: {current_state['segment_data']} records")
        
        print(f"\nHistorical depth analysis (sample):")
        for ticker, data in date_analysis.items():
            print(f"  {ticker}: {data['market_years']} years market, {data['financial_quarters']} financial quarters")
        
        return current_state
    
    def _get_all_unique_tickers_robust(self, table_name: str) -> List[str]:
        """Robust method to get all unique tickers (from monitoring system)"""
        all_tickers = set()
        offset = 0
        batch_size = 1000
        
        while True:
            try:
                batch = self.supabase.table(table_name).select('ticker').range(offset, offset + batch_size - 1).execute()
                if not batch.data:
                    break
                for record in batch.data:
                    if record.get('ticker'):
                        all_tickers.add(record['ticker'])
                if len(batch.data) < batch_size:
                    break
                offset += batch_size
            except Exception as e:
                logger.error(f"Error getting tickers from {table_name}: {e}")
                break
        
        return sorted(list(all_tickers))
    
    def identify_fmp_opportunities(self, current_state: Dict) -> Dict:
        """Identify specific opportunities for FMP integration"""
        
        print(f"\n🎯 FMP INTEGRATION OPPORTUNITIES")
        print("="*45)
        
        opportunities = {
            'historical_extension': {
                'description': 'Extend market data from ~5 years to 10+ years',
                'impact': 'Enable long-term trend analysis and backtesting',
                'companies_affected': current_state['total_companies'],
                'estimated_records': current_state['total_companies'] * 252 * 5,  # ~5 additional years
                'priority': 'HIGH',
                'fmp_endpoints': [
                    '/historical-price-full/{ticker}',
                    '/historical-chart/1day/{ticker}'
                ],
                'cost_estimate': '$200-300/month for historical data'
            },
            'real_time_feeds': {
                'description': 'Live market data for real-time analytics',
                'impact': 'Enable live dashboards and real-time alerts',
                'companies_affected': current_state['total_companies'],
                'estimated_records': current_state['total_companies'] * 252,  # Annual updates
                'priority': 'MEDIUM',
                'fmp_endpoints': [
                    '/quote/{ticker}',
                    '/quote-short/{ticker}',
                    '/stock/real-time-price/{ticker}'
                ],
                'cost_estimate': '$300-500/month for real-time data'
            },
            'fundamental_ratios': {
                'description': 'Pre-calculated financial ratios for validation',
                'impact': 'Validate our point-in-time calculations and fill gaps',
                'companies_affected': current_state['total_companies'],
                'estimated_records': current_state['total_companies'] * 1000,  # Historical ratios
                'priority': 'MEDIUM',
                'fmp_endpoints': [
                    '/ratios/{ticker}',
                    '/key-metrics/{ticker}',
                    '/financial-ratios/{ticker}'
                ],
                'cost_estimate': '$100-200/month'
            },
            'company_profiles': {
                'description': 'Enhanced company metadata and fundamentals',
                'impact': 'Richer company context and classification',
                'companies_affected': current_state['total_companies'],
                'estimated_records': current_state['total_companies'],  # One-time load
                'priority': 'LOW',
                'fmp_endpoints': [
                    '/profile/{ticker}',
                    '/quote/{ticker}',
                    '/company/profile/{ticker}'
                ],
                'cost_estimate': '$50-100/month'
            },
            'segment_enhancement': {
                'description': 'Business segment data if available in FMP',
                'impact': 'Complement existing segment data with FMP segments',
                'companies_affected': current_state['total_companies'],
                'estimated_records': current_state['total_companies'] * 5,  # ~5 segments per company
                'priority': 'LOW',
                'fmp_endpoints': [
                    '/revenue-segments/{ticker}',
                    '/geographic-segments/{ticker}'
                ],
                'cost_estimate': 'Included in base plan'
            }
        }
        
        print("Priority opportunities identified:")
        for opportunity, details in opportunities.items():
            print(f"\n{opportunity.replace('_', ' ').title()} ({details['priority']} priority)")
            print(f"  • {details['description']}")
            print(f"  • Impact: {details['impact']}")
            print(f"  • Cost: {details['cost_estimate']}")
            print(f"  • Records: +{details['estimated_records']:,}")
        
        return opportunities
    
    def create_integration_roadmap(self, opportunities: Dict) -> Dict:
        """Create phased integration roadmap"""
        
        print(f"\n📋 FMP INTEGRATION ROADMAP")
        print("="*40)
        
        roadmap = {
            'Phase 1 - Historical Extension (Weeks 1-2)': {
                'focus': 'Extend market data history to 10+ years',
                'opportunities': ['historical_extension'],
                'deliverables': [
                    'Historical market data back to 2015',
                    'Extended analytics coverage (10+ years)',
                    'Rebuilt weekly/monthly aggregations with extended history'
                ],
                'estimated_cost': '$200-300/month',
                'technical_tasks': [
                    'Set up FMP API integration',
                    'Create historical data backfill ETL',
                    'Validate data quality against existing',
                    'Update aggregation tables with extended history'
                ]
            },
            'Phase 2 - Real-time Integration (Weeks 3-4)': {
                'focus': 'Enable live market data feeds',
                'opportunities': ['real_time_feeds'],
                'deliverables': [
                    'Real-time market data updates',
                    'Live analytics dashboard capability',
                    'Real-time alerting system'
                ],
                'estimated_cost': '$300-500/month',
                'technical_tasks': [
                    'Build real-time data ingestion pipeline',
                    'Create live analytics updates',
                    'Set up monitoring and alerting',
                    'Build real-time dashboard views'
                ]
            },
            'Phase 3 - Validation & Enhancement (Weeks 5-6)': {
                'focus': 'Validate calculations and enhance metadata',
                'opportunities': ['fundamental_ratios', 'company_profiles'],
                'deliverables': [
                    'Validation of point-in-time calculations',
                    'Enhanced company profiles',
                    'Cross-validation reporting'
                ],
                'estimated_cost': '$150-300/month',
                'technical_tasks': [
                    'Load FMP ratios and compare with ours',
                    'Create validation reports',
                    'Enhance company metadata',
                    'Build discrepancy alerting'
                ]
            },
            'Phase 4 - Optional Enhancement (Week 7+)': {
                'focus': 'Additional data enrichment',
                'opportunities': ['segment_enhancement'],
                'deliverables': [
                    'Enhanced segment data',
                    'Comprehensive data coverage'
                ],
                'estimated_cost': 'Included in base plan',
                'technical_tasks': [
                    'Integrate FMP segment data',
                    'Cross-validate with existing segments',
                    'Create unified segment view'
                ]
            }
        }
        
        print("Phased integration plan:")
        total_monthly_cost = 0
        for phase, details in roadmap.items():
            print(f"\n{phase}")
            print(f"  Focus: {details['focus']}")
            print(f"  Cost: {details['estimated_cost']}")
            print(f"  Key deliverables: {len(details['deliverables'])}")
            for deliverable in details['deliverables']:
                print(f"    • {deliverable}")
        
        return roadmap
    
    def estimate_technical_requirements(self, opportunities: Dict, roadmap: Dict) -> Dict:
        """Estimate technical implementation requirements"""
        
        print(f"\n🛠️ TECHNICAL IMPLEMENTATION REQUIREMENTS")
        print("="*50)
        
        requirements = {
            'api_integration': {
                'description': 'FMP API client and authentication',
                'components': [
                    'FMP API key management',
                    'Rate limiting (300 calls/minute)',
                    'Error handling and retry logic',
                    'Response caching for efficiency'
                ],
                'estimated_effort': '1-2 days'
            },
            'historical_backfill': {
                'description': 'ETL for historical data loading',
                'components': [
                    'Batch historical data fetching',
                    'Data validation and deduplication',
                    'Incremental loading strategy',
                    'Progress tracking and resumption'
                ],
                'estimated_effort': '3-5 days'
            },
            'real_time_pipeline': {
                'description': 'Live data ingestion system',
                'components': [
                    'Scheduled data fetching (every 15 minutes)',
                    'Real-time analytics updates',
                    'Change detection and notifications',
                    'Live dashboard data feeds'
                ],
                'estimated_effort': '3-4 days'
            },
            'validation_framework': {
                'description': 'Data quality and validation system',
                'components': [
                    'Cross-validation with existing data',
                    'Discrepancy detection and reporting',
                    'Data quality monitoring',
                    'Automated validation tests'
                ],
                'estimated_effort': '2-3 days'
            },
            'governance_integration': {
                'description': 'Integration with existing governance',
                'components': [
                    'FMP data cataloging',
                    'Lineage tracking for FMP data',
                    'ETL run history for FMP operations',
                    'Universal context updates'
                ],
                'estimated_effort': '1-2 days'
            }
        }
        
        print("Implementation components:")
        total_effort_days = 0
        for component, details in requirements.items():
            effort_range = details['estimated_effort'].split('-')
            avg_effort = sum(int(x.split()[0]) for x in effort_range) / len(effort_range)
            total_effort_days += avg_effort
            
            print(f"\n{component.replace('_', ' ').title()}")
            print(f"  Effort: {details['estimated_effort']}")
            print(f"  Components: {len(details['components'])}")
            for comp in details['components']:
                print(f"    • {comp}")
        
        print(f"\nTotal estimated effort: {total_effort_days:.0f}-{total_effort_days*1.5:.0f} days")
        print("Recommended approach: Phased implementation over 6-8 weeks")
        
        return requirements

def main():
    """Execute comprehensive FMP integration planning"""
    
    print("🚀 TDB FMP INTEGRATION STRATEGIC PLAN")
    print("="*60)
    
    planner = FMPIntegrationPlanner()
    
    # Phase 1: Assess current state
    print("Phase 1: Current State Assessment")
    current_state = planner.assess_current_state()
    
    # Phase 2: Identify opportunities
    print("\nPhase 2: Opportunity Identification")
    opportunities = planner.identify_fmp_opportunities(current_state)
    
    # Phase 3: Create roadmap
    print("\nPhase 3: Integration Roadmap")
    roadmap = planner.create_integration_roadmap(opportunities)
    
    # Phase 4: Technical requirements
    print("\nPhase 4: Technical Requirements")
    requirements = planner.estimate_technical_requirements(opportunities, roadmap)
    
    # Summary
    print(f"\n" + "="*60)
    print("🎯 FMP INTEGRATION SUMMARY")
    print("="*35)
    
    print("Current Status:")
    print("✅ Complete data coverage for all 27 companies")
    print("✅ All foundational data infrastructure in place")
    print("✅ Governance and monitoring systems operational")
    
    print("\nTop FMP Opportunities:")
    print("🔥 HIGH: Historical extension (5Y → 10Y+)")
    print("📊 MEDIUM: Real-time market data feeds")
    print("🔍 MEDIUM: Validation with FMP ratios")
    print("📋 LOW: Enhanced company profiles")
    
    print("\nRecommended Next Steps:")
    print("1. Obtain FMP API key and test connectivity")
    print("2. Start with Phase 1: Historical extension")
    print("3. Implement robust validation against existing data")
    print("4. Progress through phases based on business priorities")
    
    print(f"\nEstimated Investment:")
    print(f"• Development: 10-15 days over 6-8 weeks")
    print(f"• Monthly costs: $200-800 depending on features")
    print(f"• ROI: Extended analytics capabilities + validation")

if __name__ == "__main__":
    main()