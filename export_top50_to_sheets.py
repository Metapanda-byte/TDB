#!/usr/bin/env python3
"""
Export Top 50 Companies Metrics to CSV (and optionally Google Sheets)

Fields:
- Ticker, Company name, Industry, short description
- market cap, net debt, EV
- Current share price, Share price vs. 52w H, Share price vs. 52w L
- 1y revenue growth, last5y revenue CAGR
- EBITDA margin, Last 5y EBITDA margin
- EV / LTM Revenue, EV / LTM EBITDA, P / B

Usage:
  python export_top50_to_sheets.py [--sheet SHEET_NAME] [--spreadsheet-id ID]
Requires Supabase creds in environment via tdb_context. For Google Sheets, set GOOGLE_APPLICATION_CREDENTIALS and provide spreadsheet ID.
"""

import sys
sys.path.append('/Users/gabrielblehaut/Desktop/TDB')

import os
import csv
import math
import json
import argparse
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

import pandas as pd
from supabase import create_client

from tdb_context import get_context, get_supabase


def safe_div(n: Optional[float], d: Optional[float]) -> Optional[float]:
    if n is None or d is None:
        return None
    try:
        if d == 0:
            return None
        return float(n) / float(d)
    except Exception:
        return None


def pct_change(curr: Optional[float], base: Optional[float]) -> Optional[float]:
    if curr is None or base is None or base == 0:
        return None
    try:
        return (float(curr) / float(base) - 1.0) * 100.0
    except Exception:
        return None


def compute_cagr(start: Optional[float], end: Optional[float], years: float) -> Optional[float]:
    if start is None or end is None or start <= 0 or years <= 0:
        return None
    try:
        return ((float(end) / float(start)) ** (1.0 / years) - 1.0) * 100.0
    except Exception:
        return None


def fetch_top50_tickers(supabase) -> List[Dict[str, Any]]:
    # Prefer unified_daily_metrics current snapshot if available, else fallback to analytics daily last date
    try:
        # Get latest snapshot from unified_daily_metrics
        res = supabase.table('unified_daily_metrics').select('ticker, date, market_cap_usd').order('date', desc=True).limit(10000).execute()
        df = pd.DataFrame(res.data or [])
        if not df.empty:
            # Keep latest per ticker
            df = df.sort_values(['ticker', 'date']).groupby('ticker').tail(1)
            df = df.sort_values('market_cap_usd', ascending=False)
            tickers = df.head(50)['ticker'].tolist()
            # Load company info
            comp = supabase.table('companies').select('ticker, name, industry, sector, short_description').in_('ticker', tickers).execute()
            info = {c['ticker']: c for c in (comp.data or [])}
            return [info[t] for t in tickers if t in info]
    except Exception:
        pass

    # Fallback: derive from company_financials_analytics_daily
    res = supabase.table('company_financials_analytics_daily').select('ticker, date, market_cap_usd').order('date', desc=True).limit(100000).execute()
    df = pd.DataFrame(res.data or [])
    if df.empty:
        return []
    df = df.sort_values(['ticker', 'date']).groupby('ticker').tail(1)
    df = df.sort_values('market_cap_usd', ascending=False)
    tickers = df.head(50)['ticker'].tolist()
    comp = supabase.table('companies').select('ticker, name, industry, sector, short_description').in_('ticker', tickers).execute()
    info = {c['ticker']: c for c in (comp.data or [])}
    return [info[t] for t in tickers if t in info]


def fetch_latest_snapshot(supabase, ticker: str) -> Optional[Dict[str, Any]]:
    # Pull latest analytics snapshot; prefer unified_daily_metrics
    try:
        u = supabase.table('unified_daily_metrics').select('*').eq('ticker', ticker).order('date', desc=True).limit(1).execute()
        if u.data:
            return u.data[0]
    except Exception:
        pass

    a = supabase.table('company_financials_analytics_daily').select('*').eq('ticker', ticker).order('date', desc=True).limit(1).execute()
    return a.data[0] if a.data else None


