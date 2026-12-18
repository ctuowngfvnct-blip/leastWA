"""Exact Minkowski NFP, Sheet IFP, and clearance geometry for Plan D2 (BLF + NFP)."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pyclipper
import shapely

from ..problem import Piece
from ..solution import Placement
from .sparrow_bridge import circumscribed_circle_polygon

HALF_GAP = 0.505  # D2 does not call jagua-rs, so apply 1.01/2 once per shape
CLIPPER_SCALE = 1000.0
EDGE_TOL = 1e-4
MIN_EXACT_GAP = 1.002


@dataclass(frozen=True)
class OrientedShape:
    """Immutable precomputed polygon/circle geometry at a fixed discrete angle."""

    piece_id: str
    angle_deg: float
    is_circle: bool
    radius: float
    raw_verts: np.ndarray
    bbox: tuple[float, float, float, float]
    clipper_path: tuple[tuple[int, int], ...]
    inf_bbox: tuple[float, float, float, float]


def _rotate_points(verts: np.ndarray, angle_deg: float) -> np.ndarray:
    if angle_deg == 0.0:
        return np.asarray(verts, dtype=np.float64).copy()
    rad = math.radians(angle_deg)
    c, s = math.cos(rad), math.sin(rad)
    v = np.asarray(verts, dtype=np.float64)
    out = np.empty_like(v)
    out[:, 0] = c * v[:, 0] - s * v[:, 1]
    out[:, 1] = s * v[:, 0] + c * v[:, 1]
    return out


def _inflate_for_nfp(base_poly: shapely.Polygon) -> shapely.Polygon:
    n_pts = len(base_poly.exterior.coords) - 1
    if n_pts <= 12:
        inf = base_poly.buffer(HALF_GAP / math.cos(math.pi / 16), join_style="round", quad_segs=4)
    else:
        inf = base_poly.buffer(HALF_GAP, join_style="mitre", mitre_limit=2.0)
    if len(inf.exterior.coords) - 1 <= 28:
        return inf
    for tol in (0.15, 0.4, 1.0, 2.5, 4.0):
        cand = base_poly.buffer(HALF_GAP + tol, join_style="mitre", mitre_limit=2.0)
        cand = cand.simplify(tol * 0.85, preserve_topology=True)
        if isinstance(cand, shapely.Polygon) and not cand.is_empty:
            inf = cand
            if len(inf.exterior.coords) - 1 <= 28:
                break
    return inf


def _to_ccw_path(poly: shapely.Polygon) -> tuple[tuple[int, int], ...]:
    raw = [(int(round(x * CLIPPER_SCALE)), int(round(y * CLIPPER_SCALE))) for x, y in list(poly.exterior.coords)[:-1]]
    pts = [p for i, p in enumerate(raw) if i == 0 or p != raw[i - 1]]
    if len(pts) > 1 and pts[-1] == pts[0]:
        pts.pop()
    if len(pts) >= 3 and not pyclipper.Orientation(pts):
        pts = pyclipper.ReversePath(pts)
    return tuple(pts)


def build_oriented_shape(piece: Piece, angle_deg: float) -> OrientedShape:
    """Build uninflated IFP bounds and once-inflated Clipper path for a piece angle."""
    if piece.is_circle:
        r = float(piece.radius)
        raw_verts = np.asarray(circumscribed_circle_polygon(r), dtype=np.float64)
        bbox = (-r, -r, r, r)
        r_inf = (r + HALF_GAP) / math.cos(math.pi / 24)
        inf_pts = [(r_inf * math.cos(2.0 * math.pi * j / 24), r_inf * math.sin(2.0 * math.pi * j / 24)) for j in range(24)]
        inf_poly = shapely.Polygon(inf_pts)
        return OrientedShape(piece.id, 0.0, True, r, raw_verts, bbox, _to_ccw_path(inf_poly), inf_poly.bounds)

    rot = _rotate_points(piece.vertices, angle_deg)
    bbox = (float(rot[:, 0].min()), float(rot[:, 1].min()), float(rot[:, 0].max()), float(rot[:, 1].max()))
    inf_poly = _inflate_for_nfp(shapely.Polygon(rot))
    return OrientedShape(piece.id, float(angle_deg), False, 0.0, rot, bbox, _to_ccw_path(inf_poly), inf_poly.bounds)


def sheet_ifp_bounds(shape: OrientedShape, L: float, W: float) -> tuple[float, float, float, float] | None:
    """Return feasible translation box (tx_min, ty_min, tx_max, ty_max) inside [0, L] x [0, W]."""
    x0, y0, x1, y1 = shape.bbox
    tx0, tx1 = -x0 + EDGE_TOL, L - x1 - EDGE_TOL
    ty0, ty1 = -y0 + EDGE_TOL, W - y1 - EDGE_TOL
    if tx0 > tx1 or ty0 > ty1:
        return None
    return tx0, ty0, tx1, ty1


def _collect_polytree(node, out: list[shapely.Polygon]) -> None:
    for child in node.Childs:
        if not child.IsHole and len(child.Contour) >= 3:
            shell = [(x / CLIPPER_SCALE, y / CLIPPER_SCALE) for x, y in child.Contour]
            holes = [[(x / CLIPPER_SCALE, y / CLIPPER_SCALE) for x, y in h.Contour]
                     for h in child.Childs if len(h.Contour) >= 3]
            poly = shapely.Polygon(shell, holes)
            if not poly.is_valid:
                poly = shapely.make_valid(poly)
            if not poly.is_empty:
                out.append(poly)
        for sub in child.Childs:
            _collect_polytree(sub, out)


def _compute_nfp(a: OrientedShape, b: OrientedShape) -> shapely.Geometry:
    if a.is_circle and b.is_circle:
        r_poly = (a.radius + b.radius + 2.0 * HALF_GAP) / math.cos(math.pi / 32)
        return shapely.Point(0.0, 0.0).buffer(r_poly, quad_segs=8)
    a_path = list(a.clipper_path)
    neg_b = [(-x, -y) for x, y in b.clipper_path]
    if not pyclipper.Orientation(a_path):
        a_path = pyclipper.ReversePath(a_path)
    if not pyclipper.Orientation(neg_b):
        neg_b = pyclipper.ReversePath(neg_b)
    raw = pyclipper.MinkowskiSum(a_path, neg_b, True)
    pc = pyclipper.Pyclipper()
    pc.AddPaths(raw, pyclipper.PT_SUBJECT, True)
    tree = pc.Execute2(pyclipper.CT_UNION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)
    polys: list[shapely.Polygon] = []
    _collect_polytree(tree, polys)
    if not polys:
        return shapely.Polygon()
    return polys[0] if len(polys) == 1 else shapely.unary_union(polys)


class NfpCache:
    """Memoizes Minkowski NFPs keyed by (piece_a, angle_a, piece_b, angle_b)."""

    def __init__(self) -> None:
        self._cache: dict[tuple[str, float, str, float], shapely.Geometry] = {}

    def get(self, a: OrientedShape, b: OrientedShape) -> shapely.Geometry:
        key = (a.piece_id, a.angle_deg, b.piece_id, b.angle_deg)
        nfp = self._cache.get(key)
        if nfp is None:
            nfp = _compute_nfp(a, b)
            self._cache[key] = nfp
        return nfp


def extract_ring_vertices(geom: shapely.Geometry) -> list[tuple[float, float]]:
    """Extract candidate (tx, ty) coordinates from exterior, interior holes, and edges."""
    pts: list[tuple[float, float]] = []
    stack = [geom]
    while stack:
        g = stack.pop()
        if g.is_empty:
            continue
        if isinstance(g, shapely.Polygon):
            pts.extend((float(x), float(y)) for x, y in g.exterior.coords)
            for ring in g.interiors:
                pts.extend((float(x), float(y)) for x, y in ring.coords)
        elif isinstance(g, shapely.LineString):
            pts.extend((float(x), float(y)) for x, y in g.coords)
        elif isinstance(g, shapely.Point):
            pts.append((float(g.x), float(g.y)))
        elif isinstance(g, (shapely.MultiPolygon, shapely.MultiLineString, shapely.MultiPoint, shapely.GeometryCollection)):
            stack.extend(g.geoms)
    return pts


class PlacedState:
    """Incremental layout state with vectorized O(N) bbox filtering and exact clearance."""

    def __init__(self, capacity: int) -> None:
        cap = max(1, capacity)
        self._geoms = np.empty(cap, dtype=object)
        self._radii = np.zeros(cap, dtype=np.float64)
        self._boxes = np.zeros((cap, 4), dtype=np.float64)
        self._items: list[tuple[OrientedShape, float, float]] = []
        self._placements: list[Placement] = []
        self._used_hist: list[float] = [0.0]

    @property
    def count(self) -> int:
        return len(self._items)

    @property
    def used_x(self) -> float:
        return self._used_hist[-1]

    @property
    def placements(self) -> list[Placement]:
        return list(self._placements)

    @property
    def items(self) -> list[tuple[OrientedShape, float, float]]:
        return self._items

    def push(self, shape: OrientedShape, tx: float, ty: float, placement: Placement) -> None:
        idx = len(self._items)
        if shape.is_circle:
            self._geoms[idx] = shapely.Point(tx, ty)
            self._radii[idx] = shape.radius
        else:
            v = shape.raw_verts.copy()
            v[:, 0] += tx
            v[:, 1] += ty
            self._geoms[idx] = shapely.Polygon(v)
            self._radii[idx] = 0.0
        x0, y0, x1, y1 = shape.bbox
        self._boxes[idx] = (tx + x0, ty + y0, tx + x1, ty + y1)
        self._items.append((shape, tx, ty))
        self._placements.append(placement)
        self._used_hist.append(max(self._used_hist[-1], tx + x1))

    def truncate(self, count: int) -> None:
        del self._items[count:]
        del self._placements[count:]
        del self._used_hist[count + 1:]

    def is_clear(self, cand: OrientedShape, tx: float, ty: float) -> tuple[bool, float]:
        n = len(self._items)
        if n == 0:
            return True, float("inf")
        x0, y0, x1, y1 = cand.bbox
        bx0, by0, bx1, by1 = tx + x0, ty + y0, tx + x1, ty + y1
        boxes = self._boxes[:n]
        pad = MIN_EXACT_GAP + 0.02
        mask = (boxes[:, 2] >= bx0 - pad) & (boxes[:, 0] <= bx1 + pad) & (boxes[:, 3] >= by0 - pad) & (boxes[:, 1] <= by1 + pad)
        idxs = np.nonzero(mask)[0]
        if idxs.size == 0:
            return True, float("inf")
        if cand.is_circle:
            geom, r = shapely.Point(tx, ty), cand.radius
        else:
            v = cand.raw_verts.copy()
            v[:, 0] += tx
            v[:, 1] += ty
            geom, r = shapely.Polygon(v), 0.0
        dists = shapely.distance(geom, self._geoms[idxs]) - r - self._radii[idxs]
        min_d = float(dists.min())
        return min_d >= MIN_EXACT_GAP, min_d
