"""Print summary statistics for aligned IV vs forward RV."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def print_aligned_summary(aligned_csv: Path) -> None:
    d = pd.read_csv(aligned_csv, parse_dates=["date"])
    prem = d["premium"].dropna()
    print("--- Aligned series summary ---")
    print(f"rows: {len(d)}")
    print(f"date range: {d['date'].min().date()} .. {d['date'].max().date()}")
    print(f"mean IV: {d['iv_decimal'].mean():.4f}")
    print(f"mean forward RV: {d['rv_forward_ann'].mean():.4f}")
    print(f"mean premium (IV - RV_fwd): {prem.mean():.4f}")
    print(f"std premium: {prem.std(ddof=1):.4f}")
    print(f"fraction premium > 0: {(prem > 0).mean():.3f}")
