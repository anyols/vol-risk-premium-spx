"""
test_realized_vol.py

Sanity checks: simulate a GBM path with a KNOWN annualized volatility and
verify each estimator recovers something close to the true value. This is
the kind of check a trader will ask about ("did you validate these against
a closed-form case") -- cheap to do, worth having.

Run with: python -m pytest tests/ -v
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from realized_vol import close_to_close, parkinson, garman_klass  # noqa: E402

TRUE_ANN_VOL = 0.20  # 20% annualized, known ground truth
N_DAYS = 2000
SEED = 7


def _make_gbm_ohlc(true_vol: float = TRUE_ANN_VOL, n: int = N_DAYS, seed: int = SEED) -> pd.DataFrame:
    """Simulate a zero-drift GBM close series, then synthesize a plausible
    O/H/L around each day's close/prior-close using a Brownian bridge draw
    scaled to be consistent with the same daily vol -- so Parkinson/GK are
    being tested against the SAME underlying vol as close-to-close, not a
    different (higher, intraday-only) process."""
    rng = np.random.default_rng(seed)
    daily_vol = true_vol / np.sqrt(252)
    log_rets = rng.normal(0, daily_vol, n)
    close = 100 * np.exp(np.cumsum(log_rets))
    open_ = np.empty(n)
    open_[0] = 100.0
    open_[1:] = close[:-1]

    # Intraday range consistent with daily_vol: max/min of a small Brownian
    # bridge over the day, scaled so E[range] lines up with the same vol.
    n_steps = 50
    bridge_draws = rng.normal(0, daily_vol / np.sqrt(n_steps), (n, n_steps)).cumsum(axis=1)
    bridge_max = bridge_draws.max(axis=1)  # shape (n,)
    bridge_abs_max = np.abs(bridge_draws).max(axis=1)  # shape (n,)
    day_high = np.maximum(open_, close) * np.exp(bridge_max)
    day_low = np.minimum(open_, close) * np.exp(-bridge_abs_max)

    idx = pd.bdate_range("2000-01-01", periods=n)
    return pd.DataFrame({"Open": open_, "High": day_high, "Low": day_low, "Close": close}, index=idx)


def test_close_to_close_recovers_true_vol():
    df = _make_gbm_ohlc()
    rv = close_to_close(df, window=252).dropna()
    estimate = rv.iloc[-1] / 100  # back to decimal
    assert abs(estimate - TRUE_ANN_VOL) < 0.03, f"CC estimate {estimate:.4f} too far from true {TRUE_ANN_VOL}"


def test_parkinson_recovers_true_vol_order_of_magnitude():
    df = _make_gbm_ohlc()
    rv = parkinson(df, window=252).dropna()
    estimate = rv.iloc[-1] / 100
    # Parkinson uses a synthetic high/low that isn't a perfectly calibrated
    # continuous-path max/min, so allow a wider tolerance than CC -- this is
    # checking "same ballpark", not exact recovery.
    assert 0.10 < estimate < 0.35, f"Parkinson estimate {estimate:.4f} out of plausible range"


def test_garman_klass_no_negative_variance_crash():
    df = _make_gbm_ohlc()
    rv = garman_klass(df, window=21)
    assert rv.dropna().ge(0).all(), "GK produced a negative vol after clipping -- clipping logic broken"
    assert not rv.dropna().isna().any()


def test_estimators_are_positively_correlated_across_vol_regimes():
    """All three should broadly agree on when vol is high vs. low. This
    needs an underlying series with an actual regime shift to be a
    meaningful test -- on a constant-vol series, rolling window estimates
    are each independently noisy around the same true value and their
    correlation is not guaranteed to be high (that's expected estimator
    noise, not a bug), so a flat-vol input would give a false negative here."""
    calm = _make_gbm_ohlc(true_vol=0.12, n=500, seed=1)
    stressed = _make_gbm_ohlc(true_vol=0.45, n=500, seed=2)
    stressed.index = pd.bdate_range(calm.index[-1] + pd.Timedelta(days=1), periods=len(stressed))
    df = pd.concat([calm, stressed])

    cc = close_to_close(df, window=21)
    pk = parkinson(df, window=21)
    gk = garman_klass(df, window=21)
    panel = pd.concat([cc, pk, gk], axis=1).dropna()
    corr = panel.corr()
    assert (corr.values > 0.5).all(), f"Estimators not well correlated across regimes:\n{corr}"


if __name__ == "__main__":
    test_close_to_close_recovers_true_vol()
    test_parkinson_recovers_true_vol_order_of_magnitude()
    test_garman_klass_no_negative_variance_crash()
    test_estimators_are_positively_correlated_across_vol_regimes()
    print("All sanity checks passed.")
