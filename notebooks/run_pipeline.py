"""
run_pipeline.py

End-to-end run of the full pipeline: load data -> RV estimators -> VRP panel
-> base-case strategy -> conditioned strategy -> charts -> printed summary.

By default this uses REAL data via src/data_loader.py (Yahoo Finance).
If that's unreachable (e.g. no internet), pass --synthetic to run on the
synthetic generator in tests/synthetic_data.py instead, purely to validate
the pipeline mechanics.

Usage:
    python notebooks/run_pipeline.py            # real data
    python notebooks/run_pipeline.py --synthetic # synthetic validation run
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

import pandas as pd  # noqa: E402

from vrp import build_panel, summarize_regimes  # noqa: E402
from strategy import run_strategy, performance_summary  # noqa: E402
from plotting import plot_iv_vs_rv, plot_vrp, plot_strategy_pnl, plot_crash_zoom  # noqa: E402


def main(synthetic: bool):
    if synthetic:
        from tests.synthetic_data import generate_synthetic_market
        print("Running on SYNTHETIC data (validation run only -- not real market data).")
        vix, spx = generate_synthetic_market(start="2015-01-01", end="2021-12-31")
    else:
        from data_loader import load_vix, load_spx
        print("Running on REAL data via Yahoo Finance.")
        vix = load_vix()
        spx = load_spx()

    print(f"VIX rows: {len(vix)}, SPX rows: {len(spx)}")

    panel = build_panel(vix, spx, window=21)
    print(f"\nPanel built: {len(panel)} rows, {panel.index.min().date()} to {panel.index.max().date()}")
    print("\nVRP summary stats (close-to-close RV):")
    print(panel["vrp_rv_cc_21d"].describe())

    print("\nRegime summary:")
    print(summarize_regimes(panel))

    # charts
    plot_iv_vs_rv(panel)
    plot_vrp(panel)
    print(f"\nSaved IV/RV and VRP charts to reports/figures/")

    # base case strategy
    base_results = run_strategy(panel, spx["Close"], condition_col=None)
    base_summary = performance_summary(base_results)
    print("\n--- BASE CASE (unconditional systematic short straddle) ---")
    for k, v in base_summary.items():
        if not isinstance(v, pd.Series):
            print(f"  {k}: {v}")

    plot_strategy_pnl(base_summary["cum_pnl_series"], base_summary["drawdown_series"], "Base Case (Unconditional)", "base_case_pnl.png")

    # conditioned strategy
    cond_results = run_strategy(panel, spx["Close"], condition_col="vrp_rv_cc_21d")
    cond_summary = performance_summary(cond_results)
    print("\n--- CONDITIONED (only sell when VRP > 0 at entry) ---")
    for k, v in cond_summary.items():
        if not isinstance(v, pd.Series):
            print(f"  {k}: {v}")

    plot_strategy_pnl(cond_summary["cum_pnl_series"], cond_summary["drawdown_series"], "Conditioned (VRP > 0)", "conditioned_pnl.png")

    # crash case study: find the cycle(s) overlapping the worst drawdown period
    worst_cycle = min(base_results, key=lambda r: r.pnl if r.entered else 0)
    if worst_cycle.entered:
        plot_crash_zoom(worst_cycle.daily_mtm, worst_cycle.premium_received, f"{worst_cycle.start_date.date()} to {worst_cycle.end_date.date()}", "crash_case_study.png")
        print(f"\nWorst single cycle: {worst_cycle.start_date.date()} to {worst_cycle.end_date.date()}, P&L = {worst_cycle.pnl:.2f}")

    print("\nDone. Charts in reports/figures/")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--synthetic", action="store_true", help="Use synthetic data instead of Yahoo Finance")
    args = parser.parse_args()
    main(synthetic=args.synthetic)
