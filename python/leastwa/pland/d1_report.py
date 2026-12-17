"""Batch runner and Markdown/CSV reporter for Plan D1 tighter upper bounds."""

from __future__ import annotations

import csv
import statistics
from dataclasses import asdict, fields
from pathlib import Path

from ..problem import load_problem
from .d1_tight_bounds import BoundReport, compute_bounds
from .datasets import MILESTONE_INDICES, build_synthetic_circle_suite, select_sample_30


def _write_csv(reports: list[BoundReport], out_csv: Path) -> None:
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    cols = [f.name for f in fields(BoundReport)]
    with out_csv.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        for r in reports:
            writer.writerow(asdict(r))


def _suite_stats_lines(title: str, rows: list[BoundReport]) -> list[str]:
    if not rows:
        return [f"### {title}", "- Không có dữ liệu."]
    n_files = len(rows)
    red_naive = [r.reduction_vs_naive for r in rows]
    red_inf = [r.reduction_vs_inflated for r in rows]
    total_naive = sum(r.ub_naive for r in rows)
    total_inf = sum(r.ub_inflated for r in rows)
    total_tight = sum(r.tight_bound for r in rows)
    avg_ms = statistics.mean(r.elapsed_ms for r in rows)
    return [
        f"### {title} ({n_files} file)",
        f"- Tổng `ub_naive`: **{total_naive}** | Tổng `ub_inflated`: **{total_inf}** | Tổng `tight_bound`: **{total_tight}**",
        f"- Số file siết giảm so với `ub_naive`: **{sum(x > 0 for x in red_naive)}/{n_files}** (tổng giảm **{sum(red_naive)}** bộ, max giảm **{max(red_naive)}** bộ)",
        f"- Số file siết giảm thêm so với `ub_inflated`: **{sum(x > 0 for x in red_inf)}/{n_files}** (tổng giảm thêm **{sum(red_inf)}** bộ, max giảm **{max(red_inf)}** bộ)",
        f"- Thời gian tính trung bình: **{avg_ms:.2f} ms/file** (tổng **{sum(r.elapsed_ms for r in rows)/1000:.2f} s**)",
    ]


def _format_table(rows: list[BoundReport]) -> list[str]:
    lines = [
        "| File | `area_bound` | `ub_naive` | `ub_inflated` | `ub_disk` | `ub_morph` | `ub_fit` | **`tight_bound`** | Giảm vs naive |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        lines.append(
            f"| `{r.file}` | {r.area_bound_real:.2f} | {r.ub_naive} | {r.ub_inflated} | "
            f"{r.ub_disk_strip} | {r.ub_morph_closing} | {r.ub_single_fit} | **{r.tight_bound}** | -{r.reduction_vs_naive} |"
        )
    return lines


def run_d1_suite(train_dir: Path, out_dir: Path) -> tuple[Path, Path, list[BoundReport]]:
    """Run Plan D1 across all train files and Synthetic-Circle-10, writing CSV + MD summary."""
    train_files = sorted(train_dir.glob("set_*.json"))
    train_reports = [compute_bounds(load_problem(p), file=p.stem, suite="train") for p in train_files]
    syn_reports = [compute_bounds(prob, file=name, suite="synthetic") for name, prob in build_synthetic_circle_suite()]
    all_reports = train_reports + syn_reports

    out_csv = out_dir / "d1_bounds.csv"
    out_md = out_dir / "d1_summary.md"
    _write_csv(all_reports, out_csv)

    sample30_stems = {p.stem for p in select_sample_30(train_dir)}
    sample30_rows = [r for r in train_reports if r.file in sample30_stems]
    milestone_stems = {f"set_{i:06d}" for i in MILESTONE_INDICES}
    milestone_rows = [r for r in train_reports if r.file in milestone_stems]

    md_lines = [
        "# KẾT QUẢ PLAN D1 — CẬN TRÊN HÌNH HỌC CHẶT HƠN (TIGHTER UPPER BOUNDS)",
        "",
        *_suite_stats_lines("1. Toàn bộ tập huấn luyện (1.000 file)", train_reports),
        "",
        *_suite_stats_lines("2. Bộ mẫu phân tầng Sample-30", sample30_rows),
        "",
        *_suite_stats_lines("3. Bộ tổng hợp có Hình tròn & Ca biên (Synthetic-Circle-10)", syn_reports),
        "",
        "## Bảng chi tiết các file mốc (Milestone files trong `docs/design.md`)",
        *_format_table(milestone_rows),
        "",
        "## Bảng chi tiết Synthetic-Circle-10",
        *_format_table(syn_reports),
        "",
    ]
    out_md.write_text("\n".join(md_lines), encoding="utf-8")
    return out_csv, out_md, all_reports
