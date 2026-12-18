"""Plan D4: Ablation comparison and Keep/Integrate gate reporting."""

from __future__ import annotations

import csv
import statistics
from pathlib import Path

from ..sparrow_io import REPO


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    """Read CSV rows safely, auto-detecting UTF-16 or UTF-8 BOM encodings."""
    head = path.read_bytes()[:4]
    enc = "utf-16" if head.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    with path.open("r", encoding=enc, newline="") as f:
        return list(csv.DictReader(f))


def _row_map(rows: list[dict[str, str]]) -> dict[str, dict[str, str]]:
    return {Path(r["file"]).stem: r for r in rows}


def _agg(rows: list[dict[str, str]]) -> dict[str, float | int]:
    if not rows:
        return {"files": 0, "sum_n": 0, "sum_wa": 0.0, "util": 0.0, "wall": 0.0, "valid": 0, "zero": 0}
    utils = [float(r["utilization"]) * (100.0 if float(r["utilization"]) <= 1.05 else 1.0) for r in rows]
    valids = [r["valid"].strip().lower() == "true" for r in rows]
    ns = [int(r["n"]) for r in rows]
    return {
        "files": len(rows),
        "sum_n": sum(ns),
        "sum_wa": sum(float(r["WA"]) for r in rows),
        "util": statistics.mean(utils),
        "wall": statistics.mean(float(r["wall_s"]) for r in rows),
        "valid": sum(valids),
        "zero": sum(x == 0 for x in ns),
    }


def _ablation_table(label: str, d5_rows: list[dict[str, str]], d4_rows: list[dict[str, str]]) -> tuple[list[str], str]:
    s5, s4 = _agg(d5_rows), _agg(d4_rows)
    dn = int(s4["sum_n"]) - int(s5["sum_n"])
    dwa = float(s4["sum_wa"]) - float(s5["sum_wa"])
    dt = float(s4["wall"]) - float(s5["wall"])
    err4 = int(s4["files"]) - int(s4["valid"])
    keep = err4 == 0 and int(s4["zero"]) <= int(s5["zero"]) and (dn > 0 or (dn == 0 and (dwa < -1e-6 or dt < -0.5)))
    verdict = "KEEP / INTEGRATE" if keep else "DROP (keep D5 baseline)"
    lines = [
        f"## Ablation {label}",
        "| Biến thể | Số file | Tổng `n` | Tổng `WA` (mm²) | Util TB (%) | `wall_s` TB | Hợp lệ | `n=0` |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
        f"| AI Off (`d5_hybrid`) | {s5['files']} | **{s5['sum_n']}** | {s5['sum_wa']:,.2f} | {s5['util']:.2f}% | {s5['wall']:.2f}s | {s5['valid']}/{s5['files']} | {s5['zero']} |",
        f"| AI On (`d4_ai`) | {s4['files']} | **{s4['sum_n']}** | {s4['sum_wa']:,.2f} | {s4['util']:.2f}% | {s4['wall']:.2f}s | {s4['valid']}/{s4['files']} | {s4['zero']} |",
        f"- Chênh lệch (`D4 - D5`): `Δn = {dn:+d}`, `ΔWA = {dwa:+,.2f} mm²`, `Δwall_s = {dt:+.2f}s`, `errors = {err4}` → **{verdict}**",
    ]
    return lines, verdict


