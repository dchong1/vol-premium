"""Align IV at t with forward realized volatility over N trading days."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from vol_premium.definitions import ANNUALIZATION_DAYS, FORWARD_TRADING_DAYS


def _log_returns(adj_close: pd.Series) -> pd.Series:
    return np.log(adj_close / adj_close.shift(1))


def forward_realized_vol(
    df: pd.DataFrame,
    n_forward: int = FORWARD_TRADING_DAYS,
    annualization: int = ANNUALIZATION_DAYS,
) -> pd.DataFrame:
    """
    For each row index i (by chronological order), compute RV from returns
    strictly after date i over the next n_forward trading days (closes i+1 .. i+n_forward).
    """
    d = df.sort_values("date").reset_index(drop=True).copy()
    r = _log_returns(d["adj_close"])
    # Rolling std over next n_forward returns: shift so that at i we use r[i+1:i+n_forward+1]
    fwd_rv = []
    for i in range(len(d)):
        window = r.iloc[i + 1 : i + 1 + n_forward]
        if window.shape[0] < n_forward or window.isna().any():
            fwd_rv.append(np.nan)
        else:
            s = window.std(ddof=1)
            fwd_rv.append(float(s * np.sqrt(annualization)))
    d["rv_forward_ann"] = fwd_rv
    d["premium"] = d["iv_decimal"] - d["rv_forward_ann"]
    return d


def load_merged_csv(path: Path) -> pd.DataFrame:
    d = pd.read_csv(path, parse_dates=["date"])
    d["date"] = pd.to_datetime(d["date"]).dt.normalize()
    return d.sort_values("date").reset_index(drop=True)


def build_aligned_frame(
    merged_csv: Path,
    n_forward: int = FORWARD_TRADING_DAYS,
    annualization: int = ANNUALIZATION_DAYS,
) -> pd.DataFrame:
    base = load_merged_csv(merged_csv)
    aligned = forward_realized_vol(base, n_forward=n_forward, annualization=annualization)
    aligned = aligned.dropna(subset=["rv_forward_ann"]).reset_index(drop=True)
    return aligned


def save_aligned(aligned: pd.DataFrame, out_path: Path) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    aligned.to_csv(out_path, index=False)
    return out_path
