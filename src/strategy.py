"""
strategy.py

Systematic short-vol illustration: sell a BS-priced ATM straddle on a
rolling ~1-month cycle, mark it to model daily (recompute BS price each day
using the current spot and current VIX level with decaying tenor), settle
to intrinsic value at expiry, roll into a new straddle.

Two variants, per project scope:
  1. base_case: sell every cycle, unconditionally. This is the "pure VRP
     harvest" case -- if IV has been persistently rich vs. RV on average,
     this should show a positive average P&L, at the cost of a heavy tail
     (this is the point of the March 2020 case study).
  2. conditioned: only sell when VRP at initiation (IV - trailing RV) > 0,
     i.e. skip cycles where the market isn't paying you a premium over
     recently realized vol. Threshold is intentionally simple (VRP > 0),
     not tuned/optimized -- documented as a starting-point choice, not a
     result of grid search, to avoid overfitting a "backtest".

This is explicitly NOT presented as a strategy anyone should trade. It is a
risk-aware illustration of short-vol P&L dynamics and tail risk, built on
the simplifications documented in straddle_pricer.py.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from straddle_pricer import price_atm_straddle, reprice_to_current_spot

TRADING_DAYS_PER_YEAR = 252
CYCLE_LENGTH_DAYS = 21  # ~1 trading month, matches the RV/VIX tenor


@dataclass
class CycleResult:
    start_date: pd.Timestamp
    end_date: pd.Timestamp
    entered: bool
    premium_received: float
    settlement_value: float
    pnl: float
    daily_pnl: pd.Series = field(default_factory=pd.Series)
    daily_mtm: pd.Series = field(default_factory=pd.Series)


def _run_one_cycle(
    spx: pd.Series,
    vix: pd.Series,
    start_idx: int,
    end_idx: int,
    dates: pd.DatetimeIndex,
    rate: float,
    div_yield: float,
) -> CycleResult:
    start_date = dates[start_idx]
    end_date = dates[end_idx]
    spot0 = spx.iloc[start_idx]
    vix0 = vix.iloc[start_idx]
    tenor0 = (end_idx - start_idx) / TRADING_DAYS_PER_YEAR

    quote = price_atm_straddle(spot0, tenor0, vix0, rate=rate, div_yield=div_yield)
    premium = quote.straddle_price

    mtm_values = []
    mtm_dates = []
    for i in range(start_idx, end_idx + 1):
        remaining = (end_idx - i) / TRADING_DAYS_PER_YEAR
        current_spot = spx.iloc[i]
        current_vix = vix.iloc[i]
        mtm = reprice_to_current_spot(quote, current_spot, remaining, current_vix)
        mtm_values.append(mtm)
        mtm_dates.append(dates[i])

    mtm_series = pd.Series(mtm_values, index=mtm_dates)
    # short position: P&L = premium received - current mark, daily P&L is
    # the negative of the day-over-day change in mark (we gain when the
    # straddle we're short loses value)
    daily_mtm_change = mtm_series.diff().fillna(mtm_series.iloc[0] - premium)
    daily_pnl = -daily_mtm_change

    settlement = mtm_series.iloc[-1]  # = intrinsic value at expiry
    total_pnl = premium - settlement

    return CycleResult(
        start_date=start_date,
        end_date=end_date,
        entered=True,
        premium_received=premium,
        settlement_value=settlement,
        pnl=total_pnl,
        daily_pnl=daily_pnl,
        daily_mtm=mtm_series,
    )


def run_strategy(
    panel: pd.DataFrame,
    spx_close: pd.Series,
    condition_col: str | None = None,
    cycle_length: int = CYCLE_LENGTH_DAYS,
    rate: float = 0.0,
    div_yield: float = 0.018,
) -> list[CycleResult]:
    """Run the systematic short-straddle simulation over the full panel
    date range, in non-overlapping cycles of `cycle_length` trading days.

    condition_col: if provided (e.g. 'vrp_rv_cc_21d'), only enter a cycle
        when panel[condition_col] > 0 at the cycle's start date. If None,
        this is the unconditional base case (sell every cycle).
    """
    dates = panel.index
    spx_aligned = spx_close.reindex(dates)
    vix_aligned = panel["iv_vix"]

    results: list[CycleResult] = []
    i = 0
    n = len(dates)
    while i + cycle_length < n:
        start_idx = i
        end_idx = i + cycle_length

        should_enter = True
        if condition_col is not None:
            should_enter = bool(panel[condition_col].iloc[start_idx] > 0)

        if should_enter:
            cycle = _run_one_cycle(spx_aligned, vix_aligned, start_idx, end_idx, dates, rate, div_yield)
        else:
            cycle = CycleResult(
                start_date=dates[start_idx],
                end_date=dates[end_idx],
                entered=False,
                premium_received=0.0,
                settlement_value=0.0,
                pnl=0.0,
            )
        results.append(cycle)
        i = end_idx  # non-overlapping cycles

    return results


def performance_summary(results: list[CycleResult], annualization_periods_per_year: float = TRADING_DAYS_PER_YEAR / CYCLE_LENGTH_DAYS) -> dict:
    """Sharpe, max drawdown, and tail stats on the cycle-level P&L series.

    Sharpe here is computed on PER-CYCLE dollar P&L (not returns on
    notional/margin, since we aren't modeling a margin/collateral scheme --
    documented limitation). Annualization factor assumes ~12 cycles/year
    (252/21), and assumes zero risk-free rate netted out (rate is already
    a pricer input, not double-counted in the Sharpe denominator).
    """
    pnl_series = pd.Series([r.pnl for r in results], index=[r.end_date for r in results])
    entered_mask = pd.Series([r.entered for r in results], index=pnl_series.index)

    cum_pnl = pnl_series.cumsum()
    running_max = cum_pnl.cummax()
    drawdown = cum_pnl - running_max
    max_drawdown = drawdown.min()

    active_pnl = pnl_series[entered_mask]
    mean_pnl = active_pnl.mean() if len(active_pnl) else np.nan
    std_pnl = active_pnl.std() if len(active_pnl) else np.nan
    sharpe = (mean_pnl / std_pnl) * np.sqrt(annualization_periods_per_year) if std_pnl not in (0, np.nan) else np.nan

    worst_cycle = pnl_series.min()
    var_5 = np.percentile(pnl_series, 5)
    cvar_5 = pnl_series[pnl_series <= var_5].mean()

    return {
        "n_cycles": len(results),
        "n_cycles_entered": int(entered_mask.sum()),
        "total_pnl": pnl_series.sum(),
        "mean_pnl_per_cycle": mean_pnl,
        "std_pnl_per_cycle": std_pnl,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown,
        "worst_single_cycle": worst_cycle,
        "var_5pct": var_5,
        "cvar_5pct": cvar_5,
        "skew": active_pnl.skew() if len(active_pnl) else np.nan,
        "kurtosis": active_pnl.kurtosis() if len(active_pnl) else np.nan,
        "cum_pnl_series": cum_pnl,
        "drawdown_series": drawdown,
        "pnl_series": pnl_series,
    }
