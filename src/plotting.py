"""
plotting.py

Static chart generation (matplotlib), saved as PNGs to reports/figures/.
No dashboard, no interactivity, per project scope.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

FIG_DIR = Path(__file__).resolve().parent.parent / "reports" / "figures"
FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "figure.dpi": 130,
    "font.size": 10,
    "axes.grid": True,
    "grid.alpha": 0.3,
})


def plot_iv_vs_rv(panel: pd.DataFrame, rv_col: str = "rv_cc_21d", save_as: str = "iv_vs_rv.png"):
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(panel.index, panel["iv_vix"], label="IV (VIX)", linewidth=1.1, color="#1f77b4")
    ax.plot(panel.index, panel[rv_col], label=f"RV ({rv_col})", linewidth=1.0, color="#d62728", alpha=0.85)
    ax.set_title("Implied Vol (VIX) vs. Realized Vol (SPX)")
    ax.set_ylabel("Annualized vol (%)")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG_DIR / save_as)
    plt.close(fig)


def plot_vrp(panel: pd.DataFrame, vrp_col: str = "vrp_rv_cc_21d", save_as: str = "vrp_timeseries.png"):
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(panel.index, panel[vrp_col], linewidth=0.9, color="#2ca02c")
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
    ax.fill_between(panel.index, panel[vrp_col], 0, where=(panel[vrp_col] >= 0), color="#2ca02c", alpha=0.15)
    ax.fill_between(panel.index, panel[vrp_col], 0, where=(panel[vrp_col] < 0), color="#d62728", alpha=0.15)
    ax.set_title("Volatility Risk Premium: IV (VIX) minus RV")
    ax.set_ylabel("VRP (vol points)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / save_as)
    plt.close(fig)


def plot_strategy_pnl(cum_pnl: pd.Series, drawdown: pd.Series, label: str, save_as: str):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6), sharex=True, height_ratios=[2, 1])
    ax1.plot(cum_pnl.index, cum_pnl.values, color="#1f77b4", linewidth=1.2)
    ax1.set_title(f"Cumulative P&L -- {label}")
    ax1.set_ylabel("Cumulative $ (per unit notional)")

    ax2.fill_between(drawdown.index, drawdown.values, 0, color="#d62728", alpha=0.4)
    ax2.set_title("Drawdown")
    ax2.set_ylabel("Drawdown ($)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / save_as)
    plt.close(fig)


def plot_crash_zoom(mtm_series: pd.Series, premium: float, label: str, save_as: str):
    fig, ax = plt.subplots(figsize=(9, 4.5))
    pnl_path = premium - mtm_series
    ax.plot(pnl_path.index, pnl_path.values, color="#d62728", linewidth=1.3)
    ax.axhline(0, color="black", linewidth=0.8, linestyle="--")
    ax.set_title(f"Short straddle P&L path -- {label}")
    ax.set_ylabel("Mark-to-model P&L ($ per unit notional)")
    fig.tight_layout()
    fig.savefig(FIG_DIR / save_as)
    plt.close(fig)
