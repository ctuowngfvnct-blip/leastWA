"""Thin CLI entrypoint for Plan D1 tighter upper bounds benchmark."""

from __future__ import annotations

import argparse
from pathlib import Path

from leastwa.cli import data_dir
from leastwa.pland.d1_report import run_d1_suite

DEFAULT_OUT = Path(__file__).resolve().parents[2] / "pland_results"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run Plan D1 tighter geometric upper bounds")
    ap.add_argument("--data", type=Path, default=data_dir(), help="Train dataset folder")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output folder (outside repo)")
    args = ap.parse_args(argv)
    out_csv, out_md, reports = run_d1_suite(args.data, args.out)
    print(f"D1 complete: {len(reports)} instances -> {out_csv} | {out_md}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
