"""Download underlying OHLCV and IV proxy series (see METHOD.md)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import yfinance as yf

from .definitions import DEFAULT_IV_SYMBOL, DEFAULT_UNDERLYING


def _project_data_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data"


def fetch_underlying_history(
    symbol: str = DEFAULT_UNDERLYING,
    period: str = "5y",
    interval: str = "1d",
) -> pd.DataFrame:
    """Adjusted close history for RV; columns: Open, High, Low, Close, Adj Close, Volume."""
    t = yf.Ticker(symbol)
    df = t.history(period=period, interval=interval, auto_adjust=False)
    if df.empty:
        raise RuntimeError(f"No data returned for underlying {symbol!r}")
    df = df.rename_axis("date").reset_index()
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    return df


def fetch_iv_proxy_history(
    symbol: str = DEFAULT_IV_SYMBOL,
    period: str = "5y",
    interval: str = "1d",
) -> pd.DataFrame:
    """IV proxy (e.g. VIX); columns include Close as VIX level in vol points."""
    t = yf.Ticker(symbol)
    df = t.history(period=period, interval=interval, auto_adjust=False)
    if df.empty:
        raise RuntimeError(f"No data returned for IV proxy {symbol!r}")
    df = df.rename_axis("date").reset_index()
    df["date"] = pd.to_datetime(df["date"]).dt.tz_localize(None).dt.normalize()
    return df


def load_iv_series_csv(path: Path) -> pd.DataFrame:
    """Optional user IV: columns date, iv (annualized decimal)."""
    raw = pd.read_csv(path, parse_dates=["date"])
    raw["date"] = pd.to_datetime(raw["date"]).dt.normalize()
    if "iv" not in raw.columns:
        raise ValueError("CSV must contain column 'iv'")
    return raw[["date", "iv"]].sort_values("date")


def merge_underlying_and_iv(
    underlying: pd.DataFrame,
    iv_proxy: pd.DataFrame,
    iv_csv: Path | None = None,
) -> pd.DataFrame:
    """One row per trading date: Adj Close, iv_decimal."""
    u = underlying[["date", "Adj Close"]].copy()
    u = u.rename(columns={"Adj Close": "adj_close"})

    if iv_csv is not None and iv_csv.is_file():
        iv_df = load_iv_series_csv(iv_csv)
        iv_df = iv_df.rename(columns={"iv": "iv_decimal"})
    else:
        iv_df = iv_proxy[["date", "Close"]].copy()
        iv_df = iv_df.rename(columns={"Close": "vix_points"})
        iv_df["iv_decimal"] = iv_df["vix_points"] / 100.0

    out = pd.merge(u, iv_df[["date", "iv_decimal"]], on="date", how="inner")
    out = out.sort_values("date").reset_index(drop=True)
    return out


def save_raw_bundle(
    merged: pd.DataFrame,
    out_dir: Path | None = None,
    basename: str = "spy_vix_daily",
) -> tuple[Path, Path]:
    out_dir = out_dir or _project_data_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / f"{basename}.csv"
    merged.to_csv(csv_path, index=False)
    meta_path = out_dir / f"{basename}.meta.txt"
    meta_path.write_text(
        "Columns: date, adj_close, iv_decimal\n"
        "iv_decimal from VIX/100 unless data/iv_series.csv supplied.\n",
        encoding="utf-8",
    )
    return csv_path, meta_path


def save_options_chain_snapshot(
    symbol: str = DEFAULT_UNDERLYING,
    out_path: Path | None = None,
    expiry_index: int = 0,
) -> Path | None:
    """
    Persist **current** Yahoo option chain for nearest expiry (not historical IV).
    For learning: inspect strikes, IV, volume. Historical ATM IV belongs in iv_series.csv
    from a vendor or broker export.
    """
    out_path = out_path or (_project_data_dir() / "options_chain_nearest.csv")
    t = yf.Ticker(symbol)
    dates = getattr(t, "options", None)
    if not dates:
        return None
    exp = dates[min(expiry_index, len(dates) - 1)]
    chain = t.option_chain(exp)
    calls = chain.calls.copy()
    calls["kind"] = "call"
    puts = chain.puts.copy()
    puts["kind"] = "put"
    both = pd.concat([calls, puts], ignore_index=True)
    both["underlying"] = symbol
    both["expiry"] = exp
    out_path.parent.mkdir(parents=True, exist_ok=True)
    both.to_csv(out_path, index=False)
    return out_path


def ingest_to_csv(
    underlying_symbol: str = DEFAULT_UNDERLYING,
    iv_symbol: str = DEFAULT_IV_SYMBOL,
    period: str = "5y",
    iv_csv: str | None = None,
    out_dir: str | None = None,
) -> Path:
    """Fetch Yahoo data and write merged CSV under data/."""
    u = fetch_underlying_history(underlying_symbol, period=period)
    iv = fetch_iv_proxy_history(iv_symbol, period=period)
    csv_path_obj = Path(iv_csv) if iv_csv else None
    merged = merge_underlying_and_iv(u, iv, iv_csv=csv_path_obj)
    od = Path(out_dir) if out_dir else _project_data_dir()
    path, _ = save_raw_bundle(merged, out_dir=od)
    return path
