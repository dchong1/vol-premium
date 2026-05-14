"""Single source of truth for horizons and defaults. See ../METHOD.md."""

# Trading days per year for annualization (US equities convention).
ANNUALIZATION_DAYS = 252

# Forward window length for realized vol label (trading days after IV date).
FORWARD_TRADING_DAYS = 21

# Default tickers: SPY returns, VIX as IV proxy (see METHOD.md).
DEFAULT_UNDERLYING = "SPY"
DEFAULT_IV_SYMBOL = "^VIX"

# Demo friction: one-way cost per notional traded (options reality is higher).
DEFAULT_FRICTION_ONE_WAY = 0.001
