import json
import math

import numpy as np
import pytest

from leastwa import load_problem, load_solution, parse_problem, place, write_solution
from leastwa.problem import ProblemError
from leastwa.solution import dumps_solution
from leastwa.sparrow_io import from_sparrow, to_sparrow

PROB = {"L": 6000, "W": 1500, "pieces": [
    {"id": "A", "quantity": 2, "vertices": [[0, 0], [10, 0], [10, 5], [0, 5]]},
    {"id": "B", "quantity": 1, "vertices": [[0, 0], [4, 0], [0, 3]]}]}


def test_load_and_area(tmp_path):
    f = tmp_path / "p.json"
    f.write_text(json.dumps(PROB))
    p = load_problem(f)
    assert p.set_area == pytest.approx(2 * 50 + 6)
    assert p.pieces_per_set == 3
    assert p.area_bound == pytest.approx(9e6 / 106)


def test_circle_area():
    p = parse_problem({"L": 6000, "W": 1500, "pieces": [{"id": "c", "quantity": 3, "radius": 2}]})
    assert p.pieces[0].is_circle and p.set_area == pytest.approx(12 * math.pi)


@pytest.mark.parametrize("bad", [
    {"L": 6000, "W": 1500, "pieces": []},
    {"L": 6000, "W": 1500, "pieces": [{"id": "a", "quantity": 1}]},
    {"L": 6000, "W": 1500, "pieces": [{"id": "a", "quantity": 1, "radius": 1,
                                        "vertices": [[0, 0], [1, 0], [0, 1]]}]},
    {"L": 6000, "W": 1500, "pieces": [{"id": "a", "quantity": 0, "radius": 1}]},
    {"L": 6000, "W": 1500, "pieces": [{"id": "a", "quantity": 1, "vertices": [[0, 0], [1, 0]]}]},
    {"L": 6000, "W": 1500, "pieces": [{"id": "a", "quantity": 1, "radius": 1},
                                       {"id": "a", "quantity": 1, "radius": 2}]},
])
def test_invalid_problems(bad):
    with pytest.raises(ProblemError):
        parse_problem(bad)


def test_place_matches_statement_example():
    # second R1 in the statement: rotate 90 deg about its centroid (30, 40), centroid to (140, 30)
    r1 = parse_problem({"L": 6000, "W": 1500, "pieces": [
        {"id": "R1", "quantity": 2, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]}]}).pieces[0]
    th = math.pi / 2
    c, s = math.cos(th), math.sin(th)
    tx, ty = 140 - (c * 30 - s * 40), 30 - (s * 30 + c * 40)
    p = place(r1, 1, th, tx, ty)
    np.testing.assert_allclose(p.vertices, [[180, 0], [180, 60], [100, 60], [100, 0]], atol=1e-12)


def test_write_precision_and_order(tmp_path):
    a = parse_problem(PROB).pieces[0]
    p = place(a, 7, 0.3, 1.0 / 3.0, -0.0)
    text = dumps_solution([p])
    first = text.split("[[", 1)[1].split(",", 1)[0]
    assert len(first.split(".")[1]) >= 9
    write_solution([p], tmp_path / "s.json")
    d = load_solution(tmp_path / "s.json")["placements"][0]
    assert d["set_id"] == 7 and d["piece_id"] == "A"
    np.testing.assert_allclose(d["vertices"], p.vertices, atol=1e-9)
    assert "-0.0000000000" not in text


def test_sparrow_round_trip():
    prob = parse_problem(PROB)
    inst = to_sparrow(prob, 3)
    assert [it["demand"] for it in inst["items"]] == [6, 3]
    assert inst["min_item_separation"] == 1.01 and inst["strip_height"] == 1500.0
    # fake sparrow output: 7 copies of A (one too many for 3 sets... uses 6), 2 of B -> 2 sets
    items = [{"item_id": 0, "transformation": {"rotation": 90.0, "translation": [20.0 * k, 100.0]}}
             for k in range(7)]
    items += [{"item_id": 1, "transformation": {"rotation": 0.0, "translation": [500.0 + 10 * k, 0.0]}}
              for k in range(2)]
    out = from_sparrow(prob, {"solution": {"strip_width": 600.0, "layout": {"placed_items": items}}})
    assert sorted({p.set_id for p in out}) == [1, 2]
    assert len(out) == 6
    np.testing.assert_allclose(out[0].vertices[1], [0.0, 110.0], atol=1e-12)  # (10,0) rotated 90
