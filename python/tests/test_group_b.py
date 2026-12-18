import math
import subprocess

import numpy as np
import pytest

from leastwa import check, parse_problem, place, solve
from leastwa.sparrow_io import EDGE_SHIFT, circle_polygon_vertices, crop_to_L, from_sparrow, to_sparrow


def test_circle_circumscribed_polygon_and_round_trip():
    r = 50.0
    sides = 48
    verts = np.array(circle_polygon_vertices(r, sides))
    assert verts.shape == (sides, 2)
    # Every vertex is outside or on the circle; edge midpoints are at distance r
    radii = np.hypot(verts[:, 0], verts[:, 1])
    assert np.all(radii > r)
    mids = 0.5 * (verts + np.roll(verts, -1, axis=0))
    np.testing.assert_allclose(np.hypot(mids[:, 0], mids[:, 1]), r, atol=1e-12)

    prob = parse_problem({
        "L": 1000,
        "W": 500,
        "pieces": [
            {"id": "C", "quantity": 1, "radius": 50},
            {"id": "R", "quantity": 1, "vertices": [[0, 0], [40, 0], [40, 20], [0, 20]]},
        ],
    })
    inst = to_sparrow(prob, 2, circle_sides=sides)
    assert inst["items"][0]["orientation"] == {"rotation": {"mode": "discrete", "angles": [0.0]}}
    assert len(inst["items"][0]["shape"]["data"]) == sides

    # Place 2 circles and 2 rectangles cleanly inside [0, 1000] x [0, 500]
    placed = [
        {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [100.0 + EDGE_SHIFT, 100.0 + EDGE_SHIFT]}},
        {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [300.0 + EDGE_SHIFT, 100.0 + EDGE_SHIFT]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [100.0 + EDGE_SHIFT, 250.0 + EDGE_SHIFT]}},
        {"item_id": 1, "transformation": {"rotation": 0.0, "translation": [200.0 + EDGE_SHIFT, 250.0 + EDGE_SHIFT]}},
    ]
    ext = {**inst, "solution": {"strip_width": 400.0 + 2 * EDGE_SHIFT, "layout": {"placed_items": placed}}}
    placements = from_sparrow(prob, ext)
    assert placements[0].center == pytest.approx((100.0, 100.0))
    rep = check(prob, placements)
    assert rep.valid and rep.n == 2


def test_crop_to_L_salvages_overlong_layout():
    prob = parse_problem({
        "L": 100,
        "W": 100,
        "pieces": [
            {"id": "S", "quantity": 2, "vertices": [[0, 0], [10, 0], [10, 10], [0, 10]]},
        ],
    })
    s = prob.pieces[0]
    # 4 valid pieces inside [0, 100], 1 piece sticking out at x=95..105
    placements = [
        place(s, 1, 0.0, 5.0, 5.0),
        place(s, 1, 0.0, 25.0, 5.0),
        place(s, 2, 0.0, 45.0, 5.0),
        place(s, 2, 0.0, 65.0, 5.0),
        place(s, 3, 0.0, 95.0, 5.0),
    ]
    assert not check(prob, placements).valid
    cropped = crop_to_L(prob, placements)
    rep = check(prob, cropped)
    assert rep.valid and rep.n == 2


def test_solve_rolls_back_when_higher_n_invalid(monkeypatch, tmp_path):
    prob = parse_problem({
        "L": 600,
        "W": 200,
        "pieces": [{"id": "A", "quantity": 1, "vertices": [[0, 0], [50, 0], [50, 50], [0, 50]]}],
    })

    def fake_run(inst, workdir, seconds, seed=1, exe=None, timeout=None):
        n_req = inst["items"][0]["demand"]
        if n_req <= 18:
            # Valid layout fitting within L=600 (3 rows x 6 cols of 50x50 with 2mm gap)
            items = []
            for k in range(n_req):
                col, row = divmod(k, 3)
                items.append({
                    "item_id": 0,
                    "transformation": {
                        "rotation": 0.0,
                        "translation": [col * 55.0 + EDGE_SHIFT, row * 55.0 + EDGE_SHIFT],
                    },
                })
            return {**inst, "solution": {"strip_width": 450.0 + 2 * EDGE_SHIFT, "layout": {"placed_items": items}}}
        # Higher n: overlapping/outside -> invalid even after crop
        items = [
            {"item_id": 0, "transformation": {"rotation": 0.0, "translation": [EDGE_SHIFT, EDGE_SHIFT]}}
            for _ in range(n_req)
        ]
        return {**inst, "solution": {"strip_width": 700.0 + 2 * EDGE_SHIFT, "layout": {"placed_items": items}}}

    monkeypatch.setattr("leastwa.solver.run_sparrow", fake_run)
    res = solve(prob, time_limit=30.0, workdir=tmp_path)
    assert res.valid
    assert res.n == 18
    assert check(prob, res.placements).n == 18


def test_solve_salvages_via_crop_and_handles_timeout(monkeypatch, tmp_path):
    prob = parse_problem({
        "L": 600,
        "W": 200,
        "pieces": [{"id": "A", "quantity": 1, "vertices": [[0, 0], [50, 0], [50, 50], [0, 50]]}],
    })
    calls = {"count": 0}

    def fake_run(inst, workdir, seconds, seed=1, exe=None, timeout=None):
        calls["count"] += 1
        n_req = inst["items"][0]["demand"]
        if calls["count"] == 1:
            # Probe 0: n_req items fit in 500mm
            items = []
            for k in range(n_req):
                col, row = divmod(k, 3)
                items.append({
                    "item_id": 0,
                    "transformation": {
                        "rotation": 0.0,
                        "translation": [col * 52.0 + EDGE_SHIFT, row * 55.0 + EDGE_SHIFT],
                    },
                })
            return {**inst, "solution": {"strip_width": 500.0 + 2 * EDGE_SHIFT, "layout": {"placed_items": items}}}
        if calls["count"] == 2:
            # Probe 1: n_req items, but last one is outside L=600; crop salvages n_req - 1
            items = []
            for k in range(n_req - 1):
                col, row = divmod(k, 3)
                items.append({
                    "item_id": 0,
                    "transformation": {
                        "rotation": 0.0,
                        "translation": [col * 52.0 + EDGE_SHIFT, row * 55.0 + EDGE_SHIFT],
                    },
                })
            items.append({
                "item_id": 0,
                "transformation": {"rotation": 0.0, "translation": [620.0 + EDGE_SHIFT, EDGE_SHIFT]},
            })
            return {**inst, "solution": {"strip_width": 670.0 + 2 * EDGE_SHIFT, "layout": {"placed_items": items}}}
        raise subprocess.TimeoutExpired(cmd="nesting-solver", timeout=seconds)

    monkeypatch.setattr("leastwa.solver.run_sparrow", fake_run)
    res = solve(prob, time_limit=30.0, workdir=tmp_path)
    assert res.valid
    assert res.n > 18
    assert check(prob, res.placements).n == res.n