def fetch_price_window(supabase, ticker: str, end_date: Optional[str]) -> Dict[str, Optional[float]]:
    # Use market data if available in analytics table as price_usd
    # Look back 365 days from end_date
    if end_date:
        end_dt = datetime.fromisoformat(str(end_date)[:10])
    else:
        end_dt = datetime.utcnow()
    start_dt = end_dt - timedelta(days=365)

    res = supabase.table('company_financials_analytics_daily').select('date, price_usd').eq('ticker', ticker).gte('date', start_dt.date().isoformat()).lte('date', end_dt.date().isoformat()).order('date').execute()
    df = pd.DataFrame(res.data or [])
    if df.empty or 'price_usd' not in df:
        return {'current_price': None, 'high_52w': None, 'low_52w': None, 'vs_high_pct': None, 'vs_low_pct': None}

    current_price = float(df.iloc[-1]['price_usd']) if not pd.isna(df.iloc[-1]['price_usd']) else None
    high_52w = float(df['price_usd'].max()) if df['price_usd'].notna().any() else None
    low_52w = float(df['price_usd'].min()) if df['price_usd'].notna().any() else None
    vs_high = pct_change(current_price, high_52w) if current_price is not None and high_52w is not None else None
    vs_low = pct_change(current_price, low_52w) if current_price is not None and low_52w is not None else None
    return {'current_price': current_price, 'high_52w': high_52w, 'low_52w': low_52w, 'vs_high_pct': vs_high, 'vs_low_pct': vs_low}


