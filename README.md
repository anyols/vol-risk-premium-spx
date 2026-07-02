# SPX Volatility Risk Premium: IV vs. RV Rich/Cheap Analysis

Research project analyzing whether implied volatility (VIX) has been
systematically rich or cheap versus realized SPX volatility (the volatility
risk premium, "VRP"), plus a risk-aware short-vol illustration built on that
finding. This is a research/analysis project, not a trading strategy pitch
and not a dashboard.

## Motivation

The VRP -- the empirical tendency for option-implied volatility to trade
above subsequently realized volatility -- is one of the more robust
stylized facts in equity index options markets and a standard building
block for how vol/derivatives desks think about carry in variance/vol
products. This project quantifies it on SPX using only free, public data,
and illustrates the P&L and (more importantly) tail-risk consequences of
systematically harvesting it.

## Data sources

| Series | Source | Role |
|---|---|---|
| `^VIX` | Yahoo Finance (`yfinance`) | Proxy for 30-day forward implied volatility on SPX |
| `^GSPC` (SPX, O/H/L/C) | Yahoo Finance (`yfinance`) | Underlying price history, used to compute realized vol |

No Bloomberg, no Capital IQ, no paid historical options data was used --
this was a deliberate scope decision (see Assumptions & Limitations).

## Methodology

### 1. Realized volatility estimators
Three rolling (21 trading day, ~1 month) annualized RV estimators are
implemented on SPX, in increasing order of statistical efficiency:

- **Close-to-close**: rolling stdev of daily log returns. Simple and
  robust, but discards all intraday information.
- **Parkinson (1980)**: uses the daily high-low range. More efficient than
  close-to-close, but blind to overnight gaps and assumes no drift.
- **Garman-Klass (1980)**: adds the open-close term to Parkinson, the most
  efficient of the three here. Same no-drift, no-jump assumptions as
  Parkinson, with the same overnight-gap blind spot.

Full tradeoff discussion with the exact formulas is in
[`src/realized_vol.py`](src/realized_vol.py) as inline documentation.
Sanity tests validating each estimator against known-variance synthetic
series are in [`tests/test_realized_vol.py`](tests/test_realized_vol.py).

### 2. VRP construction
VRP<sub>t</sub> = IV<sub>t</sub> (VIX close) − RV<sub>t</sub> (trailing
21-day realized vol, computed three ways). VIX is inherently
forward-looking (a market expectation of the next 30 days); trailing RV is
backward-looking. Comparing the two is standard in VRP research but embeds
an assumption -- see Limitations.

### 3. Short-vol illustration
Because no historical option premium data was used, straddle prices are
**simulated**, not observed: an ATM SPX straddle is priced with
Black-Scholes using VIX/100 as the flat vol input, at each ~monthly cycle
start. The position is short, marked to model daily (BS repriced against
the current spot, current VIX, and decaying time-to-expiry), and settled to
intrinsic value at expiry.

Two variants are run:
- **Base case**: sell every cycle, unconditionally.
- **Conditioned**: only sell when VRP > 0 at the cycle's start (skip cycles
  where VIX isn't running rich versus trailing RV). Threshold is a simple,
  undocumented-from-optimization choice (VRP > 0), not a tuned parameter --
  intentionally, to avoid the appearance of a fitted backtest.

For both, Sharpe (on per-cycle P&L, annualized assuming ~12 cycles/year),
max drawdown, and tail statistics (VaR/CVaR at 5%, skew, kurtosis, worst
single cycle) are reported. The March 2020 vol-spike window is isolated as
a dedicated case study -- this is treated as the most important chart in
the project, since the point is demonstrating an understanding of tail
risk in short-vol positions, not claiming a good trade was found.

## Regime behavior: why VRP goes negative in a crisis

Mean VRP is positive over the full sample (+4.04 vol pts, positive in 88%
of observations), but it turns negative in the two sharpest equity stress
windows:

| Regime | Window | Mean VRP | Min VRP | Max VRP |
|---|---|---|---|---|
| GFC (2008-2009) | 2008-09-01 to 2009-06-30 | **-1.43** | -35.78 | +24.40 |
| COVID crash (2020) | 2020-02-19 to 2020-04-30 | **-14.56** | -52.32 | +16.96 |
| 2022 rate-hike vol | 2022-01-01 to 2022-10-31 | +2.74 | -8.18 | +18.67 |

