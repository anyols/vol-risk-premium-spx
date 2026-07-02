"""
synthetic_data.py

NOT part of the analytical pipeline. This exists purely so the pipeline can
be exercised and validated in environments without internet access to Yahoo
Finance (e.g. this sandbox). It generates a plausible SPX/VIX-like dataset:
  - GBM-ish SPX path with a fat-tailed vol regime switch to mimic a crash
    (loosely modeled on the shape of Feb-Apr 2020) so the pipeline's crash
    handling can be sanity-checked end to end.
  - A VIX-like series that is correlated with realized vol but carries a
    persistent positive spread (mimicking the empirically observed VRP),
    plus noise.

Do not use this for the actual deliverable -- it is deliberately simplistic
and is only meant to shake out bugs in the estimators/pricer/strategy code.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def generate_synthetic_market(
    start: str = "2015-01-01",
    end: str = "2021-12-31",
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start, end)
    n = len(dates)

    # base daily vol regime, annualized ~16%, with a synthetic crash spike
    # roughly in the Feb 19 - Apr 7 2020 window if that falls in range
    ann_vol = np.full(n, 0.16)
    crash_start = pd.Timestamp("2020-02-19")
    crash_end = pd.Timestamp("2020-04-07")
    crash_mask = (dates >= crash_start) & (dates <= crash_end)
    if crash_mask.any():
        # ramp vol up to ~80% annualized during the synthetic crash window
        ramp = np.linspace(0.16, 0.85, crash_mask.sum())
        ann_vol[crash_mask] = ramp

    daily_vol = ann_vol / np.sqrt(252)
    drift = np.where(crash_mask, -0.002, 0.0003)  # negative drift during crash
    log_rets = rng.normal(drift, daily_vol)

    close = 2000 * np.exp(np.cumsum(log_rets))
    open_ = close * np.exp(rng.normal(0, daily_vol * 0.3, n))
    high = np.maximum(open_, close) * np.exp(np.abs(rng.normal(0, daily_vol * 0.4, n)))
    low = np.minimum(open_, close) * np.exp(-np.abs(rng.normal(0, daily_vol * 0.4, n)))

    spx = pd.DataFrame(
        {"Open": open_, "High": high, "Low": low, "Close": close},
        index=dates,
    )
    spx.index.name = "Date"

    # VIX-like series: trailing realized vol (21d) * 100, plus a persistent
    # positive VRP spread (documented stylized fact) and noise, floored at 9.
    trailing_rv = (
        pd.Series(log_rets, index=dates).rolling(21).std() * np.sqrt(252) * 100
    )
    trailing_rv = trailing_rv.bfill()
    vrp_spread = rng.normal(4.0, 2.0, n)  # average ~4 vol points rich, per VRP stylized fact
    vix = np.maximum(trailing_rv + vrp_spread, 9.0)
    # during the crash, IV tends to spike faster/higher than trailing RV catches up
    vix = np.where(crash_mask, vix * 1.35, vix)

    vix_df = pd.DataFrame({"Close": vix}, index=dates)
    vix_df.index.name = "Date"

    return vix_df, spx
