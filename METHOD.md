# Method: realized vs implied volatility (learning stack)

This document fixes definitions so code, plots, and backtests use one vocabulary.

## Symbols and data sources

- **Underlying:** daily adjusted close from Yahoo Finance (`yfinance`). Adjusted close incorporates splits and dividends for return calculation.
- **Implied volatility series (default):** CBOE **VIX** (`^VIX`) as a liquid, free **index** implied-volatility proxy (30-day expected volatility of the S&P 500, in vol points). It is not identical to 30-day ATM implied vol on SPY, but the pipeline (align, forward RV, premium, walk-forward) is the same. Replace with your own `data/iv_series.csv` (columns `date`, `iv`) when you have broker or vendor IV (e.g. 30d ATM SPY).
- **Optional options chain snapshot:** `ingest --options-snapshot` writes the **current** Yahoo Finance option chain (nearest expiry) to CSV for inspection (strikes, implied volatility, volume). This is **not** a historical IV time series.

## Realized volatility (RV)

- **Returns:** log returns on adjusted close, \(r_t = \ln(S_t / S_{t-1})\).
- **Window:** `N_TRADING` consecutive **future** trading days (default **21**), not including the close on the IV observation date. Forward window is days \(t+1, \ldots, t+N\).
- **Estimator (close-to-close):** sample standard deviation of \(\{r_{t+1},\ldots,r_{t+N}\}\) with Bessel correction (`ddof=1`), zero mean.
- **Annualization:** \(\mathrm{RV}_{\mathrm{ann}} = s \cdot \sqrt{252}\), where \(s\) is the sample standard deviation of those \(N\) daily log returns. This scales a **per-day** volatility estimate to **trading-year** terms (252 trading days per year).

**Note:** Alternative annualizers exist (`sqrt(252/N) * sqrt(sum r^2)` for realized variance). This stack uses the **constant sample size** close-to-close annualization above for clarity.

## Implied volatility (IV)

- **Default:** VIX level divided by 100 to decimal units (e.g. 18.5 → 0.185) so it is comparable to annualized RV decimals.
- **Custom:** CSV must use UTC dates (`YYYY-MM-DD`) and `iv` as **annualized decimal** (e.g. `0.22` for 22%).

## Horizon alignment

- **IV(t):** value on **calendar date** `t` (market close), aligned to underlying trading calendar; non-trading days forward-filled from last available IV.
- **Forward RV label RV_fwd(t):** RV computed from underlying returns over the **next** `N_TRADING` sessions after `t`. Rows where fewer than `N_TRADING` future days exist are dropped.
- **Premium (level):** `IV(t) - RV_fwd(t)` in decimal vol units (not variance).

## Leakage rules (for predictive rules)

- **Features at `t`:** may use information available at or before the close of `t` only (e.g. past RV, past IV, lags).
- **Labels for prediction:** forward excess return or forward RV must use returns **strictly after** `t` (implemented with shifted joins).
- **Walk-forward:** train on an expanding or rolling past window; test only on future segments. No shuffling of time.

## Frictions (back of envelope)

- Default one-way transaction cost **10 bps** (0.001) per trade leg for demonstration; override in code. Options reality is worse (spread, skew, pin); treat this as a lower bound.
