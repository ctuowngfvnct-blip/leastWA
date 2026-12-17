"""Plan D1: Mathematically sound tighter geometric upper bounds on maximum sets `n`.

Every bound in `tight_bound` is proven valid under arbitrary continuous rotations
in [0, 2*pi) and the contest's 1 mm cutting gap (not applied at sheet edges).
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass

import numpy as np
import shapely

from ..problem import EPS, GAP, Piece, Problem

BUFFER_QUAD_SEGS = 16
MIC_TOLERANCE = 0.25
MORPH_PROBE_RADIUS = 0.49  # strictly < 0.5 / cos(pi / 64) so closing stays inside exact dead-space


@dataclass(frozen=True)
class BoundReport:
    """Immutable upper-bound summary for a single nesting instance."""

    file: str
    suite: str
    L: float
    W: float
    set_area: float
    pieces_per_set: int
    area_bound_real: float
    ub_naive: int
    ub_inflated: int
    ub_disk_strip: int
    ub_morph_closing: int
    ub_single_fit: int
    tight_bound: int
    reduction_vs_naive: int
    reduction_vs_inflated: int
    elapsed_ms: float


def min_feret_breadth(vertices: np.ndarray) -> float:
    """Exact minimum breadth of a polygon across all rotations via convex-hull edge normals."""
    hull = shapely.Polygon(vertices).convex_hull
    coords = np.asarray(hull.exterior.coords, dtype=np.float64)[:-1]
    edges = np.roll(coords, -1, axis=0) - coords
    lengths = np.hypot(edges[:, 0], edges[:, 1])
    valid = lengths > 1e-12
    normals = np.column_stack([-edges[valid, 1], edges[valid, 0]]) / lengths[valid, None]
    proj = coords @ normals.T
    spans = proj.max(axis=0) - proj.min(axis=0)
    return float(spans.min())


def max_diameter(vertices: np.ndarray) -> float:
    """Exact maximum distance between any two vertices of the polygon's convex hull."""
    hull = shapely.Polygon(vertices).convex_hull
    pts = np.asarray(hull.exterior.coords, dtype=np.float64)[:-1]
    diff = pts[:, None, :] - pts[None, :, :]
    return float(np.hypot(diff[:, :, 0], diff[:, :, 1]).max())


def _single_piece_feasible(piece: Piece, L: float, W: float) -> bool:
    short_side = min(L, W)
    if piece.is_circle:
        return 2.0 * piece.radius <= short_side + EPS
    if min_feret_breadth(piece.vertices) > short_side + EPS:
        return False
    if max_diameter(piece.vertices) > math.hypot(L, W) + EPS:
        return False
    return True


def _inflated_metrics(piece: Piece, half_gap: float) -> tuple[float, float, float]:
    """Return (inflated_area, morph_closed_area, safe_inscribed_radius) for one piece."""
    if piece.is_circle:
        r_eff = piece.radius + half_gap
        area = math.pi * r_eff * r_eff
        return area, area, r_eff

    poly = shapely.Polygon(piece.vertices)
    inf = poly.buffer(half_gap, join_style="round", quad_segs=BUFFER_QUAD_SEGS)
    inf_area = float(inf.area)
    closed = inf.buffer(MORPH_PROBE_RADIUS, join_style="round", quad_segs=BUFFER_QUAD_SEGS)
    closed = closed.buffer(-MORPH_PROBE_RADIUS, join_style="round", quad_segs=BUFFER_QUAD_SEGS)
    closed_area = max(inf_area, float(closed.area))

    mic_line = shapely.maximum_inscribed_circle(inf, tolerance=MIC_TOLERANCE)
    r_in = max(0.0, float(mic_line.length) - MIC_TOLERANCE)
    return inf_area, closed_area, r_in


def _disk_strip_upper_bound(
    disks: list[tuple[int, float]],
    L_eff: float,
    W_eff: float,
    cap: int,
) -> int:
    """Exact combined inscribed-disk strip bound for disks with 2*r > W_eff / 2.

    Uses pairwise minimum center x-spacing `f(s) = sqrt(2*W_eff*s - W_eff^2)` and
    concavity of `f` (Jensen's inequality) across all large disks simultaneously.
    """
    large = [(q, r) for q, r in disks if 2.0 * r > W_eff / 2.0 + 1e-9]
    if not large:
        return cap

    for _, r in large:
        if 2.0 * r > min(L_eff, W_eff) + EPS:
            return 0

    best = cap
    per_set_dx = 0.0
    min_end_excess = float("inf")
    for q, r in large:
        dy = max(0.0, W_eff - 2.0 * r)
        dx = math.sqrt(max(0.0, (2.0 * r) ** 2 - dy * dy))
        if dx <= 1e-12:
            continue
        max_single = 1 + math.floor((L_eff - 2.0 * r + EPS) / dx)
        best = min(best, max(0, max_single // q))
        per_set_dx += q * dx
        min_end_excess = min(min_end_excess, r - 0.5 * dx)

    if per_set_dx > 1e-12 and math.isfinite(min_end_excess):
        avail = L_eff - 2.0 * max(0.0, min_end_excess)
        combined = 0 if avail < -EPS else math.floor((avail + EPS) / per_set_dx)
        best = min(best, max(0, combined))
    return best


def compute_bounds(problem: Problem, file: str = "", suite: str = "train") -> BoundReport:
    """Compute all proven upper bounds for a single Problem instance."""
    t0 = time.perf_counter()
    L, W = problem.L, problem.W
    half_gap = GAP / 2.0
    L_eff, W_eff = L + GAP, W + GAP

    area_real = problem.area_bound
    ub_naive = math.floor(area_real + 1e-12)

    single_ok = all(_single_piece_feasible(p, L, W) for p in problem.pieces)
    ub_single_fit = ub_naive if single_ok else 0

    inf_set_area = 0.0
    closed_set_area = 0.0
    disks: list[tuple[int, float]] = []
    for piece in problem.pieces:
        inf_a, closed_a, r_in = _inflated_metrics(piece, half_gap)
        inf_set_area += piece.quantity * inf_a
        closed_set_area += piece.quantity * closed_a
        disks.append((piece.quantity, r_in))

    eff_sheet = L_eff * W_eff
    ub_inflated = math.floor(eff_sheet / inf_set_area + 1e-12)
    ub_morph_closing = math.floor(eff_sheet / closed_set_area + 1e-12)
    ub_disk_strip = _disk_strip_upper_bound(disks, L_eff, W_eff, ub_inflated)

    tight = min(ub_naive, ub_inflated, ub_disk_strip, ub_morph_closing, ub_single_fit)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return BoundReport(
        file=file,
        suite=suite,
        L=L,
        W=W,
        set_area=problem.set_area,
        pieces_per_set=problem.pieces_per_set,
        area_bound_real=area_real,
        ub_naive=ub_naive,
        ub_inflated=ub_inflated,
        ub_disk_strip=ub_disk_strip,
        ub_morph_closing=ub_morph_closing,
        ub_single_fit=ub_single_fit,
        tight_bound=tight,
        reduction_vs_naive=ub_naive - tight,
        reduction_vs_inflated=ub_inflated - tight,
        elapsed_ms=round(elapsed_ms, 2),
    )
