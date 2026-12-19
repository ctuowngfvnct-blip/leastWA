"""Thin CLI entrypoint for Plan D4 AI Predictor training and ablation."""
from __future__ import annotations

import argparse
from pathlib import Path

from leastwa.cli import data_dir
from leastwa.pland.d4_ablation_report import write_ablation_reports
from leastwa.pland.d4_ai_predictor import (
    DEFAULT_FIT_PATH,
    fit_d4_models,
    load_d4_predictor,
    solve_d4_ai_portfolio,
)
from leastwa.pland.datasets import select_sample_30
from leastwa.pland.runner import run_benchmark, write_benchmark_outputs
from leastwa.problem import load_problem


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Plan D4 AI Predictor & Ablation CLI")
    ap.add_argument("--fit", action="store_true", help="Fit 970-row sklearn models")
    ap.add_argument("--summarize", action="store_true", help="Write d4_ablation_summary.md")
    ap.add_argument("--run", action="store_true", help="Run Sample-30 ablation benchmark")
    ap.add_argument("--budget", type=float, default=105.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "pland_results")
    a = ap.parse_args(argv)
    td = data_dir()
    if a.fit:
        print("D4 CV metrics:", fit_d4_models(td).cv_metrics)
    if a.summarize:
        print("Wrote ablation summary:", write_ablation_reports(a.out))
    if a.run or (not a.fit and not a.summarize):
        # Sample-30 needs the 970-file model; the committed default was trained on Sample-30 too.
        pred = load_d4_predictor(DEFAULT_FIT_PATH)
        if pred is None:
            raise SystemExit(f"No Sample-30-free model at {DEFAULT_FIT_PATH}; run with --fit first")
        items = [(p.stem, load_problem(p)) for p in select_sample_30(td)]
        tag = f"d4_ablation_{int(a.budget)}s"
        rows = run_benchmark({"d4_ai": lambda p, b, s: solve_d4_ai_portfolio(p, b, s, predictor=pred)}, items, a.budget, a.seed, "sample30", a.out / f"{tag}.csv")
        write_benchmark_outputs(rows, a.out / f"{tag}.csv", a.out / f"{tag}.md", f"Plan D4 AI Portfolio (sample30, {int(a.budget)}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
