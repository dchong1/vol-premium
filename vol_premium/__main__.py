"""CLI: ingest -> align -> plots -> walk-forward."""

from __future__ import annotations

import argparse
import os
from pathlib import Path

# Writable matplotlib config when ~/.matplotlib is not writable (CI / sandbox).
_root = Path(__file__).resolve().parent.parent
os.environ.setdefault("MPLCONFIGDIR", str(_root / ".mplconfig"))

from .align import build_aligned_frame, save_aligned
from .definitions import DEFAULT_IV_SYMBOL, DEFAULT_UNDERLYING
from .ingest import ingest_to_csv, save_options_chain_snapshot
from .plots import run_sanity_plots
from .rules import WalkForwardConfig, run_walk_forward_report
from .summary import print_aligned_summary


def _default_paths() -> tuple[Path, Path, Path, Path]:
    root = Path(__file__).resolve().parent.parent
    data = root / "data"
    return (
        data / "spy_vix_daily.csv",
        data / "aligned_iv_rv.csv",
        data / "plots",
        data / "walkforward_segments.csv",
    )


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Vol premium learning pipeline")
    sub = p.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("ingest", help="Download Yahoo merged CSV")
    pi.add_argument("--underlying", default=DEFAULT_UNDERLYING)
    pi.add_argument("--iv-symbol", default=DEFAULT_IV_SYMBOL)
    pi.add_argument("--period", default="5y")
    pi.add_argument("--iv-csv", default=None, help="Optional path to data/iv_series.csv")
    pi.add_argument("--out-dir", default=None)
    pi.add_argument(
        "--options-snapshot",
        action="store_true",
        help="Also save current Yahoo option chain (nearest expiry) to data/options_chain_nearest.csv",
    )

    pa = sub.add_parser("align", help="Build aligned IV vs forward RV CSV")
    pa.add_argument("--in", dest="inp", default=None)
    pa.add_argument("--out", default=None)

    pp = sub.add_parser("plots", help="Write sanity charts to data/plots/")
    pp.add_argument("--in", dest="inp", default=None)
    pp.add_argument("--out-dir", default=None)

    pw = sub.add_parser("walkforward", help="Run toy walk-forward and write CSV")
    pw.add_argument("--in", dest="inp", default=None)
    pw.add_argument("--out", default=None)
    pw.add_argument("--train-min", type=int, default=252)
    pw.add_argument("--test-rows", type=int, default=21)
    pw.add_argument("--step-rows", type=int, default=21)
    pw.add_argument("--z-window", type=int, default=60)
    pw.add_argument("--z-entry", type=float, default=1.0)
    pw.add_argument("--friction", type=float, default=0.001)

    pr = sub.add_parser("run-all", help="ingest + align + plots + walkforward")
    pr.add_argument("--period", default="5y")

    args = p.parse_args(argv)
    merged_p, aligned_p, plot_dir, wf_p = _default_paths()

    if args.cmd == "ingest":
        path = ingest_to_csv(
            underlying_symbol=args.underlying,
            iv_symbol=args.iv_symbol,
            period=args.period,
            iv_csv=args.iv_csv,
            out_dir=args.out_dir,
        )
        print(path)
        if args.options_snapshot:
            snap = save_options_chain_snapshot(symbol=args.underlying)
            print(f"options_snapshot={snap}")

    elif args.cmd == "align":
        inp = Path(args.inp) if args.inp else merged_p
        out = Path(args.out) if args.out else aligned_p
        aligned = build_aligned_frame(inp)
        save_aligned(aligned, out)
        print(out)

    elif args.cmd == "plots":
        inp = Path(args.inp) if args.inp else aligned_p
        out_dir = Path(args.out_dir) if args.out_dir else plot_dir
        print_aligned_summary(inp)
        paths = run_sanity_plots(inp, out_dir)
        for k, v in paths.items():
            print(f"{k}: {v}")

    elif args.cmd == "walkforward":
        inp = Path(args.inp) if args.inp else aligned_p
        out = Path(args.out) if args.out else wf_p
        cfg = WalkForwardConfig(
            train_min_rows=args.train_min,
            test_rows=args.test_rows,
            step_rows=args.step_rows,
            z_window=args.z_window,
            z_entry=args.z_entry,
            friction_one_way=args.friction,
        )
        wf = run_walk_forward_report(inp, out, cfg)
        print(f"wrote {out}")
        if len(wf):
            print(
                f"segments={len(wf)} mean_pnl={wf['pnl_after_friction'].mean():.6f} "
                f"sum_pnl={wf['pnl_after_friction'].sum():.6f}"
            )

    elif args.cmd == "run-all":
        ingest_to_csv(period=args.period)
        aligned = build_aligned_frame(merged_p)
        save_aligned(aligned, aligned_p)
        print_aligned_summary(aligned_p)
        run_sanity_plots(aligned_p, plot_dir)
        cfg = WalkForwardConfig()
        run_walk_forward_report(aligned_p, wf_p, cfg)
        print(f"merged={merged_p}\naligned={aligned_p}\nplots={plot_dir}\nwalkforward={wf_p}")


if __name__ == "__main__":
    main()
