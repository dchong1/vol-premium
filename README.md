# Vol premium (learning)

Pipeline for **realized vs implied** volatility alignment, sanity plots, and a **toy** walk-forward rule. Definitions live in [METHOD.md](METHOD.md).

## Setup

```bash
cd vol-premium
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run end-to-end

```bash
python -m vol_premium run-all --period 5y
```

Or stepwise:

```bash
python -m vol_premium ingest --period 5y
python -m vol_premium ingest --period 5y --options-snapshot   # optional: current option chain CSV
python -m vol_premium align
python -m vol_premium plots
python -m vol_premium walkforward
```

Outputs under `data/` (see [data/README.md](data/README.md)).

## Notes

- Default IV series is **VIX** (`^VIX`), not single-name 30d ATM. See METHOD.md for how to plug in broker IV.
- Walk-forward PnL uses a **demonstration** short-equity mapping; it is not a vol carry backtest.
