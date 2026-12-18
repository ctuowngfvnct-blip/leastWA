"""Real end-to-end integration tests for B2 (circles) and B3 (original vertices + crop/rollback).

Uses the real nesting-solver.exe binary (no mocks) and verifies every output from disk
with leastwa.check().
"""

from __future__ import annotations

import json
import math
import os
import tempfile
from pathlib import Path

from leastwa import check, load_problem, load_solution, parse_problem, solve, write_solution
from leastwa.sparrow_io import REPO, crop_to_L, from_sparrow, run_sparrow, to_sparrow, used_length


def test_b2_real_circles(out_dir: Path) -> list[dict]:
    cases = [
        (
            "b2_circles_only",
            {
                "L": 1500,
                "W": 800,
                "pieces": [
                    {"id": "C_big", "quantity": 1, "radius": 80},
                    {"id": "C_small", "quantity": 3, "radius": 35},
                ],
            },
        ),
        (
            "b2_mixed_concave_and_circles",
            {
                "L": 2000,
                "W": 1000,
                "pieces": [
                    {"id": "L_piece", "quantity": 1, "vertices": [[0, 0], [140, 0], [140, 45], [45, 45], [45, 110], [0, 110]]},
                    {"id": "Disk_A", "quantity": 2, "radius": 50},
                    {"id": "Tri", "quantity": 1, "vertices": [[0, 0], [90, 0], [30, 70]]},
                ],
            },
        ),
        (
            "b2_large_circle_with_polygons",
            {
                "L": 2400,
                "W": 1500,
                "pieces": [
                    {"id": "HugeDisk", "quantity": 1, "radius": 300},
                    {"id": "Rect", "quantity": 4, "vertices": [[0, 0], [120, 0], [120, 70], [0, 70]]},
                ],
            },
        ),
    ]

    results = []
    for name, raw in cases:
        prob = parse_problem(raw)
        prob_path = out_dir / f"{name}_prob.json"
        sol_path = out_dir / f"{name}_sol.json"
        prob_path.write_text(json.dumps(raw), encoding="utf-8")

        res = solve(prob, time_limit=15.0, seed=1, workdir=out_dir / f"work_{name}", name=name)
        write_solution(res.placements, sol_path)
        rep = check(prob, load_solution(sol_path))

        assert rep.valid, f"{name} failed check: {rep.errors[:3]}"
        assert rep.n > 0, f"{name} got n=0"
        assert rep.error_count == 0 if hasattr(rep, "error_count") else len(rep.errors) == 0
        assert rep.max_fit_deviation <= 1e-6
        assert rep.min_gap is None or rep.min_gap >= 1.0 - 1e-6
        # Verify circles were written with "center" only and no "vertices"
        raw_sol = load_solution(sol_path)["placements"]
        for item in raw_sol:
            piece = prob.by_id[item["piece_id"]]
            if piece.is_circle:
                assert "center" in item and "vertices" not in item
            else:
                assert "vertices" in item and "center" not in item

        results.append({
            "case": name,
            "n": rep.n,
            "valid": rep.valid,
            "min_gap": rep.min_gap,
            "max_fit_deviation": rep.max_fit_deviation,
            "wall_s": round(res.wall_s, 3),
        })
    return results


def test_b3_real_crop_and_rollback(data_dir: Path, out_dir: Path) -> list[dict]:
    results = []

    # B3a: Force an overlong run (n > area_bound) with real nesting-solver.exe,
    # verify raw output fails check() with outside_sheet, and crop_to_L salvages valid sets.
    p0_path = data_dir / "set_000000.json"
    p0 = load_problem(p0_path)
    n_over = math.ceil(1.05 * p0.area_bound)
    ext = run_sparrow(to_sparrow(p0, n_over, "b3_over"), out_dir / "work_b3_over", seconds=8, seed=1)
    raw_pl = from_sparrow(p0, ext)
    rep_raw = check(p0, raw_pl)
    assert not rep_raw.valid, "Expected overlong n to exceed L and fail raw check"

    cropped = crop_to_L(p0, raw_pl)
    sol_crop = out_dir / "b3_cropped_sol.json"
    write_solution(cropped, sol_crop)
    rep_crop = check(p0, load_solution(sol_crop))
    assert rep_crop.valid and rep_crop.n > 0, f"crop_to_L failed: {rep_crop.errors[:3]}"
    assert rep_crop.max_fit_deviation <= 1e-6

    results.append({
        "case": "b3a_forced_overlong_crop",
        "n_requested": n_over,
        "used_length": round(used_length(p0, ext), 3),
        "raw_valid": rep_raw.valid,
        "raw_error_types": rep_raw.to_dict()["error_types"],
        "cropped_n": rep_crop.n,
        "cropped_valid": rep_crop.valid,
        "cropped_min_gap": rep_crop.min_gap,
        "max_fit_deviation": rep_crop.max_fit_deviation,
    })

    # B3b: set_000450.json (historically tricky in PROGRESS.md) via solve()
    p450_path = data_dir / "set_000450.json"
    p450 = load_problem(p450_path)
    res450 = solve(p450, time_limit=25.0, seed=1, workdir=out_dir / "work_450", name="set_000450")
    sol450 = out_dir / "b3_set_000450_sol.json"
    write_solution(res450.placements, sol450)
    rep450 = check(p450, load_solution(sol450))
    assert rep450.valid and rep450.n > 0
    assert rep450.max_fit_deviation <= 1e-6

    results.append({
        "case": "b3b_set_000450_solve",
        "n": rep450.n,
        "valid": rep450.valid,
        "min_gap": rep450.min_gap,
        "max_fit_deviation": rep450.max_fit_deviation,
        "wall_s": round(res450.wall_s, 3),
        "history": res450.history,
    })
    return results


def main() -> int:
    data_dir = Path(os.environ.get("LEASTWA_DATA", str(REPO.parent / "data" / "ITHackathon" / "train")))
    with tempfile.TemporaryDirectory(prefix="verify_b2_b3_") as tmp:
        out_dir = Path(tmp)
        b2 = test_b2_real_circles(out_dir)
        b3 = test_b3_real_crop_and_rollback(data_dir, out_dir)
        print(json.dumps({"B2": b2, "B3": b3}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
