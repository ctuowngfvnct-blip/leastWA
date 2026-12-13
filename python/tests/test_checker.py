import json
import math

import numpy as np
import pytest

from leastwa import check, load_solution, parse_problem, place, write_solution
from leastwa.solution import Placement

# Example from the problem statement: two 60x80 rectangles and one r=50 circle.
EXAMPLE = {"L": 6000, "W": 1500, "pieces": [
    {"id": "R1", "quantity": 2, "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
    {"id": "C1", "quantity": 1, "radius": 50}]}
SET1 = [
    {"set_id": 1, "piece_id": "R1", "vertices": [[0, 0], [60, 0], [60, 80], [0, 80]]},
    {"set_id": 1, "piece_id": "R1", "vertices": [[180, 0], [180, 60], [100, 60], [100, 0]]},
    {"set_id": 1, "piece_id": "C1", "center": [260, 50]},
]


def shifted(pl, dx, sid):
    out = []
    for p in pl:
        q = {"set_id": sid, "piece_id": p["piece_id"]}
        if "center" in p:
            q["center"] = [p["center"][0] + dx, p["center"][1]]
        else:
            q["vertices"] = [[x + dx, y] for x, y in p["vertices"]]
        out.append(q)
    return out


@pytest.fixture
def ex():
    return parse_problem(EXAMPLE)


def sol(*placements):
    return {"placements": [p for group in placements for p in group]}


def types(rep):
    return {e["type"] for e in rep.errors}


def test_statement_example_n1(ex):
    rep = check(ex, sol(SET1))
    assert rep.valid and rep.n == 1
    assert rep.WA == pytest.approx(6000 * 1500 - (2 * 4800 + math.pi * 2500))
    assert rep.min_gap is None  # closest pair is 30 mm apart, beyond gap + REPORT_MARGIN


def test_statement_example_n2(ex):
    rep = check(ex, sol(SET1, shifted(SET1, 400, 2)))
    assert rep.valid and rep.n == 2


def test_empty_is_valid(ex):
    rep = check(ex, {"placements": []})
    assert rep.valid and rep.n == 0 and rep.WA == 6000 * 1500


# --- gap -------------------------------------------------------------------
SQ = {"L": 6000, "W": 1500, "pieces": [
    {"id": "S", "quantity": 2, "vertices": [[0, 0], [10, 0], [10, 10], [0, 10]]}]}


def two_squares(dx):
    return {"placements": [
        {"set_id": 1, "piece_id": "S", "vertices": [[0, 0], [10, 0], [10, 10], [0, 10]]},
        {"set_id": 1, "piece_id": "S",
         "vertices": [[dx, 0], [dx + 10, 0], [dx + 10, 10], [dx, 10]]}]}


def test_gap_exactly_1mm_is_valid():
    rep = check(parse_problem(SQ), two_squares(11.0))
    assert rep.valid and rep.min_gap == pytest.approx(1.0)


def test_gap_below_1mm_is_violation():
    rep = check(parse_problem(SQ), two_squares(10.999))
    assert not rep.valid and rep.n == 0 and types(rep) == {"gap"}


def test_gap_within_eps_is_valid():
    rep = check(parse_problem(SQ), two_squares(11.0 - 5e-7))
    assert rep.valid


@pytest.mark.parametrize("dx", [10.0, 5.0, 0.0, 2.0])  # touching, overlapping, identical
def test_touching_or_overlapping(dx):
    rep = check(parse_problem(SQ), two_squares(dx))
    assert "gap" in types(rep)


def test_piece_inside_another_is_violation():
    prob = parse_problem({"L": 6000, "W": 1500, "pieces": [
        {"id": "big", "quantity": 1, "vertices": [[0, 0], [100, 0], [100, 100], [0, 100]]},
        {"id": "small", "quantity": 1, "vertices": [[0, 0], [10, 0], [10, 10], [0, 10]]}]})
    rep = check(prob, {"placements": [
        {"set_id": 1, "piece_id": "big", "vertices": [[0, 0], [100, 0], [100, 100], [0, 100]]},
        {"set_id": 1, "piece_id": "small", "vertices": [[40, 40], [50, 40], [50, 50], [40, 50]]}]})
    assert types(rep) == {"gap"}


def test_piece_in_concavity_with_gap_is_valid():
    # U shape, small square inside the notch with 1 mm on each side
    prob = parse_problem({"L": 6000, "W": 1500, "pieces": [
        {"id": "U", "quantity": 1,
         "vertices": [[0, 0], [30, 0], [30, 30], [20, 30], [20, 10], [10, 10], [10, 30], [0, 30]]},
        {"id": "s", "quantity": 1, "vertices": [[0, 0], [8, 0], [8, 8], [0, 8]]}]})
    rep = check(prob, {"placements": [
        {"set_id": 1, "piece_id": "U",
         "vertices": [[0, 0], [30, 0], [30, 30], [20, 30], [20, 10], [10, 10], [10, 30], [0, 30]]},
        {"set_id": 1, "piece_id": "s", "vertices": [[11, 11], [19, 11], [19, 19], [11, 19]]}]})
    assert rep.valid and rep.min_gap == pytest.approx(1.0)


# --- circles ---------------------------------------------------------------
CIRC = {"L": 6000, "W": 1500, "pieces": [
    {"id": "C", "quantity": 2, "radius": 10},
    {"id": "S", "quantity": 1, "vertices": [[0, 0], [10, 0], [10, 10], [0, 10]]}]}


def circ_sol(c1, c2, sq_dx):
    return {"placements": [
        {"set_id": 1, "piece_id": "C", "center": c1},
        {"set_id": 1, "piece_id": "C", "center": c2},
        {"set_id": 1, "piece_id": "S",
         "vertices": [[sq_dx, 0], [sq_dx + 10, 0], [sq_dx + 10, 10], [sq_dx, 10]]}]}


def test_circles_valid():
    rep = check(parse_problem(CIRC), circ_sol([10, 10], [31, 10], 42))
    assert rep.valid and rep.min_gap == pytest.approx(1.0)


def test_circle_circle_violation():
    rep = check(parse_problem(CIRC), circ_sol([10, 10], [30.5, 10], 100))
    assert types(rep) == {"gap"}


def test_circle_polygon_violation():
    rep = check(parse_problem(CIRC), circ_sol([10, 10], [100, 10], 20.5))
    assert types(rep) == {"gap"}


def test_circle_outside_sheet():
    rep = check(parse_problem(CIRC), circ_sol([9.5, 10], [100, 10], 200))
    assert types(rep) == {"outside_sheet"}


# --- rigid copy, sets, sheet -----------------------------------------------
LSHAPE = [[0, 0], [30, 0], [30, 10], [10, 10], [10, 40], [0, 40]]
LPROB = {"L": 6000, "W": 1500, "pieces": [{"id": "L", "quantity": 1, "vertices": LSHAPE}]}


def test_arbitrary_rotation_rounded_output_is_rigid(tmp_path):
    prob = parse_problem(LPROB)
    p = place(prob.pieces[0], 1, 0.123456789, 500.25, 700.125)
    write_solution([p], tmp_path / "s.json")
    rep = check(prob, load_solution(tmp_path / "s.json"))
    assert rep.valid and rep.max_fit_deviation < 1e-9


def test_mirrored_piece_is_rejected():
    mirrored = [[100 - x, y + 100] for x, y in LSHAPE]  # reflect over a vertical axis
    rep = check(parse_problem(LPROB), {"placements": [
        {"set_id": 1, "piece_id": "L", "vertices": mirrored}]})
    assert "not_rigid" in types(rep)


def test_scaled_piece_is_rejected():
    scaled = [[x * 1.001 + 100, y * 1.001 + 100] for x, y in LSHAPE]
    assert "not_rigid" in types(check(parse_problem(LPROB), {"placements": [
        {"set_id": 1, "piece_id": "L", "vertices": scaled}]}))


def test_reordered_vertices_are_rejected():
    rolled = [[x + 100, y + 100] for x, y in LSHAPE[1:] + LSHAPE[:1]]
    assert "not_rigid" in types(check(parse_problem(LPROB), {"placements": [
        {"set_id": 1, "piece_id": "L", "vertices": rolled}]}))


def test_missing_vertex():
    rep = check(parse_problem(LPROB), {"placements": [
        {"set_id": 1, "piece_id": "L", "vertices": LSHAPE[:-1]}]})
    assert types(rep) == {"vertex_count"} and rep.n == 0


def test_outside_sheet_and_edge_touch():
    prob = parse_problem(SQ)
    edge = two_squares(11)  # touching the top-right corner is allowed
    edge["placements"][1]["vertices"] = [[5990, 1490], [6000, 1490], [6000, 1500], [5990, 1500]]
    assert check(prob, edge).valid
    edge["placements"][1]["vertices"] = [[5991, 0], [6001, 0], [6001, 10], [5991, 10]]
    assert types(check(prob, edge)) == {"outside_sheet"}


def test_incomplete_set_and_n_after_removal(ex):
    s2 = shifted(SET1, 400, 2)[:-1]  # set 2 without its circle
    rep = check(ex, sol(SET1, s2))
    assert types(rep) == {"incomplete_set"}
    assert rep.n == 0 and rep.n_after_removal == 1 and rep.n_submitted == 2


def test_unknown_piece_and_bad_format(ex):
    rep = check(ex, sol(SET1, [{"set_id": 1, "piece_id": "nope", "center": [0, 0]},
                               {"set_id": "x", "piece_id": "C1", "center": [0, 0]},
                               {"set_id": 3, "piece_id": "C1"}]))
    assert {"unknown_piece", "format"} <= types(rep)


def test_placement_objects_accepted(ex):
    pl = [Placement(1, "R1", vertices=np.array(SET1[0]["vertices"], float)),
          Placement(1, "R1", vertices=np.array(SET1[1]["vertices"], float)),
          Placement(1, "C1", center=(260.0, 50.0))]
    assert check(ex, pl).valid


@pytest.mark.parametrize("bad", [{"foo": 1}, {"placements": 3}, None, "x"])
def test_bad_solution_shape_is_invalid_not_exception(ex, bad):
    rep = check(ex, bad)
    assert not rep.valid and rep.n == 0 and types(rep) == {"format"}


def test_large_circle_with_many_pieces_is_fast():
    prob = parse_problem({"L": 6000, "W": 1500, "pieces": [
        {"id": "C", "quantity": 1, "radius": 700},
        {"id": "s", "quantity": 800, "vertices": [[0, 0], [5, 0], [5, 5], [0, 5]]}]})
    pl = [{"set_id": 1, "piece_id": "C", "center": [3000, 750]}]
    for i in range(40):
        for j in range(20):
            x, y = 10 + i * 7, 10 + j * 7
            pl.append({"set_id": 1, "piece_id": "s",
                       "vertices": [[x, y], [x + 5, y], [x + 5, y + 5], [x, y + 5]]})
    # one small square tucked 0.5 mm from the circle: must still be found
    x = 3000 + 700 + 0.5
    pl[-1]["vertices"] = [[x, 745], [x + 5, 745], [x + 5, 750], [x, 750]]
    rep = check(prob, {"placements": pl})
    assert types(rep) == {"gap"} and len(rep.errors) == 1
    assert rep.timings["gap_s"] < 0.3
