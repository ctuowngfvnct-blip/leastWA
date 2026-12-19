"""Plan D3: Interlocking Periodic Block Tiling (translational & 180-deg alternating)."""

from __future__ import annotations

import math
import tempfile
import time
from pathlib import Path

import numpy as np
import shapely
from shapely.strtree import STRtree

from ..checker import check
from ..problem import EPS, Problem
from ..solution import Placement
from .d1_tight_bounds import compute_bounds
from .sparrow_bridge import (
    from_sparrow_extended,
    placement_bbox,
    run_sparrow_controlled,
    to_sparrow_extended,
)

INTERLOCK_GAP = 1.015  # 1.0 mm contest gap + 0.015 mm numerical safety margin
BSEARCH_STEPS = 22


def _shift_placement(pl: Placement, dx: float, set_offset: int = 0) -> Placement:
    sid = pl.set_id + set_offset
    if pl.center is not None:
        return Placement(sid, pl.piece_id, center=(pl.center[0] + dx, pl.center[1]))
    verts = np.asarray(pl.vertices, dtype=np.float64).copy()
    verts[:, 0] += dx
    return Placement(sid, pl.piece_id, vertices=verts)


def _block_x_span(problem: Problem, block: list[Placement]) -> tuple[float, float]:
    xs = [placement_bbox(problem.by_id[p.piece_id], p) for p in block]
    return min(b[0] for b in xs), max(b[2] for b in xs)


def normalize_block_left(problem: Problem, block: list[Placement]) -> tuple[list[Placement], float]:
    """Shift block so its leftmost point touches x = 0; return (shifted_block, length)."""
    min_x, max_x = _block_x_span(problem, block)
    shifted = [_shift_placement(p, -min_x) for p in block]
    return shifted, max_x - min_x


def rotate_block_180(problem: Problem, block: list[Placement], block_len: float) -> list[Placement]:
    """Rotate entire block 180 deg around (block_len/2, W/2): rigid (no mirroring), valid."""
    out: list[Placement] = []
    for pl in block:
        if pl.center is not None:
            cx, cy = pl.center
            out.append(Placement(pl.set_id, pl.piece_id, center=(block_len - cx, problem.W - cy)))
        else:
            v = np.asarray(pl.vertices, dtype=np.float64)
            rot = np.column_stack([block_len - v[:, 0], problem.W - v[:, 1]])
            out.append(Placement(pl.set_id, pl.piece_id, vertices=rot))
    return out


