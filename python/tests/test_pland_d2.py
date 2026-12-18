"""Black-box acceptance tests for Plan D2 BLF + NFP solver."""

from __future__ import annotations

import time

from leastwa.checker import check
from leastwa.pland.d2_blf_nfp import solve_d2_blf_nfp
from leastwa.pland.datasets import build_synthetic_circle_suite
from leastwa.pland.runner import evaluate_one
from leastwa.problem import parse_problem


def test_d2_concave_u_pocket_hole_preserved():
    u_shape = [
        [0, 0], [360, 0], [360, 300], [300, 300],
        [300, 60], [60, 60], [60, 300], [0, 300],
    ]
    prob = parse_problem({
        "L": 400, "W": 320,
        "pieces": [
            {"id": "U", "quantity": 1, "vertices": u_shape},
            {"id": "SQ", "quantity": 1, "vertices": [[0, 0], [120, 0], [120, 120], [0, 120]]},
        ],
    })
    pls, _ = solve_d2_blf_nfp(prob, budget_s=4.0, seed=1)
    rep = check(prob, pls)
    assert rep.valid and rep.n == 1


def test_d2_circle_no_double_inflation_and_zero_edge_ifp():
    prob = parse_problem({
        "L": 202.0, "W": 100.6,
        "pieces": [{"id": "C", "quantity": 1, "radius": 50}],
    })
    pls, _ = solve_d2_blf_nfp(prob, budget_s=4.0, seed=1)
    rep = check(prob, pls)
    assert rep.valid and rep.n == 2
    assert rep.min_gap is not None and rep.min_gap >= 1.0 - 1e-6


def test_d2_impossible_width_short_circuit():
    suite = dict(build_synthetic_circle_suite())
    pls, note = solve_d2_blf_nfp(suite["syn_09_impossible_width"], budget_s=5.0, seed=1)
    assert pls == [] and note == "tight_bound=0"


def test_d2_end_to_end_polygon_and_circle():
    prob = parse_problem({
        "L": 600, "W": 220,
        "pieces": [
            {"id": "R1", "quantity": 1, "vertices": [[0, 0], [100, 0], [100, 80], [0, 80]]},
            {"id": "C1", "quantity": 1, "radius": 45},
        ],
    })
    t0 = time.perf_counter()
    pls, _ = solve_d2_blf_nfp(prob, budget_s=5.0, seed=1)
    elapsed = time.perf_counter() - t0
    rep = check(prob, pls)
    assert elapsed < 8.0
    assert rep.valid and rep.n >= 2
    assert rep.min_gap is None or rep.min_gap >= 1.0 - 1e-6


def test_d2_complete_set_atomicity_and_solver_contract():
    prob = parse_problem({
        "L": 260, "W": 120,
        "pieces": [
            {"id": "R1", "quantity": 1, "vertices": [[0, 0], [110, 0], [110, 100], [0, 100]]},
            {"id": "R2", "quantity": 1, "vertices": [[0, 0], [80, 0], [80, 50], [0, 50]]},
        ],
    })
    row = evaluate_one("d2_blf_nfp", solve_d2_blf_nfp, "atomicity", prob, budget_s=4.0, seed=1, suite="unit")
    assert row.valid and row.n >= 1
    assert row.errors == ""


def test_d2_circle_fits_concave_u_pocket_without_over_inflation():
    u_shape = [
        [0, 0], [300, 0], [300, 260], [250, 260],
        [250, 50], [50, 50], [50, 260], [0, 260],
    ]
    prob = parse_problem({
        "L": 305, "W": 262,
        "pieces": [
            {"id": "U", "quantity": 1, "vertices": u_shape},
            {"id": "C", "quantity": 1, "radius": 97.0},
        ],
    })
    pls, _ = solve_d2_blf_nfp(prob, budget_s=4.0, seed=1)
    rep = check(prob, pls)
    assert rep.valid and rep.n == 1
