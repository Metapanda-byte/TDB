#!/usr/bin/env python3
"""
Generate top performers JSON for landing page stock module.
Outputs: landing_page/data/top_performers.json
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import os
import json
from datetime import datetime, timedelta, date
from typing import Dict, Any, List, Optional

import pandas as pd

from tdb_context import get_supabase


def pct(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b == 0:
        return None
    return (float(a) / float(b) - 1.0) * 100.0


def safe_float(x: Any) -> Optional[float]:
    try:
        if x is None:
            return None
        f = float(x)
        if pd.isna(f):
            return None
        return f
    except Exception:
        return None


def get_latest_snapshot_df(supabase) -> pd.DataFrame:
    res = supabase.table('company_financials_analytics_daily').select(
        'ticker,date,price_usd,market_cap_usd,pe_ratio,price_to_sales'
    ).order('date', desc=True).limit(200000).execute()
    df = pd.DataFrame(res.data or [])
    if df.empty:
        return df
    # latest per ticker
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values(['ticker', 'date']).groupby('ticker').tail(1)
    return df


def get_history(supabase, ticker: str, end_dt: datetime, days: int = 365) -> pd.DataFrame:
    start_dt = end_dt - timedelta(days=days)
    res = supabase.table('company_financials_analytics_daily').select('date,price_usd').eq('ticker', ticker) \
        .gte('date', start_dt.date().isoformat()).lte('date', end_dt.date().isoformat()).order('date').execute()
    df = pd.DataFrame(res.data or [])
    if not df.empty:
        df['date'] = pd.to_datetime(df['date'])
        df['price_usd'] = pd.to_numeric(df['price_usd'], errors='coerce')
        df = df.dropna(subset=['price_usd'])
    return df


def compute_row(supabase, snap_row: pd.Series) -> Optional[Dict[str, Any]]:
    ticker = snap_row['ticker']
    last_price = safe_float(snap_row.get('price_usd'))
    market_cap = safe_float(snap_row.get('market_cap_usd'))
    pe = safe_float(snap_row.get('pe_ratio'))
    ps = safe_float(snap_row.get('price_to_sales'))
    end_dt = pd.to_datetime(snap_row['date']).to_pydatetime()

    hist = get_history(supabase, ticker, end_dt, 365)
    if hist.empty:
        return None

    p_first_year = safe_float(hist['price_usd'].iloc[0])
    p_last = safe_float(hist['price_usd'].iloc[-1])
    p_high_52w = safe_float(hist['price_usd'].max())

    # YTD
    year_start = datetime(end_dt.year, 1, 1)
    ytd_df = hist[hist['date'] >= pd.to_datetime(year_start)]
    p_start_ytd = safe_float(ytd_df['price_usd'].iloc[0]) if not ytd_df.empty else p_first_year

    row = {
        'ticker': ticker,
        'price': p_last,
        'market_cap': market_cap,
        'pe': pe,
        'ps': ps,
        'pct_ytd': pct(p_last, p_start_ytd),
        'pct_1y': pct(p_last, p_first_year),
        'delta_52w_high_pct': pct(p_last, p_high_52w),
        'sparkline': [round(float(v), 4) for v in hist['price_usd'].tolist()[-90:]],  # last ~90 trading days
    }
    return row


def enrich_company_info(supabase, tickers: List[str]) -> Dict[str, Dict[str, Any]]:
    info = {}
    if not tickers:
        return info
    res = supabase.table('companies').select('ticker, name').in_('ticker', tickers).execute()
    for r in (res.data or []):
        info[r['ticker']] = {'name': r.get('name')}
    return info


def main():
    out_dir = '/Users/gabrielblehaut/Desktop/TDB/landing_page/data'
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, 'top_performers.json')

    supabase = get_supabase()
    snaps = get_latest_snapshot_df(supabase)
    if snaps.empty:
        print('No analytics data found')
        return

    # Compute rows
    rows: List[Dict[str, Any]] = []
    for _, s in snaps.iterrows():
        row = compute_row(supabase, s)
        if row and row.get('pct_1y') is not None:
            rows.append(row)

    # Top 20 by 1Y performance
    rows = sorted(rows, key=lambda r: r.get('pct_1y') or -1e9, reverse=True)[:20]

    # Add company names
    info_map = enrich_company_info(supabase, [r['ticker'] for r in rows])
    for r in rows:
        r['company'] = info_map.get(r['ticker'], {}).get('name')

    payload = {
        'generated_at': datetime.utcnow().isoformat(),
        'rows': rows,
        'columns': [
            'ticker', 'company', 'price', 'market_cap', 'ps', 'pe', 'pct_ytd', 'sparkline', 'pct_1y', 'delta_52w_high_pct'
        ]
    }

    with open(out_path, 'w') as f:
        json.dump(payload, f)
    print(f"✅ Wrote {out_path} with {len(rows)} rows")


if __name__ == '__main__':
    main()



