"""
data_loader.py

Pulls the two raw series this project needs:
  - ^VIX  : proxy for 30-day implied vol on SPX
  - ^GSPC : SPX price history (OHLC), used to compute realized vol

Requires internet access to Yahoo Finance (query1/query2.finance.yahoo.com).
This will NOT run in network-sandboxed environments (e.g. a locked-down dev
container) -- run it locally or in an environment with normal internet access.

Usage:
    python src/data_loader.py
    # or
    from data_loader import load_vix, load_spx
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
import yfinance as yf

RAW_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

# yfinance's clean OHLC history for ^GSPC is reliable from ~1990 onward.
# ^VIX history via Yahoo goes back to 1990 as well (CBOE's own VIX series
# goes back further, with a backfilled/legacy methodology pre-1990 -- if you
# want pre-1990 data you'd need CBOE's own historical files, which is out of
# scope here; 1990+ is more than enough sample for this project).
DEFAULT_START = "1990-01-01"


def _download(ticker: str, start: str = DEFAULT_START, end: str | None = None) -> pd.DataFrame:
    df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=False)
    if df.empty:
        raise RuntimeError(
            f"Download for {ticker} returned no data. Check internet access "
            f"to Yahoo Finance, or that the ticker is still valid."
        )
    # yfinance sometimes returns MultiIndex columns for a single ticker; flatten.
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.index.name = "Date"
    return df


def load_vix(start: str = DEFAULT_START, end: str | None = None, cache: bool = True) -> pd.DataFrame:
    """Load ^VIX daily OHLC. Returns a DataFrame with a 'Close' column that
    is the VIX level itself (already an annualized 30-day IV in vol points,
    e.g. 18.5 means 18.5%)."""
    cache_path = RAW_DIR / "vix.csv"
    if cache and cache_path.exists():
        return pd.read_csv(cache_path, index_col="Date", parse_dates=True)
    df = _download("^VIX", start, end)
    if cache:
        df.to_csv(cache_path)
    return df


def load_spx(start: str = DEFAULT_START, end: str | None = None, cache: bool = True) -> pd.DataFrame:
    """Load ^GSPC daily OHLC (needed for close-to-close, Parkinson, and
    Garman-Klass realized vol estimators, which is why we keep High/Low/Open,
    not just Close)."""
    cache_path = RAW_DIR / "spx.csv"
    if cache and cache_path.exists():
        return pd.read_csv(cache_path, index_col="Date", parse_dates=True)
    df = _download("^GSPC", start, end)
    if cache:
        df.to_csv(cache_path)
    return df


if __name__ == "__main__":
    vix = load_vix()
    spx = load_spx()
    print(f"VIX: {len(vix)} rows, {vix.index.min().date()} to {vix.index.max().date()}")
    print(f"SPX: {len(spx)} rows, {spx.index.min().date()} to {spx.index.max().date()}")