def _group_b_section(b4_csv: Path, d5_105: list[dict[str, str]], d4_105: list[dict[str, str]]) -> list[str]:
    if not b4_csv.exists():
        return ["## Đối chiếu Nhóm B (`b4_results.csv`)", "- Không tìm thấy `b4_results.csv`."]
    b4_all = read_csv_rows(b4_csv)
    b4_full = _agg(b4_all)
    b4_by = _row_map(b4_all)
    stems = sorted({Path(r["file"]).stem for r in (d5_105 or d4_105)})
    b4_s30 = [b4_by[s] for s in stems if s in b4_by]
    lines = [
        "## Đối chiếu với Nhóm B (`b4_results.csv`, 105s Global Sparrow)",
        f"- **Full 1,000 files (`runs_b4_full`)**: `sum_n = {b4_full['sum_n']:,}`, `sum_WA = {b4_full['sum_wa']:,.2f} mm²`, `util_mean = {b4_full['util']:.2f}%`, `valid = {b4_full['valid']}/{b4_full['files']}`.",
    ]
    if b4_s30:
        sb = _agg(b4_s30)
        lines.extend([
            "",
            "| Phương pháp (Sample-30, 105s) | Số file | Tổng `n` | Tổng `WA` (mm²) | Util TB (%) | `wall_s` TB | Hợp lệ |",
            "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
            f"| Nhóm B (`b4_results`) | {sb['files']} | **{sb['sum_n']}** | {sb['sum_wa']:,.2f} | {sb['util']:.2f}% | {sb['wall']:.2f}s | {sb['valid']}/{sb['files']} |",
        ])
        for title, rows in (("Plan D5 (`d5_hybrid`)", d5_105), ("Plan D4 (`d4_ai`)", d4_105)):
            if rows:
                sr = _agg(rows)
                lines.append(f"| {title} | {sr['files']} | **{sr['sum_n']}** | {sr['sum_wa']:,.2f} | {sr['util']:.2f}% | {sr['wall']:.2f}s | {sr['valid']}/{sr['files']} |")
        lines.extend(_head_to_head_lines(b4_by, d5_105, d4_105, stems))
    return lines


def _head_to_head_lines(
    b4_by: dict[str, dict[str, str]],
    d5_rows: list[dict[str, str]],
    d4_rows: list[dict[str, str]],
    stems: list[str],
) -> list[str]:
    out: list[str] = []
    d5_by, d4_by = _row_map(d5_rows), _row_map(d4_rows)
    for label, cand in (("D5", d5_by), ("D4", d4_by)):
        if not cand:
            continue
        pairs = [(int(cand[s]["n"]), int(b4_by[s]["n"])) for s in stems if s in cand and s in b4_by]
        win = sum(a > b for a, b in pairs)
        tie = sum(a == b for a, b in pairs)
        loss = sum(a < b for a, b in pairs)
        out.append(f"- Đối đầu `{label}` vs `B4` trên {len(pairs)} bài Sample-30: thắng **{win}**, hòa **{tie}**, thua **{loss}** (`Δn = {sum(a - b for a, b in pairs):+d}`).")
    return out


def write_ablation_reports(out_dir: Path, b4_csv: Path | None = None) -> Path:
    """Compare D5 (AI Off) vs D4 (AI On) vs Group B B4 and write `d4_ablation_summary.md`."""
    out_dir.mkdir(parents=True, exist_ok=True)
    b4_path = b4_csv if b4_csv is not None else (REPO.parent / "b4_results.csv")
    md: list[str] = ["# BÁO CÁO ABLATION PLAN D4 (AI OFF vs AI ON)", ""]
    verdicts: list[str] = []
    pairs: dict[int, tuple[list[dict[str, str]], list[dict[str, str]]]] = {}
    for budget in (28, 105):
        p5 = out_dir / f"d5_sample30_{budget}s.csv"
        p4 = out_dir / f"d4_ablation_{budget}s.csv"
        r5 = read_csv_rows(p5) if p5.exists() else []
        r4 = read_csv_rows(p4) if p4.exists() else []
        pairs[budget] = (r5, r4)
        if r5 and r4:
            sec, verdict = _ablation_table(f"Sample-30 ({budget}s)", r5, r4)
            verdicts.append(f"- **{budget}s**: {verdict}")
            md.extend([*sec, ""])
    md.extend([*_group_b_section(b4_path, pairs[105][0], pairs[105][1]), ""])
    if verdicts:
        md.extend(["## Kết luận Cổng Keep/Integrate (D7 & D8)", *verdicts, ""])
    summary_path = out_dir / "d4_ablation_summary.md"
    summary_path.write_text("\n".join(md), encoding="utf-8")
    return summary_path
