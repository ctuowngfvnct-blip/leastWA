"""Standardized benchmark datasets for Plan D: stratified Sample-30 and Synthetic-Circle-10."""

from __future__ import annotations

import math
from pathlib import Path

from ..problem import Problem, load_problem, parse_problem

# All milestone train indices referenced in docs/design.md, gate.ps1, and c2_rotation_expansion.py.
MILESTONE_INDICES: tuple[int, ...] = (0, 4, 5, 9, 11, 115, 341, 435, 450, 536, 574, 667, 807)


def select_sample_30(train_dir: Path, total: int = 30) -> list[Path]:
    """Return a deterministic stratified subset of `total` train JSON files.

    Always includes every existing milestone index, then fills the remaining slots evenly
    across the remaining files sorted by `area_bound` so small, medium, and large `n`
    instances are evenly represented.
    """
    all_files = sorted(train_dir.glob("set_*.json"))
    if len(all_files) <= total:
        return all_files

    by_idx = {int(p.stem.split("_")[1]): p for p in all_files}
    chosen: list[Path] = [by_idx[i] for i in MILESTONE_INDICES if i in by_idx]
    chosen_set = set(chosen)

    remaining = [p for p in all_files if p not in chosen_set]
    scored = sorted(((load_problem(p).area_bound, p) for p in remaining), key=lambda x: x[0])
    need = max(0, total - len(chosen))
    if need > 0 and scored:
        step = len(scored) / need
        for k in range(need):
            pos = min(len(scored) - 1, int(round((k + 0.5) * step)))
            chosen.append(scored[pos][1])

    return sorted(chosen)


def _wavy_polygon(n_vertices: int, r_base: float, amp: float, waves: int) -> list[list[float]]:
    pts: list[list[float]] = []
    for k in range(n_vertices):
        ang = 2.0 * math.pi * k / n_vertices
        r = r_base + amp * math.sin(waves * ang)
        pts.append([round(r * math.cos(ang), 4), round(r * math.sin(ang), 4)])
    return pts


def _rect(w: float, h: float) -> list[list[float]]:
    return [[0.0, 0.0], [w, 0.0], [w, h], [0.0, h]]


def _l_shape(w: float, h: float, thick: float) -> list[list[float]]:
    return [[0, 0], [w, 0], [w, thick], [thick, thick], [thick, h], [0, h]]


def _u_shape(w: float, h: float, wall: float, base: float) -> list[list[float]]:
    return [
        [0, 0], [w, 0], [w, h], [w - wall, h],
        [w - wall, base], [wall, base], [wall, h], [0, h],
    ]


def _t_shape(top_w: float, stem_w: float, stem_h: float, bar_h: float) -> list[list[float]]:
    dx = (top_w - stem_w) / 2.0
    return [
        [dx, 0], [dx + stem_w, 0], [dx + stem_w, stem_h],
        [top_w, stem_h], [top_w, stem_h + bar_h],
        [0, stem_h + bar_h], [0, stem_h], [dx, stem_h],
    ]


def build_synthetic_circle_suite() -> list[tuple[str, Problem]]:
    """Build 10 deterministic synthetic problems covering circles, concavities, and edge cases."""
    raw_specs: list[tuple[str, dict]] = [
        ("syn_00_circles_small", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "C1", "quantity": 2, "radius": 120},
                {"id": "C2", "quantity": 3, "radius": 80},
                {"id": "C3", "quantity": 4, "radius": 40},
            ],
        }),
        ("syn_01_circles_large_strip", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "BIG", "quantity": 1, "radius": 450},
                {"id": "MED", "quantity": 2, "radius": 150},
            ],
        }),
        ("syn_02_statement_example", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "R1", "quantity": 2, "vertices": _rect(60, 80)},
                {"id": "C1", "quantity": 1, "radius": 50},
            ],
        }),
        ("syn_03_mixed_concave_L", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "L1", "quantity": 2, "vertices": _l_shape(320, 420, 110)},
                {"id": "C1", "quantity": 2, "radius": 95},
                {"id": "R1", "quantity": 2, "vertices": _rect(140, 90)},
            ],
        }),
        ("syn_04_mixed_U_notch", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "U1", "quantity": 2, "vertices": _u_shape(360, 300, 70, 80)},
                {"id": "S1", "quantity": 2, "vertices": _rect(160, 160)},
                {"id": "C1", "quantity": 2, "radius": 65},
            ],
        }),
        ("syn_05_mixed_T_and_circles", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "T1", "quantity": 2, "vertices": _t_shape(340, 100, 260, 90)},
                {"id": "TR", "quantity": 2, "vertices": [[0, 0], [260, 0], [90, 210]]},
                {"id": "C1", "quantity": 3, "radius": 70},
            ],
        }),
        ("syn_06_high_vertex_256", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "W256", "quantity": 2, "vertices": _wavy_polygon(256, 210.0, 35.0, 6)},
                {"id": "C1", "quantity": 2, "radius": 80},
            ],
        }),
        ("syn_07_collinear_vertices", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "COL", "quantity": 2, "vertices": [
                    [0, 0], [100, 0], [200, 0], [300, 0],
                    [300, 120], [300, 240], [150, 240], [0, 240], [0, 120],
                ]},
                {"id": "C1", "quantity": 2, "radius": 75},
            ],
        }),
        ("syn_08_tight_large_set", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "BIG_L", "quantity": 2, "vertices": _l_shape(950, 1100, 380)},
                {"id": "BIG_C", "quantity": 1, "radius": 420},
                {"id": "SMALL", "quantity": 3, "vertices": _rect(220, 180)},
            ],
        }),
        ("syn_09_impossible_width", {
            "L": 6000, "W": 1500,
            "pieces": [
                {"id": "TOO_WIDE", "quantity": 1, "vertices": _rect(1600, 1600)},
                {"id": "C1", "quantity": 1, "radius": 50},
            ],
        }),
    ]
    return [(name, parse_problem(spec)) for name, spec in raw_specs]
