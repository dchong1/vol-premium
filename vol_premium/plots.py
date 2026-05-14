"""Sanity plots: IV vs forward RV, premium distribution, autocorrelation."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


def plot_iv_vs_forward_rv(aligned: pd.DataFrame, out_path: Path, title: str) -> Path:
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(aligned["date"], aligned["iv_decimal"], label="IV (decimal ann.)", alpha=0.85)
    ax.plot(aligned["date"], aligned["rv_forward_ann"], label="Forward RV (ann.)", alpha=0.85)
    ax.set_title(title)
    ax.legend()
    ax.set_xlabel("Date")
    ax.set_ylabel("Volatility (annualized decimal)")
    fig.autofmt_xdate()
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_premium_hist(aligned: pd.DataFrame, out_path: Path, title: str) -> Path:
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.hist(aligned["premium"].dropna(), bins=40, color="steelblue", edgecolor="white", alpha=0.9)
    ax.axvline(0.0, color="black", linestyle="--", linewidth=1)
    ax.set_title(title)
    ax.set_xlabel("IV - forward RV (decimal)")
    ax.set_ylabel("Count")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def plot_premium_acf(aligned: pd.DataFrame, out_path: Path, title: str, max_lag: int = 40) -> Path:
    s = aligned["premium"].dropna().reset_index(drop=True)
    n = len(s)
    lags = range(1, min(max_lag, n - 1) + 1)
    acf = []
    mu = s.mean()
    denom = ((s - mu) ** 2).sum()
    for k in lags:
        num = ((s.iloc[k:].reset_index(drop=True) - mu) * (s.iloc[:-k].reset_index(drop=True) - mu)).sum()
        acf.append(num / denom if denom > 0 else float("nan"))

    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(list(lags), acf, color="coral", edgecolor="white")
    ax.axhline(0.0, color="black", linewidth=0.8)
    ax.set_title(title)
    ax.set_xlabel("Lag (days)")
    ax.set_ylabel("ACF (premium)")
    fig.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def run_sanity_plots(aligned_csv: Path, output_dir: Path) -> dict[str, Path]:
    aligned = pd.read_csv(aligned_csv, parse_dates=["date"])
    output_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "iv_rv": plot_iv_vs_forward_rv(
            aligned,
            output_dir / "iv_vs_forward_rv.png",
            "IV vs forward realized vol",
        ),
        "premium_hist": plot_premium_hist(
            aligned,
            output_dir / "premium_hist.png",
            "Premium (IV - forward RV) distribution",
        ),
        "premium_acf": plot_premium_acf(
            aligned,
            output_dir / "premium_acf.png",
            "Premium autocorrelation (sample ACF)",
        ),
    }
    return paths
