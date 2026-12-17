import json
import math

import numpy as np
import pytest

from leastwa import load_problem, load_solution, parse_problem, place, write_solution
from leastwa.problem import ProblemError
from leastwa.solution import dumps_solution
from leastwa.sparrow_io import EDGE_SHIFT, from_sparrow, to_sparrow, used_length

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
    assert inst["min_item_separation"] == 1.01
    assert inst["strip_height"] == pytest.approx(1500.0 + 2 * EDGE_SHIFT)
    # fake sparrow output: 7 copies of A (one too many for 3 sets... uses 6), 2 of B -> 2 sets
    items = [{"item_id": 0, "transformation": {"rotation": 90.0, "translation": [20.0 * k, 100.0]}}
             for k in range(7)]
    items += [{"item_id": 1, "transformation": {"rotation": 0.0, "translation": [500.0 + 10 * k, 0.0]}}
              for k in range(2)]
    # real ExtSPOutput layout: instance fields flattened next to "solution"
    ext = {**inst, "solution": {"strip_width": 600.0, "layout": {"placed_items": items}}}
    out = from_sparrow(prob, ext)
    assert sorted({p.set_id for p in out}) == [1, 2]
    assert len(out) == 6
    # (10, 0) rotated 90 deg -> (0, 10), plus (0, 100), minus the edge shift
    np.testing.assert_allclose(out[0].vertices[1], [-EDGE_SHIFT, 110.0 - EDGE_SHIFT], atol=1e-12)
    assert used_length(prob, ext) == pytest.approx(600.0 - 2 * EDGE_SHIFT)
    # an instance built with strip_height = W (old runs) is not shifted
    ext["strip_height"] = 1500.0
    np.testing.assert_allclose(from_sparrow(prob, ext)[0].vertices[1], [0.0, 110.0], atol=1e-12)


def test_limit_violations_warn_but_parse():
    many = [[math.cos(t), math.sin(t)] for t in np.linspace(0, 2 * math.pi, 300, endpoint=False)]
    d = {"L": 6000, "W": 1500, "pieces": [
        {"id": "c1", "quantity": 1, "radius": 0.5},
        {"id": "c2", "quantity": 1, "radius": 2.5},
        {"id": "p", "quantity": 1, "vertices": many}]}
    p = parse_problem(d)
    assert len(p.warnings) == 3
    with pytest.raises(ProblemError):
        parse_problem(d, strict=True)
    assert parse_problem(PROB, strict=True).warnings == []


def test_non_finite_coordinates_are_not_written():
    a = parse_problem(PROB).pieces[0]
    p = place(a, 1, 0.0, float("nan"), 0.0)
    with pytest.raises(ValueError):
        dumps_solution([p])


@pytest.mark.parametrize("rotation", [
    {"mode": "continuous"},
    {"mode": "discrete", "angles": [0, 90, 180, 270]},
    {"mode": "discrete", "angles": [0, 45, 90, 135, 180, 225, 270, 315]},
    {"mode": "discrete", "angles": [
        0, 22.5, 45, 67.5, 90, 112.5, 135, 157.5,
        180, 202.5, 225, 247.5, 270, 292.5, 315, 337.5
    ]},
    {"mode": "stepped", "step": 90},
])
def test_sparrow_rotation_modes(rotation):
    prob = parse_problem(PROB)
    inst = to_sparrow(prob, 2, rotation=rotation)

    assert len(inst["items"]) == 2
    for item in inst["items"]:
        assert item["orientation"]["rotation"] == rotation


def test_sparrow_rotation_defaults_to_continuous():
    prob = parse_problem(PROB)
    inst = to_sparrow(prob, 2)

    for item in inst["items"]:
        assert item["orientation"]["rotation"] == {"mode": "continuous"}

def test_sparrow_rotation_config_is_independent_per_item():
    prob = parse_problem(PROB)
    rotation = {"mode": "discrete", "angles": [0, 90, 180, 270]}

    inst = to_sparrow(prob, 2, rotation=rotation)

    inst["items"][0]["orientation"]["rotation"]["angles"].append(45)

    assert inst["items"][1]["orientation"]["rotation"]["angles"] == [
        0, 90, 180, 270
    ]
    assert rotation["angles"] == [0, 90, 180, 270]
