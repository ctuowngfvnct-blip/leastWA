"""Standardized benchmark runner and Markdown/CSV reporter for Plan D vs Baseline."""

from __future__ import annotations

import csv
import statistics
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, fields
from pathlib import Path

from ..checker import check
from ..problem import Problem
from ..solution import Placement
from .d1_tight_bounds import compute_bounds

HARD_TIME_LIMIT_S = 120.0
SolverFn = Callable[[Problem, float, int], tuple[list[Placement], str]]


@dataclass(frozen=True)
class BenchmarkRow:
    """Unified benchmark result aligned with Team A's columns plus D1 tight bounds."""

    method: str
    suite: str
    file: str
    n: int
    WA: float
    utilization: float
    min_gap: float | None
    wall_s: float
    valid: bool
    area_bound: float
    tight_bound: int
    pct_area_bound: float
    pct_tight_bound: float
    errors: str
    note: str


def evaluate_one(
    method: str,
    solver_fn: SolverFn,
    name: str,
    problem: Problem,
    budget_s: float,
    seed: int,
    suite: str,
) -> BenchmarkRow:
    """Run one solver on one problem and verify strictly with `leastwa.check`."""
    bound = compute_bounds(problem, file=name, suite=suite)
    t0 = time.perf_counter()
    try:
        placements, note = solver_fn(problem, budget_s, seed)
    except Exception as exc:
        placements, note = [], f"error: {exc}"
    wall_s = round(time.perf_counter() - t0, 3)

    rep = check(problem, placements)
    valid = rep.valid and wall_s <= HARD_TIME_LIMIT_S
    n = rep.n if valid else 0
    util = (n * problem.set_area) / (problem.L * problem.W) if valid else 0.0
    err_map = rep.to_dict()["error_types"]
    if wall_s > HARD_TIME_LIMIT_S:
        err_map["timeout"] = 1
    pct_area = (100.0 * n / bound.area_bound_real) if bound.area_bound_real > 0 else 0.0
    pct_tight = (100.0 * n / bound.tight_bound) if bound.tight_bound > 0 else (100.0 if n == 0 else 0.0)
    return BenchmarkRow(
        method=method, suite=suite, file=name, n=n, WA=round(problem.waste(n), 2),
        utilization=round(util * 100.0, 2),
        min_gap=round(rep.min_gap, 4) if rep.min_gap is not None else None,
        wall_s=wall_s, valid=valid, area_bound=round(bound.area_bound_real, 2),
        tight_bound=bound.tight_bound, pct_area_bound=round(pct_area, 2),
        pct_tight_bound=round(pct_tight, 2), errors=str(err_map) if err_map else "", note=note,
    )


def run_benchmark(
    methods: dict[str, SolverFn],
    items: list[tuple[str, Problem]],
    budget_s: float,
    seed: int,
    suite: str,
    live_csv: Path | None = None,
) -> list[BenchmarkRow]:
    """Run all methods across all items sequentially to avoid CPU thread contention."""
    rows: list[BenchmarkRow] = []
    if live_csv is not None:
        live_csv.parent.mkdir(parents=True, exist_ok=True)
        with live_csv.open("w", encoding="utf-8-sig", newline="") as f:
            csv.DictWriter(f, fieldnames=[fld.name for fld in fields(BenchmarkRow)]).writeheader()
    for name, prob in items:
        for method_name, fn in methods.items():
            row = evaluate_one(method_name, fn, name, prob, budget_s, seed, suite)
            rows.append(row)
            if live_csv is not None:
                with live_csv.open("a", encoding="utf-8-sig", newline="") as f:
                    csv.DictWriter(f, fieldnames=[fld.name for fld in fields(BenchmarkRow)]).writerow(asdict(row))
            print(
                f"[{method_name:<12}] {name:<26} n={row.n:>3}/{row.tight_bound:<3} "
                f"util={row.utilization:>5.2f}% gap={str(row.min_gap):<6} "
                f"t={row.wall_s:>6.2f}s valid={row.valid} | {row.note}",
                flush=True,
            )
    return rows


def _summary_lines(rows: list[BenchmarkRow]) -> list[str]:
    by_method: dict[str, list[BenchmarkRow]] = {}
    for r in rows:
        by_method.setdefault(r.method, []).append(r)
    lines = [
        "## Tổng hợp theo phương pháp",
        "| Method | Số file | Tổng `n` | Tổng `WA` (mm²) | Util TB (%) | % `tight_bound` TB | Thời gian TB (s) | Hợp lệ |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for method, mrows in by_method.items():
        tot_n = sum(r.n for r in mrows)
        tot_wa = sum(r.WA for r in mrows)
        avg_util = statistics.mean(r.utilization for r in mrows)
        avg_pct = statistics.mean(r.pct_tight_bound for r in mrows)
        avg_t = statistics.mean(r.wall_s for r in mrows)
        n_ok = sum(r.valid for r in mrows)
        lines.append(
            f"| `{method}` | {len(mrows)} | **{tot_n}** | {tot_wa:,.2f} | {avg_util:.2f}% | "
            f"{avg_pct:.2f}% | {avg_t:.2f} | {n_ok}/{len(mrows)} |"
        )
    return lines


def _detail_lines(rows: list[BenchmarkRow]) -> list[str]:
    lines = [
        "## Chi tiết từng file",
        "| File | Method | `n` | `tight_bound` | `% tight` | `WA` | `util` (%) | `min_gap` | `wall_s` | `valid` | Ghi chú |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |",
    ]
    for r in rows:
        mg = f"{r.min_gap:.4f}" if r.min_gap is not None else "-"
        lines.append(
            f"| `{r.file}` | `{r.method}` | **{r.n}** | {r.tight_bound} | {r.pct_tight_bound:.1f}% | "
            f"{r.WA:,.2f} | {r.utilization:.2f}% | {mg} | {r.wall_s:.2f}s | {r.valid} | {r.note} |"
        )
    return lines


def write_benchmark_outputs(rows: list[BenchmarkRow], out_csv: Path, out_md: Path, title: str) -> None:
    """Persist benchmark results to CSV and Markdown outside the repository."""
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    cols = [f.name for f in fields(BenchmarkRow)]
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for r in rows:
            writer.writerow(asdict(r))

    md = [f"# {title}", "", *_summary_lines(rows), "", *_detail_lines(rows), ""]
    out_md.write_text("\n".join(md), encoding="utf-8")
