"""Unit tests for Plan D3 Interlocking Periodic Block Tiling, circle bridge, and runner."""

from __future__ import annotations

import time

from leastwa.checker import check
from leastwa.pland.d3_periodic_tiling import (
    min_interlock_shift,
    normalize_block_left,
    rotate_block_180,
    tile_interlocking,
)
from leastwa.pland.runner import evaluate_one, write_benchmark_outputs
from leastwa.pland.sparrow_bridge import (
    circumscribed_circle_polygon,
    crop_to_L,
    to_sparrow_extended,
)
from leastwa.problem import parse_problem
from leastwa.solution import Placement, place


def test_circumscribed_circle_polygon_contains_exact_circle():
    import math
    import numpy as np

    r = 50.0
    pts = np.asarray(circumscribed_circle_polygon(r))
    # Distance from origin to midpoint of each edge must be >= r (circumscribed, not inscribed)
    mids = 0.5 * (pts + np.roll(pts, -1, axis=0))
    edge_dists = np.hypot(mids[:, 0], mids[:, 1])
    assert edge_dists.min() >= r - 1e-9
    # Vertex radius must be close to r (no accidental +0.505 double inflation)
    vert_dists = np.hypot(pts[:, 0], pts[:, 1])
    assert vert_dists.max() < r + 0.25


def test_to_sparrow_extended_locks_circle_rotation():
    prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [
            {"id": "R1", "quantity": 1, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
            {"id": "C1", "quantity": 2, "radius": 50},
        ],
    })
    inst = to_sparrow_extended(prob, n=3)
    assert inst["items"][0]["orientation"]["rotation"] == {"mode": "continuous"}
    assert inst["items"][1]["orientation"]["rotation"] == {"mode": "discrete", "angles": [0]}
    assert inst["items"][1]["demand"] == 6


def test_crop_to_L_recovers_valid_sets():
    prob = parse_problem({
        "L": 200, "W": 100,
        "pieces": [{"id": "S", "quantity": 1, "vertices": [[0, 0], [50, 0], [50, 50], [0, 50]]}],
    })
    # 3 pieces: 2 fit inside L=200, 1 overflows past 200
    pls = [
        place(prob.pieces[0], 1, 0.0, 0.0, 0.0),
        place(prob.pieces[0], 2, 0.0, 60.0, 0.0),
        place(prob.pieces[0], 3, 0.0, 180.0, 0.0),  # max_x = 230 > 200
    ]
    cropped = crop_to_L(prob, pls)
    rep = check(prob, cropped)
    assert rep.valid and rep.n == 2


def test_interlocking_180_tiling_beats_rectangular_tiling_and_passes_checker():
    # Asymmetric L-shape: 180-deg alternating blocks interlock tightly along x!
    l_verts = [[0, 0], [300, 0], [300, 80], [80, 80], [80, 300], [0, 300]]
    prob = parse_problem({
        "L": 1000, "W": 350,
        "pieces": [{"id": "L", "quantity": 1, "vertices": l_verts}],
    })
    blk = [place(prob.pieces[0], 1, 0.0, 0.0, 0.0)]
    norm, length = normalize_block_left(prob, blk)
    blk180 = rotate_block_180(prob, norm, length)

    dx_rot = min_interlock_shift(prob, norm, blk180)
    assert dx_rot < length - 150.0  # deeply interlocked!

    tiled, _ = tile_interlocking(prob, norm, blk180, k_sets=1)
    rep = check(prob, tiled)
    assert rep.valid
    # Naive rectangular tiling fits floor(1000/301)=3; interlocking 180-deg fits 4 (pair period ~382mm)!
    assert rep.n > 3
    assert rep.n == 4


def test_interlocking_tiling_supports_circles():
    prob = parse_problem({
        "L": 500, "W": 150,
        "pieces": [{"id": "C", "quantity": 1, "radius": 50}],
    })
    blk = [Placement(1, "C", center=(50.0, 50.0))]
    norm, length = normalize_block_left(prob, blk)
    blk180 = rotate_block_180(prob, norm, length)
    tiled, _ = tile_interlocking(prob, norm, blk180, k_sets=1)
    rep = check(prob, tiled)
    assert rep.valid and rep.n >= 4


def test_runner_outputs_csv_and_markdown(tmp_path):
    prob = parse_problem({
        "L": 200, "W": 100,
        "pieces": [{"id": "S", "quantity": 1, "vertices": [[0, 0], [40, 0], [40, 40], [0, 40]]}],
    })
    dummy = lambda p, _b, _s: ([place(p.pieces[0], 1, 0.0, 0.0, 0.0)], "dummy")
    row = evaluate_one("dummy", dummy, "toy", prob, budget_s=5.0, seed=1, suite="unit")
    assert row.valid and row.n == 1
    out_csv, out_md = tmp_path / "out.csv", tmp_path / "out.md"
    write_benchmark_outputs([row], out_csv, out_md, "Unit Test")
    assert out_csv.exists() and out_md.exists()
    assert "dummy" in out_md.read_text(encoding="utf-8")


def test_tile_interlocking_y_disjoint_rot180_no_hang():
    # Regression: when a block sits at low y, its 180-deg flip is y-disjoint (dx_ab == 0).
    # Tiling must still advance monotonically along x without hanging or overlapping.
    prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [
            {"id": "R1", "quantity": 2, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
            {"id": "C1", "quantity": 1, "radius": 50},
        ],
    })
    blk = [
        place(prob.pieces[0], 1, 0.0, 0.0, 0.0),
        place(prob.pieces[0], 1, 0.0, 0.0, 90.0),
        Placement(1, "C1", center=(50.0, 230.0)),
    ]
    norm, length = normalize_block_left(prob, blk)
    blk180 = rotate_block_180(prob, norm, length)
    assert min_interlock_shift(prob, norm, blk180) == 0.0

    t0 = time.perf_counter()
    tiled, _ = tile_interlocking(prob, norm, blk180, k_sets=1)
    elapsed = time.perf_counter() - t0
    rep = check(prob, tiled)
    assert elapsed < 2.0
    assert rep.valid and rep.n >= 20