This is not an estimator bug -- it's the tenor mismatch flagged in
Methodology (section 2) and Limitations showing up at its worst. VIX is a
forward-looking, ~30-day expectation; RV here is a trailing 21-day realized
number. In an orderly market the two track each other reasonably well. In a
fast, violent selloff -- COVID being the extreme case, with SPX daily moves
of 5-10%+ within days -- trailing RV is computed almost entirely from the
crash days themselves and can spike *above* an already-elevated VIX before
VIX has fully repriced, pushing VRP negative even though implied vol is
objectively rich versus its own history. GFC's mean is only mildly negative
(-1.43) because that window is long enough to include a partial recovery;
COVID's is sharply negative (-14.56) because the entire move happened
inside about six weeks, so the trailing-RV overshoot dominates the whole
window average. 2022, by contrast, was a grind-higher-in-rates story rather
than a crash -- RV never caught up to IV the same way, so VRP stayed
positive on average.

Practically, this is the blind spot in any trailing-RV VRP signal: it's
confirmatory (it tells you a crash already happened) rather than
predictive. It's also the mechanical reason the conditioned (VRP > 0 entry)
strategy still took its worst loss in the March 2020 cycle -- the entry
condition was satisfied going in, but the realized-vol spike moved faster
than a trailing-window signal could react to.

## Repo structure

```
src/data_loader.py       # pulls ^VIX and ^GSPC via yfinance
src/realized_vol.py      # close-to-close, Parkinson, Garman-Klass estimators
src/vrp.py               # builds the IV/RV panel and VRP series
src/straddle_pricer.py   # Black-Scholes ATM straddle pricer
src/strategy.py          # systematic short-straddle simulation, performance stats
src/plotting.py          # static chart generation
notebooks/run_pipeline.py# end-to-end runner: data -> panel -> strategy -> charts
tests/test_realized_vol.py # estimator sanity checks against known-vol synthetic data
reports/figures/          # generated PNG charts
reports/one_pager.md      # cold-email-ready summary
```

## Running it

```bash
pip install -r requirements.txt
python notebooks/run_pipeline.py         # pulls real data, runs full pipeline
python -m pytest tests/ -v               # estimator sanity checks
```

`data_loader.py` requires normal internet access to Yahoo Finance. If
running in a network-restricted environment, `notebooks/run_pipeline.py
--synthetic` runs the same pipeline on a synthetic dataset purely to
validate the mechanics -- **not** a substitute for the real analysis.

## Assumptions & Limitations (read this before presenting results)

This section is deliberately explicit, because the two biggest
simplifications in this project are exactly the kind of thing a
derivatives desk interviewer will probe.

**VIX as the IV input.** VIX is a variance-swap-style construction from a
strip of OTM SPX option prices, not a single-strike, single-tenor implied
vol quote. Using it as "the" Black-Scholes vol input for an ATM straddle is
a convenient, standard proxy in academic VRP literature, but it is not the
same object as a literal ATM implied vol you'd read off a real options
desk's screen. The gap between the two is usually small but not zero, and
widens with skew steepness.

**Black-Scholes straddle pricing as a stand-in for real option prices.**
This project does not use any historical option premium data. The straddle
P&L shown is a model of what a short-vol position's P&L *would look like*
under BS pricing driven by VIX and realized SPX moves -- it is not a
backtest on traded prices. Specifically, this loses:
- **Bid-ask spread / transaction costs** (real spreads widen exactly
  during the vol events this project cares about most).
- **Skew**: a flat-vol ATM straddle ignores the fact that real SPX put
  skew means downside protection is priced richer than this model assumes.
- **Discrete strikes, margin/collateral mechanics, dividend timing**: all
  simplified (flat dividend yield assumption, no margin calls modeled).

What it *does* preserve: the core VRP carry dynamic (short options profit
on average when IV runs persistently above subsequent RV) and the negative
gamma / convex loss profile that makes short-vol strategies fragile in vol
spikes -- which is the actual point of the case study.

**Risk-free rate.** A flat rate assumption is used in the BS pricer rather
than a contemporaneous short-rate time series (documented in
`straddle_pricer.py`). A more careful version would pull SOFR/T-bill
history; treated as a reasonable v2 improvement, out of scope here.

**Tenor mismatch in the VRP definition.** VIX is forward-looking (an
expectation of the next 30 days); trailing RV is backward-looking (the
last 21 trading days realized). Comparing them assumes trailing RV is a
reasonable proxy for what RV will turn out to be -- an assumption that
breaks hardest exactly at regime transitions, which is also where the VRP
signal is most extreme. This is a known feature of how VRP is typically
measured empirically, not an error, but worth being able to say out loud.

**Not a trading recommendation.** The short-vol illustration exists to
demonstrate understanding of tail risk in negative-gamma positions. It is
not presented, and should not be read, as a strategy with a claimed edge
net of real-world costs.

## Author

**Arnau Añols** | Master in Finance, ESSEC (Financial Markets track)
[LinkedIn](https://www.linkedin.com/in/arnau-anols) | anyols.arnau@gmail.com

Built as part of a Master in Finance technical project.
