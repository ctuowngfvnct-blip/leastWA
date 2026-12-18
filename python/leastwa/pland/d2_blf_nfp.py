"""Plan D2: Classical Bottom-Left-Fill (BLF) + Minkowski NFP solver."""

from __future__ import annotations

import csv
import math
import random
import statistics
import time
from pathlib import Path

import shapely
import shapely.affinity
from shapely.errors import GEOSException

from ..checker import check
from ..problem import Piece, Problem
from ..solution import Placement, place
from .d1_tight_bounds import compute_bounds
from .d2_nfp_geom import (
    NfpCache,
    OrientedShape,
    PlacedState,
    build_oriented_shape,
    extract_ring_vertices,
    sheet_ifp_bounds,
)

ANGLES_COARSE = (0.0, 90.0, 180.0, 270.0)
ANGLES_FINE = (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0)
NUDGE_OFFSETS = ((0.01, 0.0), (0.0, 0.01), (0.01, 0.01), (-0.01, 0.01), (0.02, 0.0), (0.0, 0.02))


def _build_shape_bank(problem: Problem) -> dict[str, list[OrientedShape]] | None:
    angles = ANGLES_FINE if (len(problem.pieces) <= 4 and problem.pieces_per_set <= 8) else ANGLES_COARSE
    bank: dict[str, list[OrientedShape]] = {}
    for piece in problem.pieces:
        cand_angles = (0.0,) if piece.is_circle else angles
        shapes = [build_oriented_shape(piece, ang) for ang in cand_angles]
        feasible = [s for s in shapes if sheet_ifp_bounds(s, problem.L, problem.W) is not None]
        if not feasible:
            return None
        bank[piece.id] = feasible
    return bank


def _piece_key(piece: Piece, mode: int) -> float:
    if piece.is_circle:
        d = 2.0 * float(piece.radius)
        return (piece.area, d, math.pi * d)[mode]
    poly = shapely.Polygon(piece.vertices)
    x0, y0, x1, y1 = poly.bounds
    return (piece.area, max(x1 - x0, y1 - y0), float(poly.length))[mode]


def _build_ordering(problem: Problem, restart_idx: int, seed: int) -> list[Piece]:
    expanded = [p for p in problem.pieces for _ in range(p.quantity)]
    mode = restart_idx % 4
    if mode < 3:
        return sorted(expanded, key=lambda p: _piece_key(p, mode), reverse=True)
    shuffled = list(expanded)
    random.Random(seed + restart_idx).shuffle(shuffled)
    return shuffled


def _overlapping_nfps(
    state: PlacedState, cand: OrientedShape, cache: NfpCache, win: tuple[float, float, float, float]
) -> list[shapely.Geometry]:
    wx0, wy0, wx1, wy1 = win
    cx0, cy0, cx1, cy1 = cand.inf_bbox
    nfps: list[shapely.Geometry] = []
    for p_shape, p_tx, p_ty in state.items:
        px0, py0, px1, py1 = p_shape.inf_bbox
        if p_tx + px1 - cx0 + 0.05 < wx0 or p_tx + px0 - cx1 - 0.05 > wx1:
            continue
        if p_ty + py1 - cy0 + 0.05 < wy0 or p_ty + py0 - cy1 - 0.05 > wy1:
            continue
        nfp = cache.get(p_shape, cand)
        if not nfp.is_empty:
            nfps.append(shapely.affinity.translate(nfp, xoff=p_tx, yoff=p_ty))
    return nfps


def _feasible_region(ifp_box: shapely.Polygon, nfps: list[shapely.Geometry]) -> tuple[shapely.Geometry, bool]:
    if not nfps:
        return ifp_box, True
    try:
        return ifp_box.difference(shapely.unary_union(nfps)), True
    except GEOSException:
        try:
            clean = [shapely.make_valid(g) for g in nfps]
            return ifp_box.difference(shapely.unary_union(clean)), True
        except GEOSException:
            return ifp_box, False


