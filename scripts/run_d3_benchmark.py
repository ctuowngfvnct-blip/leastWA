"""Thin CLI entrypoint for Plan D3 (Interlocking Periodic Tiling) vs Sparrow Baseline."""

from __future__ import annotations

import argparse
from pathlib import Path

from leastwa.cli import data_dir
from leastwa.pland.baseline_sparrow import solve_baseline_sparrow
from leastwa.pland.d3_periodic_tiling import solve_d3_periodic_tiling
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
    ap = argparse.ArgumentParser(description="Benchmark Plan D3 Periodic Tiling vs Sparrow Baseline")
    ap.add_argument("--suite", choices=("quick", "sample30", "synthetic"), default="quick")
    ap.add_argument("--budget", type=float, default=28.0, help="Seconds per file (28=quick, 105=full)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args(argv)

    items = _load_suite(a.suite, data_dir())
    methods = {"baseline_sparrow": solve_baseline_sparrow, "d3_periodic": solve_d3_periodic_tiling}
    tag = f"d3_{a.suite}_{int(a.budget)}s"
    out_csv, out_md = a.out / f"{tag}.csv", a.out / f"{tag}.md"
    rows = run_benchmark(methods, items, budget_s=a.budget, seed=a.seed, suite=a.suite, live_csv=out_csv)
    write_benchmark_outputs(rows, out_csv, out_md, f"Plan D3 vs Baseline ({a.suite}, {int(a.budget)}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