def fetch_financial_history(supabase, ticker: str) -> Dict[str, Optional[float]]:
    # Pull annual revenue, ebitda, equity from financial_statements to compute 1y growth and 5y CAGR/margins
    # Prefer USD fields if present
    # fetch company_id first, then query financials
    comp = supabase.table('companies').select('id').eq('ticker', ticker).single().execute()
    if not comp.data:
        return {}
    company_id = comp.data['id']

    fin = supabase.table('financial_statements').select('period_end, period_type, statement_type, revenue_usd, revenue, ebitda_usd, ebitda, data').eq('company_id', company_id).order('period_end').execute()
    df = pd.DataFrame(fin.data or [])
    if df.empty:
        return {}

    # Filter annual totals; for revenue and EBITDA use income statement rows
    income_df = df[(df['statement_type'] == 'income') & (df['period_type'].str.lower().str.startswith(('y', 'annual')))] if 'period_type' in df else df[df['statement_type'] == 'income']
    if income_df.empty:
        income_df = df[df['statement_type'] == 'income']
    income_df = income_df.sort_values('period_end')

    def pick_value(row, usd_col, native_col):
        val = row.get(usd_col)
        if val is None:
            val = row.get(native_col)
        return float(val) if val is not None else None

    # Revenue series (annual)
    rev_series = [(pd.to_datetime(r['period_end']).year, pick_value(r, 'revenue_usd', 'revenue')) for _, r in income_df.iterrows()]
    rev_series = [(y, v) for (y, v) in rev_series if v is not None]

    # EBITDA series (annual)
    ebitda_series = [(pd.to_datetime(r['period_end']).year, pick_value(r, 'ebitda_usd', 'ebitda')) for _, r in income_df.iterrows()]
    ebitda_series = [(y, v) for (y, v) in ebitda_series if v is not None]

    # Equity from balance sheet
    bs_df = df[(df['statement_type'] == 'balance') & (df['period_type'].str.lower().str.startswith(('y', 'annual')))] if 'period_type' in df else df[df['statement_type'] == 'balance']
    bs_df = bs_df.sort_values('period_end')

    def equity_from_row(row):
        # Prefer explicit total_equity; else JSON path totalStockholdersEquity
        if row.get('total_equity') is not None:
            return float(row['total_equity'])
        data = row.get('data') or {}
        if isinstance(data, dict):
            v = data.get('totalStockholdersEquity') or data.get('totalShareholderEquity') or data.get('totalShareholdersEquity')
            if v is not None:
                try:
                    return float(v)
                except Exception:
                    return None
        return None

    equity_series = [(pd.to_datetime(r['period_end']).year, equity_from_row(r)) for _, r in bs_df.iterrows()]
    equity_series = [(y, v) for (y, v) in equity_series if v is not None]

    out: Dict[str, Optional[float]] = {}
    # 1y revenue growth
    if len(rev_series) >= 2:
        last_year, last_rev = rev_series[-1]
        prev_year, prev_rev = rev_series[-2]
        out['rev_growth_1y_pct'] = pct_change(last_rev, prev_rev)
    else:
        out['rev_growth_1y_pct'] = None

    # 5y revenue CAGR (use last and value 5y prior if available)
    if len(rev_series) >= 6:
        end_year, end_rev = rev_series[-1]
        start_year, start_rev = rev_series[-6]
        out['rev_cagr_5y_pct'] = compute_cagr(start_rev, end_rev, 5)
    else:
        out['rev_cagr_5y_pct'] = None

    # EBITDA margin (LTM) fallback to latest annual EBITDA / Revenue if LTM unavailable at export level
    if ebitda_series and rev_series:
        e_last = ebitda_series[-1][1]
        r_last = rev_series[-1][1]
        out['ebitda_margin_pct'] = safe_div(e_last, r_last)
        out['ebitda_margin_pct'] = out['ebitda_margin_pct'] * 100.0 if out['ebitda_margin_pct'] is not None else None
    else:
        out['ebitda_margin_pct'] = None

    # 5y avg EBITDA margin
    if len(ebitda_series) >= 6 and len(rev_series) >= 6:
        e_vals = [v for (_, v) in ebitda_series[-6:]]
        r_vals = [v for (_, v) in rev_series[-6:]]
        pairs = [(e_vals[i], r_vals[i]) for i in range(min(len(e_vals), len(r_vals))) if r_vals[i] not in (None, 0)]
        if pairs:
            margins = [e / r for (e, r) in pairs if e is not None and r is not None and r != 0]
            out['ebitda_margin_5y_avg_pct'] = (sum(margins) / len(margins)) * 100.0 if margins else None
        else:
            out['ebitda_margin_5y_avg_pct'] = None
    else:
        out['ebitda_margin_5y_avg_pct'] = None

    # Latest equity for P/B
    out['book_value_equity'] = equity_series[-1][1] if equity_series else None

    return out


def compute_pb(market_cap: Optional[float], equity: Optional[float]) -> Optional[float]:
    if market_cap is None or equity is None or equity == 0:
        return None
    return float(market_cap) / float(equity)


def compute_ev(market_cap: Optional[float], total_debt: Optional[float], cash: Optional[float], net_debt_pit: Optional[float]) -> (Optional[float], Optional[float]):
    # Prefer explicit net_debt if available
    net_debt = None
    if net_debt_pit is not None:
        net_debt = float(net_debt_pit)
    elif total_debt is not None and cash is not None:
        net_debt = float(total_debt) - float(cash)
    elif total_debt is not None:
        net_debt = float(total_debt)

    if market_cap is None:
        return None, net_debt
    if net_debt is None:
        return float(market_cap), None
    return float(market_cap) + net_debt, net_debt