def _candidate_points(
    state: PlacedState, cand: OrientedShape, ifp: tuple[float, float, float, float], s_tx1: float, cache: NfpCache
) -> list[tuple[float, float]]:
    tx0, ty0, tx1, ty1 = ifp
    win = (tx0, ty0, max(tx0, s_tx1), ty1)
    feasible, exact_ok = _feasible_region(shapely.box(*win), _overlapping_nfps(state, cand, cache, win))
    if exact_ok:
        raw_pts = extract_ring_vertices(feasible)
    else:
        raw_pts = [(tx0 + i * (win[2] - tx0) / 15.0, ty0 + j * (ty1 - ty0) / 7.0)
                   for i in range(16) for j in range(8)]
    seen: set[tuple[int, int]] = set()
    pts: list[tuple[float, float]] = []
    for x, y in raw_pts:
        cx, cy = min(tx1, max(tx0, x)), min(ty1, max(ty0, y))
        key = (round(cx * 1000.0), round(cy * 1000.0))
        if key not in seen:
            seen.add(key)
            pts.append((cx, cy))
    pts.sort(key=lambda pt: (pt[0] + cand.bbox[2], pt[0], pt[1]))
    if state.used_x + 1.15 - cand.bbox[0] <= tx1:
        pts.append((min(tx1, state.used_x + 1.15 - cand.bbox[0]), ty0))
    return pts


def _verify_or_nudge(
    state: PlacedState, cand: OrientedShape, tx: float, ty: float, ifp: tuple[float, float, float, float]
) -> tuple[float, float] | None:
    ok, dist = state.is_clear(cand, tx, ty)
    if ok:
        return tx, ty
    if dist < 0.995:
        return None
    tx0, ty0, tx1, ty1 = ifp
    for dx, dy in NUDGE_OFFSETS:
        nx, ny = min(tx1, max(tx0, tx + dx)), min(ty1, max(ty0, ty + dy))
        if state.is_clear(cand, nx, ny)[0]:
            return nx, ny
    return None


def _find_best_placement(
    problem: Problem, state: PlacedState, cands: list[OrientedShape], cache: NfpCache, deadline: float
) -> tuple[OrientedShape, float, float] | None:
    best_move: tuple[OrientedShape, float, float] | None = None
    best_key: tuple[float, float, float] | None = None
    for cand in cands:
        if time.perf_counter() >= deadline:
            return None
        ifp = sheet_ifp_bounds(cand, problem.L, problem.W)
        if ifp is None:
            continue
        tx0, ty0, tx1, _ = ifp
        cand_w = cand.bbox[2] - cand.bbox[0]
        s_tx1 = min(tx1, state.used_x + 1.2 - cand.bbox[0]) if state.used_x + 1.1 + cand_w <= problem.L else tx1
        if best_key is not None:
            s_tx1 = min(s_tx1, best_key[0] - cand.bbox[2] + 1e-4)
        if s_tx1 < tx0 - 1e-9:
            continue
        pts = [(tx0, ty0)] if state.count == 0 else _candidate_points(state, cand, ifp, s_tx1, cache)
        for tx, ty in pts:
            if time.perf_counter() >= deadline:
                return None
            key = (tx + cand.bbox[2], tx, ty)
            if best_key is not None and key >= best_key:
                break
            accepted = _verify_or_nudge(state, cand, tx, ty, ifp)
            if accepted is not None:
                best_key = (accepted[0] + cand.bbox[2], accepted[0], accepted[1])
                best_move = (cand, accepted[0], accepted[1])
                break
    return best_move


def _run_single_pass(
    problem: Problem, bank: dict[str, list[OrientedShape]], ordering: list[Piece],
    max_sets: int, cache: NfpCache, deadline: float,
) -> tuple[list[Placement], int, float]:
    state = PlacedState(max_sets * problem.pieces_per_set)
    completed = 0
    for set_id in range(1, max_sets + 1):
        if time.perf_counter() >= deadline:
            break
        checkpoint, ok = state.count, True
        for piece in ordering:
            move = _find_best_placement(problem, state, bank[piece.id], cache, deadline)
            if move is None:
                ok = False
                break
            shape, tx, ty = move
            state.push(shape, tx, ty, place(piece, set_id, math.radians(shape.angle_deg), tx, ty))
        if not ok:
            state.truncate(checkpoint)
            break
        completed = set_id
    return state.placements, completed, state.used_x


