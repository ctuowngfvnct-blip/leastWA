"""Plan D5 Phase 3: Tunnel-safe left compaction and tail-squeeze post-processing."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import numpy as np
import shapely

from ..checker import check
from ..problem import Piece, Problem
from ..solution import Placement
from .d3_periodic_tiling import INTERLOCK_GAP, min_interlock_shift, normalize_block_left
from .sparrow_bridge import (
    from_sparrow_extended,
    placement_bbox,
    run_sparrow_controlled,
    to_sparrow_extended,
)

BSEARCH_ITERS = 20
MAX_SAFE_STEP = 1.5  # strictly < 2 * INTERLOCK_GAP (2.03 mm) so pieces cannot tunnel


def _timed_out(deadline: float | None) -> bool:
    return deadline is not None and time.perf_counter() >= deadline


def _translate_x(pl: Placement, dx: float, new_set_id: int | None = None) -> Placement:
    sid = pl.set_id if new_set_id is None else new_set_id
    if pl.center is not None:
        return Placement(sid, pl.piece_id, center=(pl.center[0] + dx, pl.center[1]))
    verts = np.asarray(pl.vertices, dtype=np.float64).copy()
    verts[:, 0] += dx
    return Placement(sid, pl.piece_id, vertices=verts)


def _item_geom(
    piece: Piece, pl: Placement, dx: float = 0.0
) -> tuple[object, float, tuple[float, float, float, float]]:
    if piece.is_circle:
        cx, cy, r = pl.center[0] + dx, pl.center[1], piece.radius
        return shapely.Point(cx, cy), r, (cx - r, cy - r, cx + r, cy + r)
    v = np.asarray(pl.vertices, dtype=np.float64)
    if dx != 0.0:
        v = np.column_stack([v[:, 0] + dx, v[:, 1]])
    bbox = (float(v[:, 0].min()), float(v[:, 1].min()), float(v[:, 0].max()), float(v[:, 1].max()))
    return shapely.Polygon(v), 0.0, bbox


def _active_intervals(
    x0: float, x1: float, obs_bboxes: np.ndarray, gap: float
) -> list[tuple[float, float]]:
    pad = gap + 0.5
    lo_arr = np.maximum(0.0, x0 - obs_bboxes[:, 2] - pad)
    hi_arr = np.minimum(x0, x1 - obs_bboxes[:, 0] + pad)
    raw = [(float(lo), float(hi)) for lo, hi in zip(lo_arr, hi_arr) if lo <= hi]
    if not raw:
        return []
    raw.sort()
    merged = [raw[0]]
    for lo, hi in raw[1:]:
        if lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def _min_clearance(
    piece: Piece, pl: Placement, shift: float, obs_geoms: np.ndarray, obs_radii: np.ndarray
) -> float:
    if obs_geoms.size == 0:
        return float("inf")
    g, r, _ = _item_geom(piece, pl, dx=-shift)
    dists = shapely.distance(g, obs_geoms) - r - obs_radii
    return float(dists.min())


def _bsearch_left(
    piece: Piece, pl: Placement, lo: float, hi: float,
    obs_geoms: np.ndarray, obs_radii: np.ndarray, gap: float,
    deadline: float | None = None,
) -> float:
    for _ in range(BSEARCH_ITERS):
        if _timed_out(deadline):
            break
        mid = 0.5 * (lo + hi)
        if _min_clearance(piece, pl, mid, obs_geoms, obs_radii) >= gap:
            lo = mid
        else:
            hi = mid
    return lo


def _candidate_obstacles(idx: int, bboxes: np.ndarray, gap: float) -> np.ndarray:
    _, y0, x1, y1 = bboxes[idx]
    pad = gap + 0.5
    mask = (
        (bboxes[:, 2] >= -pad)
        & (bboxes[:, 0] <= x1 + pad)
        & (bboxes[:, 3] >= y0 - pad)
        & (bboxes[:, 1] <= y1 + pad)
    )
    mask[idx] = False
    return np.nonzero(mask)[0]


def _walk_intervals(
    piece: Piece, pl: Placement, x0: float, intervals: list[tuple[float, float]],
    obs_g: np.ndarray, obs_r: np.ndarray, gap: float, deadline: float | None = None,
) -> float:
    last_clear = 0.0
    for lo, hi in intervals:
        if _timed_out(deadline):
            return last_clear
        if last_clear < lo:
            if _min_clearance(piece, pl, lo, obs_g, obs_r) < gap:
                return _bsearch_left(piece, pl, last_clear, lo, obs_g, obs_r, gap, deadline)
            last_clear = lo
        while last_clear < hi - 1e-6:
            if _timed_out(deadline):
                return last_clear
            d_cur = _min_clearance(piece, pl, last_clear, obs_g, obs_r)
            nxt = min(hi, last_clear + max(MAX_SAFE_STEP, d_cur - gap))
            if _min_clearance(piece, pl, nxt, obs_g, obs_r) >= gap:
                last_clear = nxt
            else:
                return _bsearch_left(piece, pl, last_clear, nxt, obs_g, obs_r, gap, deadline)
    return x0 if _min_clearance(piece, pl, x0, obs_g, obs_r) >= gap else last_clear


def _find_max_left_shift(
    piece: Piece, pl: Placement, idx: int,
    geoms: list[object], radii: list[float], bboxes: np.ndarray,
    gap: float, deadline: float | None = None,
) -> float:
    x0 = float(bboxes[idx, 0])
    if x0 <= 1e-6 or _timed_out(deadline):
        return 0.0
    obs = _candidate_obstacles(idx, bboxes, gap)
    if obs.size == 0:
        return x0
    obs_g = np.array([geoms[int(j)] for j in obs], dtype=object)
    obs_r = np.asarray([radii[int(j)] for j in obs], dtype=np.float64)
    if _min_clearance(piece, pl, 0.0, obs_g, obs_r) < gap:
        return 0.0
    intervals = _active_intervals(x0, float(bboxes[idx, 2]), bboxes[obs], gap)
    return _walk_intervals(piece, pl, x0, intervals, obs_g, obs_r, gap, deadline)


def _compact_pass(
    problem: Problem, cur: list[Placement],
    geoms: list[object], radii: list[float], bboxes: np.ndarray,
    gap: float, deadline: float | None = None,
) -> float:
    moved = 0.0
    for idx in np.argsort(bboxes[:, 0], kind="mergesort"):
        if _timed_out(deadline):
            break
        i = int(idx)
        piece = problem.by_id[cur[i].piece_id]
        shift = _find_max_left_shift(piece, cur[i], i, geoms, radii, bboxes, gap, deadline)
        if shift > 1e-5:
            cur[i] = _translate_x(cur[i], -shift)
            geoms[i], radii[i], bboxes[i] = _item_geom(piece, cur[i])
            moved += shift
    return moved


def compact_layout_left(
    problem: Problem,
    placements: list[Placement],
    gap: float = INTERLOCK_GAP,
    deadline: float | None = None,
) -> list[Placement]:
    """Shift placed pieces leftward greedily against all neighbors without tunneling."""
    if not placements or _timed_out(deadline):
        return placements
    orig_rep = check(problem, placements)
    if not orig_rep.valid or orig_rep.n <= 0:
        return placements
    orig_used = max(placement_bbox(problem.by_id[p.piece_id], p)[2] for p in placements)
    cur = list(placements)
    items = [_item_geom(problem.by_id[p.piece_id], p) for p in cur]
    geoms = [it[0] for it in items]
    radii = [it[1] for it in items]
    bboxes = np.array([it[2] for it in items], dtype=np.float64)
    for _ in range(2):
        if _timed_out(deadline) or _compact_pass(problem, cur, geoms, radii, bboxes, gap, deadline) < 0.05:
            break
    rep = check(problem, cur)
    new_used = max(placement_bbox(problem.by_id[p.piece_id], p)[2] for p in cur)
    return cur if (rep.valid and rep.n >= orig_rep.n and new_used <= orig_used + 1e-6) else placements


def try_tail_squeeze(
    problem: Problem, placements: list[Placement],
    budget_s: float, seed: int, wd: Path, threads: int = 4,
) -> tuple[list[Placement], bool]:
    """Pack 1 extra set via Sparrow and attempt interlocking merge at the sheet tail."""
    if not placements or budget_s < 3.0:
        return placements, False
    orig_n = len({p.set_id for p in placements})
    used_x = max(placement_bbox(problem.by_id[p.piece_id], p)[2] for p in placements)
    secs = max(1, min(int(budget_s - 1.0), 6))
    try:
        inst = to_sparrow_extended(problem, 1, "tail_k1")
        ext = run_sparrow_controlled(inst, wd, secs, seed=seed, threads=threads, timeout=max(2.0, budget_s))
        k1_pl = from_sparrow_extended(problem, ext)
    except (subprocess.TimeoutExpired, RuntimeError, OSError, ValueError):
        return placements, False
    if len({p.set_id for p in k1_pl}) < 1:
        return placements, False
    k1_norm, k1_len = normalize_block_left(problem, k1_pl)
    dx = min_interlock_shift(
        problem, placements, k1_norm, gap=INTERLOCK_GAP,
        min_dx=max(0.0, used_x - k1_len - 80.0),
    )
    if dx + k1_len > problem.L - 1e-4:
        return placements, False
    next_sid = max(p.set_id for p in placements) + 1
    merged = [*placements, *(_translate_x(p, dx, next_sid) for p in k1_norm)]
    rep = check(problem, merged)
    return (merged, True) if (rep.valid and rep.n > orig_n) else (placements, False)