def export_to_sheets(df: pd.DataFrame, spreadsheet_id: str, sheet_name: str) -> bool:
    try:
        from google.oauth2.service_account import Credentials
        from googleapiclient.discovery import build

        scopes = ['https://www.googleapis.com/auth/spreadsheets']
        credentials = Credentials.from_service_account_file(os.environ['GOOGLE_APPLICATION_CREDENTIALS'], scopes=scopes)
        service = build('sheets', 'v4', credentials=credentials)

        body = {'values': [df.columns.tolist()] + df.values.tolist()}
        range_name = f"{sheet_name}!A1"
        service.spreadsheets().values().update(spreadsheetId=spreadsheet_id, range=range_name, valueInputOption='RAW', body=body).execute()
        return True
    except Exception as e:
        print(f"❌ Google Sheets export failed: {e}")
        return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--spreadsheet-id', help='Google Sheets spreadsheet ID')
    parser.add_argument('--sheet', default='Top50 Metrics', help='Sheet/tab name')
    parser.add_argument('--out', default='top50_metrics.csv', help='Output CSV path')
    args = parser.parse_args()

    ctx = get_context(auto_init=True)
    supabase = get_supabase()

    companies = fetch_top50_tickers(supabase)
    if not companies:
        print("❌ No companies found to export")
        sys.exit(1)

    rows = []
    for c in companies:
        ticker = c['ticker']
        name = c.get('name')
        industry = c.get('industry')
        short_desc = c.get('short_description')

        snap = fetch_latest_snapshot(supabase, ticker)
        if not snap:
            continue
        price = snap.get('price_usd') or snap.get('price')
        market_cap = snap.get('market_cap_usd') or snap.get('mkt_cap') or c.get('mkt_cap')
        total_debt = snap.get('total_debt_pit') or snap.get('total_debt')
        cash = snap.get('cash_pit') or snap.get('cash')
        net_debt_pit = snap.get('net_debt_pit') or snap.get('net_debt')
        ltm_rev = snap.get('ltm_revenue_pit')
        ltm_ebitda = snap.get('ltm_ebitda_pit')
        date = snap.get('date')

        # 52-week window
        price_win = fetch_price_window(supabase, ticker, date)

        # Financial history for growth, margins, equity
        fin_hist = fetch_financial_history(supabase, ticker)
        rev_growth_1y = fin_hist.get('rev_growth_1y_pct')
        rev_cagr_5y = fin_hist.get('rev_cagr_5y_pct')
        ebitda_margin = fin_hist.get('ebitda_margin_pct')
        ebitda_margin_5y = fin_hist.get('ebitda_margin_5y_avg_pct')
        equity = fin_hist.get('book_value_equity')

        # EV and net debt
        ev, net_debt = compute_ev(market_cap, total_debt, cash, net_debt_pit)

        # EV multiples
        ev_rev = safe_div(ev, ltm_rev)
        ev_ebitda = safe_div(ev, ltm_ebitda)

        # P/B
        pb = compute_pb(market_cap, equity)

        rows.append({
            'Ticker': ticker,
            'Company name': name,
            'Industry': industry,
            'short description': short_desc,
            'market cap': market_cap,
            'net debt': net_debt,
            'EV': ev,
            'Current share price': price_win.get('current_price') or price,
            'Share price vs. 52w H': price_win.get('vs_high_pct'),
            'Share price vs. 52w L': price_win.get('vs_low_pct'),
            '1y revenue growth': rev_growth_1y,
            'last5y revenue CAGR': rev_cagr_5y,
            'EBITDA margin': ebitda_margin,
            'Last 5y EBITDA margin': ebitda_margin_5y,
            'EV / LTM Revenue': ev_rev,
            'EV / LTM EBITDA': ev_ebitda,
            'P / B': pb,
        })

    df = pd.DataFrame(rows)

    # Format numeric columns for readability in CSV; keep raw values so Sheets can parse
    df.to_csv(args.out, index=False)
    print(f"✅ Exported {len(df)} rows to {args.out}")

    if args.spreadsheet_id and os.environ.get('GOOGLE_APPLICATION_CREDENTIALS'):
        ok = export_to_sheets(df, args.spreadsheet_id, args.sheet)
        if ok:
            print(f"✅ Wrote {len(df)} rows to Google Sheets tab '{args.sheet}'")
        else:
            print("⚠️ CSV written; Sheets write failed")


if __name__ == '__main__':
    main()