def solve_d2_blf_nfp(problem: Problem, budget_s: float = 28.0, seed: int = 1) -> tuple[list[Placement], str]:
    """Solve strip packing via Classical BLF + Minkowski NFP with multi-ordering restarts."""
    deadline = time.perf_counter() + max(1.0, budget_s - 2.0)
    bound = compute_bounds(problem)
    if bound.tight_bound <= 0:
        return [], "tight_bound=0"
    bank = _build_shape_bank(problem)
    if bank is None:
        return [], "piece_exceeds_sheet"

    cache, best_pl, best_n, best_used_x, best_tag, restart = NfpCache(), [], 0, float("inf"), "none", 0
    while time.perf_counter() < deadline:
        ordering = _build_ordering(problem, restart, seed)
        cand_pl, n_cand, used_x = _run_single_pass(problem, bank, ordering, bound.tight_bound, cache, deadline)
        if cand_pl and (n_cand > best_n or (n_cand == best_n and used_x < best_used_x)):
            rep = check(problem, cand_pl)
            if rep.valid and (rep.n > best_n or (rep.n == best_n and used_x < best_used_x)):
                best_pl, best_n, best_used_x, best_tag = cand_pl, rep.n, used_x, f"r{restart}(n={rep.n},u={used_x:.0f})"
        restart += 1
        if best_n >= bound.tight_bound and restart >= 4:
            break
    return best_pl, best_tag


def write_4col_comparison(out_dir: Path, out_md: Path) -> Path:
    """Merge D3/Baseline, D5, and D2 Sample-30 28s CSVs into a 4-column comparison table."""
    methods = ("baseline_sparrow", "d2_blf_nfp", "d3_periodic", "d5_hybrid")
    by_file: dict[str, dict[str, dict[str, str]]] = {}
    for csv_name in ("d3_sample30_28s.csv", "d5_sample30_28s.csv", "d2_sample30_28s.csv"):
        path = out_dir / csv_name
        if not path.exists():
            continue
        with path.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                by_file.setdefault(Path(row["file"]).stem, {})[row["method"]] = row

    lines = ["# So sánh 4 phương pháp trên Sample-30 (28s)", "", "## Tổng hợp",
             "| Method | Số file | Tổng `n` | Tổng `WA` (mm²) | Util TB (%) | Hợp lệ |",
             "| :--- | :---: | :---: | :---: | :---: | :---: |"]
    for m in methods:
        mrows = [by_file[st][m] for st in sorted(by_file) if m in by_file[st]]
        if mrows:
            lines.append(f"| `{m}` | {len(mrows)} | **{sum(int(r['n']) for r in mrows)}** | "
                         f"{sum(float(r['WA']) for r in mrows):,.2f} | "
                         f"{statistics.mean(float(r['utilization']) for r in mrows):.2f}% | "
                         f"{sum(r['valid'] == 'True' for r in mrows)}/{len(mrows)} |")
    lines.extend(["", "## Chi tiết theo file (`n`)",
                  "| File | `tight_bound` | `baseline` | `d2_blf_nfp` | `d3_periodic` | `d5_hybrid` |",
                  "| :--- | :---: | :---: | :---: | :---: | :---: |"])
    for stem in sorted(by_file):
        rdict = by_file[stem]
        tb = next(iter(rdict.values())).get("tight_bound", "-")
        vals = [rdict[m]["n"] if m in rdict else "-" for m in methods]
        lines.append(f"| `{stem}` | {tb} | {vals[0]} | {vals[1]} | {vals[2]} | {vals[3]} |")
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_md