def _build_geoms(
    problem: Problem, placements: list[Placement], dx: float = 0.0
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    geoms, search, radii = [], [], []
    for pl in placements:
        piece = problem.by_id[pl.piece_id]
        if piece.is_circle:
            cx, cy, r = pl.center[0] + dx, pl.center[1], piece.radius
            geoms.append(shapely.Point(cx, cy))
            search.append(shapely.box(cx - r, cy - r, cx + r, cy + r))
            radii.append(r)
        else:
            v = np.asarray(pl.vertices, dtype=np.float64)
            v = np.column_stack([v[:, 0] + dx, v[:, 1]]) if dx != 0.0 else v
            poly = shapely.Polygon(v)
            geoms.append(poly)
            search.append(poly)
            radii.append(0.0)
    return np.array(geoms, dtype=object), np.array(search, dtype=object), np.asarray(radii)


def _blocks_clear(
    left_data: tuple[np.ndarray, np.ndarray, np.ndarray, STRtree],
    problem: Problem,
    right_block: list[Placement],
    dx: float,
    gap: float,
) -> bool:
    lg, _, lr, tree = left_data
    rg, rs, rr = _build_geoms(problem, right_block, dx=dx)
    r_idx, l_idx = tree.query(rs, predicate="dwithin", distance=gap + 0.05)
    if r_idx.size == 0:
        return True
    dists = shapely.distance(rg[r_idx], lg[l_idx]) - rr[r_idx] - lr[l_idx]
    return bool(dists.min() >= gap)


def min_interlock_shift(
    problem: Problem, left_block: list[Placement], right_block: list[Placement],
    gap: float = INTERLOCK_GAP, min_dx: float | None = None,
) -> float:
    """Binary-search minimum x-shift `dx` so `right_block + dx` clears `left_block` by `gap`."""
    _, left_max = _block_x_span(problem, left_block)
    right_min, _ = _block_x_span(problem, right_block)
    lg, ls, lr = _build_geoms(problem, left_block)
    left_data = (lg, ls, lr, STRtree(ls))

    lo = max(0.0, -right_min) if min_dx is None else max(0.0, min_dx, -right_min)
    if _blocks_clear(left_data, problem, right_block, lo, gap):
        return lo
    hi = max(lo + 1.0, left_max - right_min + gap + 0.5)
    for _ in range(BSEARCH_STEPS):
        mid = 0.5 * (lo + hi)
        if _blocks_clear(left_data, problem, right_block, mid, gap):
            hi = mid
        else:
            lo = mid
    return hi


def _advance_clear_dx(
    problem: Problem, active: list[tuple[float, list[Placement], float]],
    cand: list[Placement], base_dx: float, gap: float,
) -> float:
    for _ in range(len(active) + 2):
        changed = False
        for off, blk, max_x in active:
            if max_x + gap <= base_dx:
                continue
            prev = [_shift_placement(p, off) for p in blk]
            ndx = min_interlock_shift(problem, prev, cand, gap, min_dx=base_dx)
            if ndx > base_dx:
                base_dx, changed = ndx, True
        if not changed:
            break
    return base_dx


def tile_interlocking(
    problem: Problem, block_a: list[Placement], block_b: list[Placement],
    k_sets: int, gap: float = INTERLOCK_GAP,
) -> tuple[list[Placement], float]:
    """Tile alternating blocks [A, B, A, B, ...] greedily with exact interlocking shifts."""
    a_norm, len_a = normalize_block_left(problem, block_a)
    b_norm, len_b = normalize_block_left(problem, block_b)
    if len_a <= 0 or len_a > problem.L + EPS:
        return [], len_a

    dx_ab = min_interlock_shift(problem, a_norm, b_norm, gap)
    dx_ba = min_interlock_shift(problem, b_norm, a_norm, gap)
    placed: list[Placement] = list(a_norm)
    active: list[tuple[float, list[Placement], float]] = [(0.0, a_norm, len_a)]
    last_off, cur_end, step = 0.0, len_a, 1
    while step < 10000:
        cand = b_norm if (step % 2 == 1) else a_norm
        cand_len = len_b if (step % 2 == 1) else len_a
        if cand_len <= 0:
            break
        base_dx = last_off + (dx_ab if (step % 2 == 1) else dx_ba)
        base_dx = _advance_clear_dx(problem, active, cand, base_dx, gap)
        if base_dx + cand_len > problem.L - 1e-4:
            break
        placed.extend(_shift_placement(p, base_dx, step * k_sets) for p in cand)
        active = [(o, b, mx) for o, b, mx in active if mx + gap > base_dx]
        active.append((base_dx, cand, base_dx + cand_len))
        last_off, cur_end = base_dx, max(cur_end, base_dx + cand_len)
        step += 1
    return placed, cur_end


def _pack_tile(problem: Problem, k: int, secs: int, seed: int, wd: Path, threads: int) -> list[Placement]:
    inst = to_sparrow_extended(problem, k, f"tile_k{k}")
    ext = run_sparrow_controlled(inst, wd, secs, seed=seed, threads=threads, timeout=secs + 15)
    return from_sparrow_extended(problem, ext)


def _try_remainder_fill(
    problem: Problem, tiled: list[Placement], used_x: float,
    rem_k: int, secs: int, seed: int, wd: Path, threads: int,
) -> list[Placement]:
    if rem_k <= 0 or secs < 2:
        return tiled
    rem_block = _pack_tile(problem, rem_k, secs, seed, wd, threads)
    if len({p.set_id for p in rem_block}) < rem_k:
        return tiled
    rem_norm, rem_len = normalize_block_left(problem, rem_block)
    tail_window = [p for p in tiled if placement_bbox(problem.by_id[p.piece_id], p)[2] >= used_x - rem_len - 50]
    dx = min_interlock_shift(problem, tail_window or tiled, rem_norm)
    if dx + rem_len > problem.L - 1e-4:
        return tiled
    base_sets = len({p.set_id for p in tiled})
    return tiled + [_shift_placement(p, dx, base_sets) for p in rem_norm]


def _best_tiling_for_k(
    problem: Problem, k: int, secs: int, seed: int, wd: Path, threads: int
) -> tuple[list[Placement], int, float, str]:
    tile = _pack_tile(problem, k, secs, seed, wd, threads)
    if len({p.set_id for p in tile}) < k:
        return [], 0, float("inf"), ""
    t_norm, t_len = normalize_block_left(problem, tile)
    t_180 = rotate_block_180(problem, t_norm, t_len)
    best_pl, best_n, best_end, best_tag = [], 0, float("inf"), ""
    for mode, blk_b in (("trans", t_norm), ("rot180", t_180)):
        cand, used_x = tile_interlocking(problem, t_norm, blk_b, k)
        n_cand = len({p.set_id for p in cand})
        if n_cand > best_n or (n_cand == best_n and used_x < best_end):
            rep = check(problem, cand)
            if rep.valid:
                best_pl, best_n, best_end = cand, rep.n, used_x
                best_tag = f"k={k}({mode},L={t_len:.0f},u={used_x:.0f})"
    return best_pl, best_n, best_end, best_tag


def solve_d3_periodic_tiling(
    problem: Problem, budget_s: float = 28.0, seed: int = 1, threads: int = 4,
) -> tuple[list[Placement], str]:
    """Solve via Interlocking Periodic Block Tiling (k=1..3 + 180-deg flip + remainder)."""
    t0 = time.perf_counter()
    bound = compute_bounds(problem)
    if bound.tight_bound <= 0:
        return [], "tight_bound=0"

    ks = [k for k in (1, 2, 3) if k <= bound.tight_bound and (k < 3 or (budget_s >= 50 and bound.tight_bound >= 12))]
    per_k = max(2, int((budget_s * 0.70) / max(1, len(ks))))
    best_pl, best_n, best_end, best_tag = [], 0, float("inf"), "none"

    with tempfile.TemporaryDirectory(prefix="leastwa_d3_") as tmp:
        root = Path(tmp)
        for k in ks:
            if budget_s - (time.perf_counter() - t0) < 3.5:
                break
            pl, n_c, u_x, tag = _best_tiling_for_k(problem, k, per_k, seed + k, root / f"k{k}", threads)
            if n_c > best_n or (n_c == best_n and u_x < best_end):
                best_pl, best_n, best_end, best_tag = pl, n_c, u_x, tag

        rem_t = budget_s - (time.perf_counter() - t0) - 2.0
        if best_pl and rem_t >= 3.0 and best_n < bound.tight_bound:
            est = int(math.floor((problem.L - best_end) * problem.W / problem.set_area * 0.72))
            rem_k = min(est, bound.tight_bound - best_n, 2)
            if rem_k >= 1:
                merged = _try_remainder_fill(problem, best_pl, best_end, rem_k, int(min(rem_t, 8)), seed + 99, root / "rem", threads)
                rep = check(problem, merged)
                if rep.valid and rep.n > best_n:
                    best_pl, best_n, best_tag = merged, rep.n, best_tag + f"+rem({rem_k})"
    return best_pl, best_tag
