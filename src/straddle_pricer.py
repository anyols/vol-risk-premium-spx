"""
straddle_pricer.py

Prices a hypothetical ATM (at-the-money) SPX straddle using Black-Scholes,
with VIX/100 as the IV input.

This is the project's central, explicitly-flagged simplification. It exists
because we do not have historical SPX option premium data (out of scope per
the project's data plan) -- so instead of backtesting on real option prices,
we simulate what a systematic short-straddle P&L *would look like* if
options were priced exactly by Black-Scholes off the VIX level. That's a
deliberate model of reality, not reality itself.

What this preserves:
  - The core VRP dynamic: if VIX (IV) is persistently above subsequent
    realized vol, a systematically short options position collects a
    premium on average, because BS option value is monotonically increasing
    in the vol input, and the payoff is driven by *actual* realized moves.
  - Convexity / negative gamma exposure of a short straddle: large moves in
    either direction hurt the position more than small moves help it, which
    is the entire point of the March 2020 case study.

What this loses (state this explicitly when presenting results):
  - Bid-ask spread / transaction costs: real straddles have a spread, and
    that spread widens exactly when you'd want to trade around a vol event
    -- so real-world execution costs are asymmetric with the P&L pattern
    here, not just a flat haircut.
  - Skew: VIX is a single number; real SPX option surfaces are skewed (puts
    trade rich to calls). An ATM straddle priced off flat VIX ignores this
    entirely, understating the true cost of downside protection embedded in
    real straddle prices.
  - VIX construction mismatch: VIX itself is derived from a strip of OTM
    SPX options (a variance-swap replication), not a literal single-strike
    ATM implied vol. Using it as "the" BS input for an ATM straddle is a
    convenient proxy, not a mathematically exact one.
  - Early exercise / American-style features: not applicable here since SPX
    options are European-style, so this specific loss doesn't apply --
    worth noting explicitly so it doesn't look like an oversight.
  - Discrete strike availability, margin/collateral mechanics, and dividend
    treatment (SPX dividend yield is approximated, not tracked tick for
    tick) are all simplified or ignored.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import norm


@dataclass
class StraddleQuote:
    spot: float
    strike: float
    tenor_years: float
    vol: float  # decimal, e.g. 0.18 for 18%
    rate: float  # flat risk-free proxy, decimal
    div_yield: float
    call_price: float
    put_price: float

    @property
    def straddle_price(self) -> float:
        return self.call_price + self.put_price


def _d1_d2(spot: float, strike: float, tenor_years: float, vol: float, rate: float, div_yield: float):
    if tenor_years <= 0 or vol <= 0:
        return None, None
    d1 = (np.log(spot / strike) + (rate - div_yield + 0.5 * vol**2) * tenor_years) / (
        vol * np.sqrt(tenor_years)
    )
    d2 = d1 - vol * np.sqrt(tenor_years)
    return d1, d2


def bs_call(spot: float, strike: float, tenor_years: float, vol: float, rate: float = 0.0, div_yield: float = 0.0) -> float:
    if tenor_years <= 0:
        return max(spot - strike, 0.0)
    d1, d2 = _d1_d2(spot, strike, tenor_years, vol, rate, div_yield)
    return spot * np.exp(-div_yield * tenor_years) * norm.cdf(d1) - strike * np.exp(-rate * tenor_years) * norm.cdf(d2)


def bs_put(spot: float, strike: float, tenor_years: float, vol: float, rate: float = 0.0, div_yield: float = 0.0) -> float:
    if tenor_years <= 0:
        return max(strike - spot, 0.0)
    d1, d2 = _d1_d2(spot, strike, tenor_years, vol, rate, div_yield)
    return strike * np.exp(-rate * tenor_years) * norm.cdf(-d2) - spot * np.exp(-div_yield * tenor_years) * norm.cdf(-d1)


def price_atm_straddle(
    spot: float,
    tenor_years: float,
    vix_level: float,
    rate: float = 0.0,
    div_yield: float = 0.018,
) -> StraddleQuote:
    """Price an ATM straddle (strike = spot at initiation) using VIX/100 as
    the flat vol input.

    rate: flat risk-free rate proxy. Default 0.0 is a deliberate
        simplification -- document this choice in the README rather than
        silently picking a number. A more careful version would pull a
        3M T-bill or SOFR series and use the contemporaneous short rate;
        that's a reasonable v2 improvement, noted as out of scope here.
    div_yield: flat SPX dividend yield proxy (~1.8% is a reasonable
        long-run approximation; also flat/simplified rather than the
        actual time-varying SPX dividend yield).
    """
    vol = vix_level / 100.0
    strike = spot  # ATM at initiation
    call = bs_call(spot, strike, tenor_years, vol, rate, div_yield)
    put = bs_put(spot, strike, tenor_years, vol, rate, div_yield)
    return StraddleQuote(
        spot=spot,
        strike=strike,
        tenor_years=tenor_years,
        vol=vol,
        rate=rate,
        div_yield=div_yield,
        call_price=call,
        put_price=put,
    )


def reprice_to_current_spot(
    quote: StraddleQuote,
    current_spot: float,
    remaining_tenor_years: float,
    current_vix_level: float,
) -> float:
    """Mark an existing straddle (fixed strike from initiation) to a new
    spot/vol/remaining-tenor -- used for daily mark-to-market in the
    strategy simulation rather than only settling at expiry."""
    vol = current_vix_level / 100.0
    if remaining_tenor_years <= 0:
        return abs(current_spot - quote.strike)  # intrinsic value at expiry
    call = bs_call(current_spot, quote.strike, remaining_tenor_years, vol, quote.rate, quote.div_yield)
    put = bs_put(current_spot, quote.strike, remaining_tenor_years, vol, quote.rate, quote.div_yield)
    return call + put
