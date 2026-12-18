"""Thin CLI entrypoint for Plan D5 Hybrid Portfolio benchmark."""
from __future__ import annotations

import argparse
from pathlib import Path

from leastwa.cli import data_dir
from leastwa.pland.d5_hybrid_portfolio import solve_d5_hybrid_portfolio
from leastwa.pland.datasets import build_synthetic_circle_suite, select_sample_30
from leastwa.pland.runner import run_benchmark, write_benchmark_outputs
from leastwa.problem import load_problem
from leastwa.solution import write_solution


def _export_wrap(items, out_dir: Path):
    names = iter(n for n, _ in items)
    out_dir.mkdir(parents=True, exist_ok=True)
    def _fn(prob, budget_s: float, seed: int):
        pl, note = solve_d5_hybrid_portfolio(prob, budget_s=budget_s, seed=seed)
        stem = next(names)
        if pl:
            write_solution(pl, out_dir / f"{stem}.json")
        return pl, note
    return _fn


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Benchmark Plan D5 Hybrid Portfolio")
    ap.add_argument("--suite", choices=("quick", "sample30", "synthetic"), default="quick")
    ap.add_argument("--budget", type=float, default=105.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "pland_results")
    ap.add_argument("--export-solutions", type=Path, default=None)
    a = ap.parse_args(argv)
    td = data_dir()
    items = build_synthetic_circle_suite() if a.suite == "synthetic" else ([(f"set_{i:06d}", load_problem(td / f"set_{i:06d}.json")) for i in (0, 4, 11)] if a.suite == "quick" else [(p.stem, load_problem(p)) for p in select_sample_30(td)])
    fn = solve_d5_hybrid_portfolio if a.export_solutions is None else _export_wrap(items, a.export_solutions)
    tag = f"d5_{a.suite}_{int(a.budget)}s"
    rows = run_benchmark({"d5_hybrid": fn}, items, a.budget, a.seed, a.suite, a.out / f"{tag}.csv")
    write_benchmark_outputs(rows, a.out / f"{tag}.csv", a.out / f"{tag}.md", f"Plan D5 Hybrid Portfolio ({a.suite}, {int(a.budget)}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
