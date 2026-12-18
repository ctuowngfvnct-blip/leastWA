"""Thin CLI entrypoint for Plan D2 (Classical BLF + Minkowski NFP)."""

from __future__ import annotations

import argparse
from pathlib import Path

from leastwa.cli import data_dir
from leastwa.pland.d2_blf_nfp import solve_d2_blf_nfp, write_4col_comparison
from leastwa.pland.datasets import build_synthetic_circle_suite, select_sample_30
from leastwa.pland.runner import run_benchmark, write_benchmark_outputs
from leastwa.problem import load_problem

DEFAULT_OUT = Path(__file__).resolve().parents[2] / "pland_results"
QUICK_INDICES = (0, 4, 11)


def _load_suite(suite: str, train_dir: Path):
    if suite == "synthetic":
        return build_synthetic_circle_suite()
    if suite == "quick":
        return [(f"set_{i:06d}", load_problem(train_dir / f"set_{i:06d}.json")) for i in QUICK_INDICES]
    return [(p.stem, load_problem(p)) for p in select_sample_30(train_dir)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark Plan D2 Classical BLF + NFP")
    ap.add_argument("--suite", choices=("quick", "sample30", "synthetic"), default="quick")
    ap.add_argument("--budget", type=float, default=28.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--compare", action="store_true", help="Write 4-col Sample-30 28s comparison MD")
    a = ap.parse_args(argv)

    items = _load_suite(a.suite, data_dir())
    tag = f"d2_{a.suite}_{int(a.budget)}s"
    out_csv, out_md = a.out / f"{tag}.csv", a.out / f"{tag}.md"
    rows = run_benchmark({"d2_blf_nfp": solve_d2_blf_nfp}, items, budget_s=a.budget, seed=a.seed, suite=a.suite, live_csv=out_csv)
    write_benchmark_outputs(rows, out_csv, out_md, f"Plan D2 BLF+NFP ({a.suite}, {int(a.budget)}s)")
    if a.compare:
        write_4col_comparison(a.out, a.out / "d2_comparison_4col_28s.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
