#!/usr/bin/env python3
"""
Generate all stocks JSON for landing page stock module.
Outputs: landing_page/data/all_stocks.json
Columns mirror the Google Sheet plus sparkline.
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import os
import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

import pandas as pd

from tdb_context import get_supabase


def safe_float(x: Optional[float]) -> Optional[float]:
    try:
        if x is None:
            return None
        f = float(x)
        if pd.isna(f):
            return None
        return f
    except Exception:
        return None


def pct(curr: Optional[float], base: Optional[float]) -> Optional[float]:
    if curr is None or base is None or base == 0:
        return None
    return (float(curr) / float(base) - 1.0) * 100.0


def compute_cagr(start: Optional[float], end: Optional[float], years: float) -> Optional[float]:
    if start is None or end is None or start <= 0 or years <= 0:
        return None
    return ((float(end) / float(start)) ** (1.0 / years) - 1.0) * 100.0


def get_latest_snapshots(supabase) -> pd.DataFrame:
    res = supabase.table('company_financials_analytics_daily').select('*').order('date', desc=True).limit(300000).execute()
    df = pd.DataFrame(res.data or [])
    if df.empty:
        return df
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values(['ticker', 'date']).groupby('ticker').tail(1)
    return df


def get_history_prices(supabase, ticker: str, end_dt: datetime) -> pd.DataFrame:
    start_dt = end_dt - timedelta(days=365)
    res = supabase.table('company_financials_analytics_daily').select('date,price_usd').eq('ticker', ticker) \
        .gte('date', start_dt.date().isoformat()).lte('date', end_dt.date().isoformat()).order('date').execute()
    df = pd.DataFrame(res.data or [])
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
        df['price_usd'] = pd.to_numeric(df['price_usd'], errors='coerce')
        df = df.dropna(subset=['price_usd'])
    return df


def equity_latest(supabase, company_id: str) -> Optional[float]:
    res = supabase.table('financial_statements').select('period_end, statement_type, data') \
        .eq('company_id', company_id).eq('statement_type', 'balance').order('period_end', desc=True).limit(1).execute()
    if not res.data:
        return None
    data = res.data[0].get('data') or {}
    v = data.get('totalStockholdersEquity') or data.get('totalShareholderEquity') or data.get('totalShareholdersEquity')
    try:
        return float(v) if v is not None else None
    except Exception:
        return None


def revenue_and_ebitda_series(supabase, company_id: str) -> (List[float], List[float]):
    res = supabase.table('financial_statements').select('period_end, period_type, statement_type, revenue_usd, revenue, ebitda_usd, ebitda') \
        .eq('company_id', company_id).eq('statement_type', 'income').order('period_end').execute()
    df = pd.DataFrame(res.data or [])
    if df.empty:
        return [], []
    df = df[df['period_type'].str.lower().str.startswith(('y', 'annual'))] if 'period_type' in df else df
    def pick(row, usd_col, native_col):
        val = row.get(usd_col)
        if val is None:
            val = row.get(native_col)
        return safe_float(val)
    rev = [pick(r, 'revenue_usd', 'revenue') for _, r in df.iterrows()]
    ebitda = [pick(r, 'ebitda_usd', 'ebitda') for _, r in df.iterrows()]
    return rev, ebitda


def get_segment_data(supabase, company_id: str):
    """Fetch latest segment data for a company"""
    try:
        # Get latest period with segment data
        result = supabase.table('segment_data').select('segment_type, segment_name, revenue').eq('company_id', company_id).order('period_end', desc=True).limit(20).execute()
        
        if not result.data:
            return None, None
            
        product_segments = []
        geo_segments = []
        
        for seg in result.data:
            if seg['revenue'] and seg['revenue'] > 0:
                segment_data = {
                    'name': seg['segment_name'],
                    'value': float(seg['revenue'])
                }
                if seg['segment_type'] == 'product':
                    product_segments.append(segment_data)
                elif seg['segment_type'] == 'geographic':
                    geo_segments.append(segment_data)
        
        # Return top segments by value
        product_segments = sorted(product_segments, key=lambda x: x['value'], reverse=True)[:5]
        geo_segments = sorted(geo_segments, key=lambda x: x['value'], reverse=True)[:5]
        
        return (product_segments if product_segments else None, 
                geo_segments if geo_segments else None)
    except:
        return None, None

def build_row(supabase, snap: pd.Series, companies_map: Dict[str, Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    ticker = snap['ticker']
    company = companies_map.get(ticker, {})
    company_id = company.get('id')
    end_dt = pd.to_datetime(snap['date']).to_pydatetime()

    # Prices history
    hist = get_history_prices(supabase, ticker, end_dt)
    if hist.empty:
        return None
    price_curr = safe_float(hist['price_usd'].iloc[-1])
    price_high = safe_float(hist['price_usd'].max())
    price_low = safe_float(hist['price_usd'].min())

    # Financial series
    rev_series, ebitda_series = revenue_and_ebitda_series(supabase, company_id) if company_id else ([], [])

    # Derived metrics
    market_cap = safe_float(snap.get('market_cap_usd'))
    total_debt = safe_float(snap.get('total_debt_pit'))
    cash = safe_float(snap.get('cash_pit'))
    net_debt = safe_float(snap.get('net_debt_pit'))
    if net_debt is None and (total_debt is not None or cash is not None):
        net_debt = (total_debt or 0.0) - (cash or 0.0)
    ev = safe_float(snap.get('enterprise_value'))
    if ev is None and market_cap is not None:
        ev = market_cap + (net_debt or 0.0)

    ltm_rev = safe_float(snap.get('ltm_revenue_pit'))
    ltm_ebitda = safe_float(snap.get('ltm_ebitda_pit'))

    ev_rev = (ev / ltm_rev) if (ev is not None and ltm_rev and ltm_rev != 0) else None
    ev_ebitda = (ev / ltm_ebitda) if (ev is not None and ltm_ebitda and ltm_ebitda != 0) else None

    # Growth and margins from annual series
    rev_growth_1y = None
    rev_cagr_5y = None
    ebitda_margin = None
    ebitda_margin_5y = None

    if len(rev_series) >= 2:
        rev_growth_1y = pct(rev_series[-1], rev_series[-2])
    if len(rev_series) >= 6:
        rev_cagr_5y = compute_cagr(rev_series[-6], rev_series[-1], 5)
    if rev_series and ebitda_series:
        if rev_series[-1] and rev_series[-1] != 0 and ebitda_series[-1] is not None:
            ebitda_margin = (ebitda_series[-1] / rev_series[-1]) * 100.0
        if len(rev_series) >= 6 and len(ebitda_series) >= 6:
            margins = []
            for i in range(-6, 0):
                if rev_series[i] and rev_series[i] != 0 and ebitda_series[i] is not None:
                    margins.append(ebitda_series[i] / rev_series[i])
            if margins:
                ebitda_margin_5y = (sum(margins) / len(margins)) * 100.0

    # P/B
    equity = equity_latest(supabase, company_id) if company_id else None
    pb = (market_cap / equity) if (market_cap is not None and equity and equity != 0) else None
    
    # Get segment data
    product_segments, geo_segments = get_segment_data(supabase, company_id) if company_id else (None, None)

    row = {
        'Ticker': ticker,
        'Company name': company.get('name'),
        'Industry': company.get('industry'),
        'Short description': company.get('short_description'),
        'Key products and services': company.get('key_products_services'),
        'market cap': market_cap,
        'net debt': net_debt,
        'EV': ev,
        'Current share price': price_curr,
        'Share price vs. 52w H': pct(price_curr, price_high),
        'Share price vs. 52w L': pct(price_curr, price_low),
        '1y revenue growth': rev_growth_1y,
        'last5y revenue CAGR': rev_cagr_5y,
        'EBITDA margin': ebitda_margin,
        'Last 5y EBITDA margin': ebitda_margin_5y,
        'EV / LTM Revenue': ev_rev,
        'EV / LTM EBITDA': ev_ebitda,
        'P / B': pb,
        'sparkline': [round(float(v), 4) for v in hist['price_usd'].tolist()[-90:]],
        'productSegments': product_segments,
        'geoSegments': geo_segments,
    }
    return row


def main():
    out_dir = '/Users/gabrielblehaut/Desktop/TDB/landing_page/data'
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, 'all_stocks.json')

    supabase = get_supabase()

    # Companies map
    comp_res = supabase.table('companies').select('id,ticker,name,industry,short_description,key_products_services').execute()
    companies_map = {r['ticker']: r for r in (comp_res.data or [])}

    snaps = get_latest_snapshots(supabase)
    if snaps.empty:
        print('No analytics data found')
        return

    rows: List[Dict[str, Any]] = []
    for _, s in snaps.iterrows():
        try:
            r = build_row(supabase, s, companies_map)
            if r:
                rows.append(r)
        except Exception as e:
            # Skip problematic ticker, continue
            continue

    payload = {
        'generated_at': datetime.utcnow().isoformat(),
        'count': len(rows),
        'rows': rows
    }

    with open(out_path, 'w') as f:
        json.dump(payload, f)
    print(f"✅ Wrote {out_path} with {len(rows)} rows")


if __name__ == '__main__':
    main()



