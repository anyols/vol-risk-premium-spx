"""
realized_vol.py

Three rolling realized volatility estimators on SPX, all annualized to
percentage vol points (i.e. directly comparable to VIX levels).

1. Close-to-close (CC)
   Textbook estimator: rolling stdev of daily log returns, annualized.
   Uses only closing prices.
   - Pro: simple, robust, matches how most people think about "realized vol".
   - Con: throws away all intraday information (the whole day's high/low
     range is discarded), so it's a noisy, inefficient estimator -- you need
     a long window to get a stable read, which introduces lag.

2. Parkinson (1980)
   Uses the daily high/low range instead of close-to-close returns.
   - Pro: substantially more statistically efficient than close-to-close
     (Parkinson estimated ~5x efficiency for a similar sample size) because
     the high-low range captures intraday movement close-to-close misses.
   - Con: assumes no drift and, critically, is blind to jumps between the
     previous close and today's open (overnight gaps) -- it only sees
     movement that happened within the trading session's range. It also
     systematically underestimates vol when the market doesn't continuously
     trade (which is always true, but matters more the larger the overnight
     gap risk).

3. Garman-Klass (1980)
   Extends Parkinson by adding the open-close term.
   - Pro: the most statistically efficient of the three here (GK's original
     result: roughly 7-8x more efficient than close-to-close under their
     assumptions), since it uses all four O/H/L/C data points.
   - Con: same no-drift assumption as Parkinson (more consequential when
     trends are strong), and it's derived under a continuous-diffusion,
     no-jump assumption -- large overnight gaps (which SPX/VIX regime
     changes are full of, e.g. earnings, Fed days, crash openings) are not
     well captured by the model. It also does not explicitly separate
     overnight vs. intraday variance the way newer estimators (e.g.
     Yang-Zhang) do -- noted here as a limitation, not implemented, per
     project scope.

All three functions return an annualized rolling series in percentage vol
points (e.g. 16.2 means 16.2% annualized), using 252 trading days/year.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRADING_DAYS = 252
_LN2 = np.log(2.0)


def close_to_close(df: pd.DataFrame, window: int = 21) -> pd.Series:
    """Rolling annualized close-to-close realized vol, in percentage points.

    df must have a 'Close' column.
    """
    log_ret = np.log(df["Close"] / df["Close"].shift(1))
    rv = log_ret.rolling(window).std() * np.sqrt(TRADING_DAYS) * 100
    rv.name = f"rv_cc_{window}d"
    return rv


def parkinson(df: pd.DataFrame, window: int = 21) -> pd.Series:
    """Rolling annualized Parkinson realized vol, in percentage points.

    df must have 'High' and 'Low' columns.
    """
    hl = np.log(df["High"] / df["Low"]) ** 2
    factor = 1.0 / (4.0 * _LN2)
    daily_var = factor * hl
    rolling_var = daily_var.rolling(window).mean() * TRADING_DAYS
    rv = np.sqrt(rolling_var) * 100
    rv.name = f"rv_parkinson_{window}d"
    return rv


def garman_klass(df: pd.DataFrame, window: int = 21) -> pd.Series:
    """Rolling annualized Garman-Klass realized vol, in percentage points.

    df must have 'Open', 'High', 'Low', 'Close' columns.
    """
    log_hl = np.log(df["High"] / df["Low"]) ** 2
    log_co = np.log(df["Close"] / df["Open"]) ** 2
    daily_var = 0.5 * log_hl - (2 * _LN2 - 1) * log_co
    rolling_var = daily_var.rolling(window).mean() * TRADING_DAYS
    # GK variance can occasionally go slightly negative on individual days
    # (a known artifact of the estimator on quiet/gappy days); clip the
    # rolling mean at zero before sqrt rather than let it silently NaN out.
    rolling_var = rolling_var.clip(lower=0)
    rv = np.sqrt(rolling_var) * 100
    rv.name = f"rv_gk_{window}d"
    return rv


def build_rv_panel(spx: pd.DataFrame, window: int = 21) -> pd.DataFrame:
    """Convenience wrapper: all three estimators on one DataFrame, aligned."""
    return pd.concat(
        [
            close_to_close(spx, window),
            parkinson(spx, window),
            garman_klass(spx, window),
        ],
        axis=1,
    )
