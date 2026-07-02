# SPX Volatility Risk Premium: Is Implied Vol Systematically Rich?

**Arnau Añols | Master in Finance, ESSEC (Financial Markets)**
anyols.arnau@gmail.com | +34 638950459 | [linkedin.com/in/arnau-anols](https://www.linkedin.com/in/arnau-anols)

## Question
Has SPX implied volatility (VIX) traded systematically above realized
volatility over 1990-2026, and what does harvesting that
premium actually cost you in the tails?

## Method
IV = VIX close (30-day forward-looking implied vol). RV = trailing 21-day
realized vol on SPX, computed three ways (close-to-close, Parkinson,
Garman-Klass) to cross-check robustness. VRP = IV − RV. A hypothetical ATM
straddle is priced via Black-Scholes using VIX as the vol input (no
historical option premium data was used -- explicitly flagged
simplification, see full write-up) to illustrate the P&L and tail-risk
consequences of systematically harvesting that premium.

## Key findings

- Mean VRP over the sample: **4.04** vol points (positive = IV
  richer than subsequently realized vol on average).
- VRP was positive in **87.98%** of observations.
- VRP spiked hardest during **GFC (2008-2009)** (peak ~**24.40** vol pts) and
  **2022 rate-hike vol** (peak ~**18.67** vol pts) -- consistent with IV
  overreacting to realized stress before RV catches up.
- VRP turned **negative on average** during the two sharpest crashes -- GFC
  (**-1.43** mean) and COVID (**-14.56** mean) -- because trailing 21-day RV,
  computed almost entirely from the crash days themselves, briefly
  overshot an already-elevated VIX. A tenor-mismatch effect (forward IV vs.
  backward RV), not a modeling error -- full explanation in the README.

## Short-vol illustration (not a trading recommendation)

| | Base case (unconditional) | Conditioned (VRP > 0 only) |
|---|---|---|
| Sharpe (annualized) | 0.94 | 1.13 |
| Max drawdown | -752.97 | -411.45 |
| Worst single cycle | -259.67 | -259.67 |
| CVaR (5%) | -130.16 | -104.64 |

The March 2020 window produced a **-259.67** single-cycle loss,
driven by the negative-gamma profile inherent to any short options
position -- the point of this exercise is demonstrating that tail
dynamic clearly, not claiming an exploitable edge net of real transaction
costs, skew, and execution.

## Explicit simplifications
VIX used as a flat single-tenor IV proxy (not a literal ATM quote);
straddle prices are Black-Scholes model output, not observed option
premiums (no bid-ask, no skew); flat risk-free rate assumption. Full
discussion in the repo README.

**Full repo, methodology, and code**: [github.com/anyols/vol-risk-premium-spx](https://github.com/anyols/vol-risk-premium-spx)
