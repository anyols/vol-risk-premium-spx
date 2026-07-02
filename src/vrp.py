"""
vrp.py

Builds the core IV-vs-RV panel and the volatility risk premium (VRP) series.

VRP_t = IV_t - RV_t, where:
  IV_t = VIX close on day t (already an annualized 30-day-forward IV, in
         vol points -- e.g. 18.5 means 18.5%)
  RV_t = trailing realized vol over the matching ~1-month window (21
         trading days), using one of the three estimators in realized_vol.py

Tenor-matching note: VIX is explicitly *forward-looking* (it's derived from
SPX option prices and represents the market's expectation of vol over the
NEXT 30 days), while our RV is *backward-looking* (realized vol over the
TRAILING 21 trading days). Comparing a forward-looking IV to a
backward-looking RV is standard practice in VRP research and is how the
premium is typically defined empirically, but it embeds an assumption: that
trailing RV is a reasonable proxy for what RV *will turn out to be* over the
next 30 days. This assumption breaks hardest exactly at regime transitions
(vol spikes) -- flagged explicitly in the README limitations section, and
worth being able to explain if asked.
"""

from __future__ import annotations

import pandas as pd

from realized_vol import build_rv_panel

REGIME_WINDOWS = {
    "GFC (2008-2009)": ("2008-09-01", "2009-06-30"),
    "COVID crash (2020)": ("2020-02-19", "2020-04-30"),
    "2022 rate-hike vol": ("2022-01-01", "2022-10-31"),
}


def build_panel(vix: pd.DataFrame, spx: pd.DataFrame, window: int = 21) -> pd.DataFrame:
    """Combine VIX close with the SPX-derived RV panel and compute VRP for
    each RV estimator variant."""
    rv = build_rv_panel(spx, window=window)
    panel = pd.concat([vix["Close"].rename("iv_vix"), rv], axis=1).dropna()

    for col in rv.columns:
        panel[f"vrp_{col}"] = panel["iv_vix"] - panel[col]

    return panel


def summarize_regimes(panel: pd.DataFrame, vrp_col: str = "vrp_rv_cc_21d") -> pd.DataFrame:
    """Mean/min/max VRP within each named regime window, for the README
    narrative. Kept deliberately light -- a table, not a macro essay."""
    rows = []
    for label, (start, end) in REGIME_WINDOWS.items():
        window_data = panel.loc[start:end, vrp_col]
        if window_data.empty:
            continue
        rows.append(
            {
                "regime": label,
                "start": start,
                "end": end,
                "mean_vrp": window_data.mean(),
                "min_vrp": window_data.min(),
                "max_vrp": window_data.max(),
            }
        )
    return pd.DataFrame(rows).set_index("regime")
