"""Unit tests for Plan D1 tighter upper bounds and standardized suites."""

from __future__ import annotations

from leastwa.cli import data_dir
from leastwa.pland.d1_tight_bounds import compute_bounds, min_feret_breadth
from leastwa.pland.datasets import build_synthetic_circle_suite, select_sample_30
from leastwa.problem import load_problem, parse_problem


def test_impossible_width_gives_zero_bound():
    prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [{"id": "WIDE", "quantity": 1, "vertices": [[0, 0], [1600, 0], [1600, 1600], [0, 1600]]}],
    })
    rep = compute_bounds(prob, file="wide", suite="unit")
    assert rep.ub_single_fit == 0
    assert rep.tight_bound == 0


def test_min_feret_breadth_rotated_rectangle():
    import math
    import numpy as np

    pts = np.array([[0.0, 0.0], [100.0, 0.0], [100.0, 30.0], [0.0, 30.0]])
    ang = math.radians(37.0)
    rot = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
    rotated = pts @ rot.T
    assert abs(min_feret_breadth(rotated) - 30.0) < 1e-9


def test_large_disk_strip_bound_is_strictly_tighter_than_area():
    # Circle r=450 (diameter 900 > W/2=750) cannot stack vertically in W=1500.
    prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [{"id": "BIG", "quantity": 1, "radius": 450}],
    })
    rep = compute_bounds(prob, file="big_circle", suite="unit")
    # Naive area bound = floor(9e6 / (pi*450^2)) = 14.
    # Exact staggered spacing: dy = 1501 - 901 = 600, dx = sqrt(901^2 - 600^2) = 672.16 -> 1 + floor(5100/dx) = 8.
    assert rep.ub_naive == 14
    assert rep.ub_disk_strip < rep.ub_naive
    assert rep.ub_disk_strip == 8
    assert rep.tight_bound == 8


def test_morph_closing_never_underestimates_narrow_notch():
    # U-shape with a tiny 0.4 mm slit (unreachable by any 0.5 mm inflated piece)
    prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [{
            "id": "SLIT", "quantity": 1,
            "vertices": [
                [0, 0], [100, 0], [100, 100], [50.2, 100],
                [50.2, 10], [49.8, 10], [49.8, 100], [0, 100],
            ],
        }],
    })
    rep = compute_bounds(prob, file="slit", suite="unit")
    assert rep.ub_morph_closing <= rep.ub_inflated
    assert rep.tight_bound <= rep.ub_naive


def test_synthetic_suite_has_10_valid_problems():
    suite = build_synthetic_circle_suite()
    assert len(suite) == 10
    names = [n for n, _ in suite]
    assert len(set(names)) == 10
    by_name = dict(suite)
    assert compute_bounds(by_name["syn_09_impossible_width"]).tight_bound == 0
    assert compute_bounds(by_name["syn_01_circles_large_strip"]).ub_disk_strip == 8


def test_milestones_never_underestimate_known_feasible_solutions():
    train = data_dir()
    if not train.exists():
        return
    # Known feasible n values from docs/design.md §5
    known = {0: 29, 4: 14, 5: 22, 9: 26, 11: 9}
    for idx, n_known in known.items():
        prob = load_problem(train / f"set_{idx:06d}.json")
        rep = compute_bounds(prob, file=f"set_{idx:06d}")
        assert rep.tight_bound >= n_known, f"set_{idx:06d}: tight={rep.tight_bound} < known={n_known}"
    sample30 = select_sample_30(train)
    assert len(sample30) == 30
    assert len(set(sample30)) == 30
