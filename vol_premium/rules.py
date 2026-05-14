"""Leakage-safe feature rule + walk-forward evaluation with friction."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from vol_premium.definitions import DEFAULT_FRICTION_ONE_WAY


@dataclass
class WalkForwardConfig:
    train_min_rows: int = 252
    test_rows: int = 21
    step_rows: int = 21
    z_window: int = 60
    z_entry: float = 1.0
    friction_one_way: float = DEFAULT_FRICTION_ONE_WAY


def _rolling_zscore(series: pd.Series, window: int) -> pd.Series:
    m = series.rolling(window, min_periods=window).mean()
    s = series.rolling(window, min_periods=window).std(ddof=1)
    return (series - m) / s


def build_features_no_leakage(aligned: pd.DataFrame, z_window: int) -> pd.DataFrame:
    """
    Features at t use only information available at end of day t:
    - premium_lag1 = premium shifted by 1 (yesterday's realized label uses future; we lag feature use)
    Actually premium(t) = IV(t) - RV_fwd(t) uses future returns from t — so premium(t) is NOT known at t.

    For prediction at close t we must NOT use premium(t). We use:
    - iv_lag1, rv_short_past: realized vol over past N days ending at t (known at t)
    """
    d = aligned.sort_values("date").reset_index(drop=True).copy()
    r = np.log(d["adj_close"] / d["adj_close"].shift(1))
    n = 21
    # Past RV ending at t: uses returns t-n .. t-1 (shift so window ends yesterday)
    past_rv = r.rolling(n, min_periods=n).std(ddof=1) * np.sqrt(252)
    d["past_rv_ann"] = past_rv
    d["iv_decimal_lag1"] = d["iv_decimal"].shift(1)

    # Forward **excess** simple return over next test_rows — built separately in WF to avoid peeking
    d["log_ret_1"] = r
    return d


def walk_forward_strategy(
    aligned: pd.DataFrame,
    cfg: WalkForwardConfig | None = None,
) -> pd.DataFrame:
    """
    Simple rule: when z-score of (iv_lag1 - past_rv_ann) over z_window is high,
    short vol proxy: bet that forward realized will be **lower** than IV — here
    proxied by **negative** correlation with forward log return (index long vol / fear).

    Demonstration rule (teaching only):
    - Signal z_t = zscore over past `z_window` of (iv_lag1 - past_rv_ann)
    - If z_t > z_entry: position -1 (short risk / short SPY for demo), else 0
    - PnL = position * forward_sum_log_ret - friction * |delta position|

    This is a **toy** mapping; real vol trades are options. Friction is per rebalance.

    Timing: signal is read from row i-1 at market close; forward PnL uses log returns
    on rows i .. i+test_rows-1 (first holding day is i).
    """
    cfg = cfg or WalkForwardConfig()
    d = build_features_no_leakage(aligned, cfg.z_window)
    spread = d["iv_decimal_lag1"] - d["past_rv_ann"]
    d["spread"] = spread
    d["spread_z"] = _rolling_zscore(spread, cfg.z_window)

    rows = []
    i = cfg.train_min_rows
    n = len(d)
    prev_pos = 0.0
    while i + cfg.test_rows <= n:
        z_last = d["spread_z"].iloc[i - 1]
        if z_last is None or (isinstance(z_last, float) and np.isnan(z_last)):
            i += cfg.step_rows
            continue
        z_last = float(z_last)
        pos = -1.0 if z_last > cfg.z_entry else 0.0
        chunk = d["log_ret_1"].iloc[i : i + cfg.test_rows]
        if chunk.shape[0] < cfg.test_rows or chunk.isna().any():
            i += cfg.step_rows
            continue
        fr = float(chunk.sum())
        pnl = pos * fr - cfg.friction_one_way * abs(pos - prev_pos)
        rows.append(
            {
                "segment_start_idx": i,
                "segment_end_idx": i + cfg.test_rows - 1,
                "z_signal": z_last,
                "position": pos,
                "forward_log_return": fr,
                "pnl_after_friction": pnl,
            }
        )
        prev_pos = pos
        i += cfg.step_rows

    return pd.DataFrame(rows)


def run_walk_forward_report(aligned_csv: Path, out_csv: Path, cfg: WalkForwardConfig | None = None) -> pd.DataFrame:
    aligned = pd.read_csv(aligned_csv, parse_dates=["date"])
    wf = walk_forward_strategy(aligned, cfg)
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    wf.to_csv(out_csv, index=False)
    return wf
