# Data directory

- `spy_vix_daily.csv` — produced by `python -m vol_premium ingest` (merged underlying + IV proxy).
- `aligned_iv_rv.csv` — produced by `python -m vol_premium align` (forward RV + premium).
- `plots/` — PNGs from `python -m vol_premium plots`.
- `options_chain_nearest.csv` — optional; `python -m vol_premium ingest --options-snapshot` (current chain only).

Optional: place `iv_series.csv` here with columns `date,iv` (annualized decimal) and run ingest with `--iv-csv` pointing to it.
