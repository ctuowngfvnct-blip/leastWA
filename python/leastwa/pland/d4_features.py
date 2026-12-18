"""Plan D4: Fast (< 50 ms/file) geometric feature extractor for ML guidance."""

from __future__ import annotations

import math

import numpy as np
import shapely

from ..problem import Piece, Problem
from .d1_tight_bounds import BoundReport, compute_bounds, min_feret_breadth

FEATURE_NAMES: tuple[str, ...] = (
    "pieces_per_set",
    "num_types",
    "set_area",
    "area_bound_real",
    "tight_bound",
    "bound_gap_ratio",
    "circle_area_ratio",
    "circle_count_ratio",
    "mean_convexity",
    "min_convexity",
    "mean_rect_fill",
    "mean_aspect_ratio",
    "mean_feret_norm",
    "max_feret_norm",
    "wide_piece_share",
    "mean_compactness",
    "mean_vertices",
    "max_vertices",
    "max_piece_area_share",
)


def _polygon_metrics(piece: Piece) -> tuple[float, float, float, float, float, float, float]:
    poly = shapely.Polygon(piece.vertices)
    area = float(poly.area)
    hull_area = max(area, float(poly.convex_hull.area), 1e-9)
    convexity = min(1.0, area / hull_area)
    mrr = poly.minimum_rotated_rectangle
    coords = np.asarray(mrr.exterior.coords, dtype=np.float64)
    if len(coords) >= 4:
        e0 = math.hypot(float(coords[1, 0] - coords[0, 0]), float(coords[1, 1] - coords[0, 1]))
        e1 = math.hypot(float(coords[2, 0] - coords[1, 0]), float(coords[2, 1] - coords[1, 1]))
        short_s, long_s = min(e0, e1), max(e0, e1)
        rect_area = max(area, float(mrr.area), 1e-9)
    else:
        short_s, long_s, rect_area = 1.0, 1.0, max(area, 1e-9)
    rect_fill = min(1.0, area / rect_area)
    aspect = long_s / max(1e-9, short_s)
    b_min = min_feret_breadth(piece.vertices)
    perim = max(1e-9, float(poly.length))
    compact = min(1.0, 4.0 * math.pi * area / (perim * perim))
    return area, convexity, rect_fill, aspect, b_min, compact, float(len(piece.vertices))


def _piece_metrics(piece: Piece) -> tuple[float, float, float, float, float, float, float]:
    if piece.is_circle:
        r = float(piece.radius)
        return math.pi * r * r, 1.0, math.pi / 4.0, 1.0, 2.0 * r, 1.0, 0.0
    return _polygon_metrics(piece)


def _aggregate_piece_stats(problem: Problem) -> dict[str, float]:
    total_q = float(max(1, problem.pieces_per_set))
    set_area = max(1e-9, problem.set_area)
    width = max(1e-9, problem.W)
    c_area = c_cnt = s_conv = s_rfill = s_asp = s_fer = s_wide = s_cmp = s_vert = 0.0
    min_conv, max_fer, max_vert, max_area = 1.0, 0.0, 0.0, 0.0
    for piece in problem.pieces:
        q = float(piece.quantity)
        area, conv, rfill, asp, b_min, comp, n_v = _piece_metrics(piece)
        f_norm = b_min / width
        if piece.is_circle:
            c_area += q * area
            c_cnt += q
        s_conv, s_rfill, s_asp = s_conv + q * conv, s_rfill + q * rfill, s_asp + q * asp
        s_fer, s_cmp, s_vert = s_fer + q * f_norm, s_cmp + q * comp, s_vert + q * n_v
        s_wide += q if b_min > 0.5 * width else 0.0
        min_conv, max_fer = min(min_conv, conv), max(max_fer, f_norm)
        max_vert, max_area = max(max_vert, n_v), max(max_area, area)
    return {
        "circle_area_ratio": c_area / set_area, "circle_count_ratio": c_cnt / total_q,
        "mean_convexity": s_conv / total_q, "min_convexity": min_conv,
        "mean_rect_fill": s_rfill / total_q, "mean_aspect_ratio": s_asp / total_q,
        "mean_feret_norm": s_fer / total_q, "max_feret_norm": max_fer,
        "wide_piece_share": s_wide / total_q, "mean_compactness": s_cmp / total_q,
        "mean_vertices": s_vert / total_q, "max_vertices": max_vert,
        "max_piece_area_share": max_area / set_area,
    }


def extract_features(problem: Problem, bound: BoundReport | None = None) -> dict[str, float]:
    """Extract fast quantity-weighted geometric features without invoking Sparrow."""
    b = compute_bounds(problem) if bound is None else bound
    feats = {
        "pieces_per_set": float(problem.pieces_per_set),
        "num_types": float(len(problem.pieces)),
        "set_area": float(problem.set_area),
        "area_bound_real": float(b.area_bound_real),
        "tight_bound": float(b.tight_bound),
        "bound_gap_ratio": float(b.ub_naive - b.tight_bound) / float(max(1, b.ub_naive)),
    }
    feats.update(_aggregate_piece_stats(problem))
    return feats


def feature_vector(source: Problem | dict[str, float], bound: BoundReport | None = None) -> np.ndarray:
    """Return ordered feature vector matching `FEATURE_NAMES`."""
    feats = source if isinstance(source, dict) else extract_features(source, bound)
    return np.asarray([feats[name] for name in FEATURE_NAMES], dtype=np.float64)
