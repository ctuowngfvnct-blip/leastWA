"""Unit and integration tests for Plan D5 Hybrid Portfolio and compaction."""

from __future__ import annotations

import time

import pytest

import leastwa.pland.d5_compaction as d5_comp
import leastwa.pland.d5_hybrid_portfolio as d5_hp
from leastwa.checker import check
from leastwa.pland.d5_compaction import compact_layout_left
from leastwa.pland.d5_hybrid_portfolio import solve_d5_hybrid_portfolio
from leastwa.pland.runner import evaluate_one
from leastwa.problem import parse_problem
from leastwa.solution import place
from leastwa.sparrow_io import EDGE_SHIFT


def _ext_output(prob, xs: list[float], y: float = 0.0) -> dict:
    shift = EDGE_SHIFT
    items = [
        {
            "item_id": 0,
            "transformation": {"rotation": 0.0, "translation": [x + shift, y + shift]},
        }
        for x in xs
    ]
    strip_w = (max(xs) + 50.0 if xs else 0.0) + 2.0 * shift
    return {
        "strip_height": float(prob.W) + 2.0 * shift,
        "solution": {"strip_width": strip_w, "layout": {"placed_items": items}},
    }


def test_d5_zero_bound_short_circuit(monkeypatch):
    prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [{"id": "WIDE", "quantity": 1, "vertices": [[0, 0], [1600, 0], [1600, 1600], [0, 1600]]}],
    })
    boom = lambda *_a, **_kw: pytest.fail("Sparrow/D3 must not run when tight_bound == 0")
    monkeypatch.setattr(d5_hp, "solve_d3_periodic_tiling", boom)
    monkeypatch.setattr(d5_hp, "run_sparrow_controlled", boom)
    pls, note = solve_d5_hybrid_portfolio(prob, budget_s=12.0, seed=1)
    assert pls == [] and note == "tight_bound=0"


def test_compact_layout_left_respects_obstacles_and_reduces_span():
    prob = parse_problem({
        "L": 400, "W": 200,
        "pieces": [{"id": "S", "quantity": 1, "vertices": [[0, 0], [40, 0], [40, 40], [0, 40]]}],
    })
    pls = [
        place(prob.pieces[0], 1, 0.0, 0.0, 50.0),
        place(prob.pieces[0], 2, 0.0, 150.0, 50.0),   # blocked by set 1 in y=[50,90]
        place(prob.pieces[0], 3, 0.0, 300.0, 140.0),  # y-disjoint: free to reach x=0
    ]
    compacted = compact_layout_left(prob, pls)
    rep = check(prob, compacted)
    assert rep.valid and rep.n == 3
    by_sid = {p.set_id: p.vertices[:, 0].min() for p in compacted}
    assert by_sid[2] >= 41.0  # never tunnels left through set 1 (ERR-001 guard)
    assert by_sid[3] < 5.0    # y-disjoint piece compacts to left edge
    assert max(p.vertices[:, 0].max() for p in compacted) < 90.0


def test_d5_phase3_compaction_and_tail_squeeze_recovers_set(monkeypatch):
    prob = parse_problem({
        "L": 220, "W": 100,
        "pieces": [{"id": "S", "quantity": 1, "vertices": [[0, 0], [50, 0], [50, 50], [0, 50]]}],
    })
    slack_d3 = [
        place(prob.pieces[0], 1, 0.0, 0.0, 20.0),
        place(prob.pieces[0], 2, 0.0, 140.0, 20.0),  # used_x=190, tail=30 < 50
    ]
    monkeypatch.setattr(d5_hp, "solve_d3_periodic_tiling", lambda *_a, **_kw: (slack_d3, "k=2(mock)"))

    def fake_sparrow(inst, _wd, _secs, **_kw):
        demand = inst["items"][0]["demand"]
        if demand == 1:
            return _ext_output(prob, [0.0], y=20.0)
        return _ext_output(prob, [0.0, 140.0, 210.0], y=20.0)  # 3rd overflows L=220 -> crop keeps 2

    monkeypatch.setattr(d5_hp, "run_sparrow_controlled", fake_sparrow)
    monkeypatch.setattr(d5_comp, "run_sparrow_controlled", fake_sparrow)
    pls, _ = solve_d5_hybrid_portfolio(prob, budget_s=15.0, seed=1)
    rep = check(prob, pls)
    assert rep.valid and rep.n == 3


def test_d5_hard_cap_clamps_sparrow_seconds_and_timeout(monkeypatch):
    prob = parse_problem({
        "L": 300, "W": 100,
        "pieces": [{"id": "S", "quantity": 1, "vertices": [[0, 0], [50, 0], [50, 50], [0, 50]]}],
    })
    one_set = [place(prob.pieces[0], 1, 0.0, 0.0, 0.0)]
    monkeypatch.setattr(d5_hp, "solve_d3_periodic_tiling", lambda *_a, **_kw: (one_set, "k=1(mock)"))
    recorded: list[tuple[int, float | None]] = []

    def spy_sparrow(_inst, _wd, secs, timeout=None, **_kw):
        recorded.append((secs, timeout))
        return _ext_output(prob, [0.0], y=0.0)

    monkeypatch.setattr(d5_hp, "run_sparrow_controlled", spy_sparrow)
    monkeypatch.setattr(d5_comp, "run_sparrow_controlled", spy_sparrow)
    pls, _ = solve_d5_hybrid_portfolio(prob, budget_s=130.0, seed=1)
    assert check(prob, pls).valid
    assert recorded
    assert all(1 <= s <= 110 for s, _ in recorded)
    assert all(t is not None and t < 112.0 for _, t in recorded)


def test_d5_end_to_end_small_polygon_circle_and_solver_contract():
    prob = parse_problem({
        "L": 1000, "W": 500,
        "pieces": [
            {"id": "R1", "quantity": 1, "vertices": [[0, 0], [120, 0], [120, 80], [0, 80]]},
            {"id": "C1", "quantity": 1, "radius": 50},
        ],
    })
    row = evaluate_one("d5_hybrid", solve_d5_hybrid_portfolio, "toy_d5", prob, budget_s=8.0, seed=1, suite="unit")
    assert row.valid and row.n >= 1
    assert row.wall_s < 15.0


def test_compact_layout_left_respects_deadline():
    prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [{"id": "S", "quantity": 1, "vertices": [[0, 0], [20, 0], [20, 20], [0, 20]]}],
    })
    pls = [place(prob.pieces[0], k + 1, 0.0, 100.0 * k + 50.0, 30.0 * (k % 20)) for k in range(50)]
    t0 = time.perf_counter()
    compacted = compact_layout_left(prob, pls, deadline=t0 + 0.05)
    elapsed = time.perf_counter() - t0
    rep = check(prob, compacted)
    assert elapsed < 0.5
    assert rep.valid and rep.n == 50
