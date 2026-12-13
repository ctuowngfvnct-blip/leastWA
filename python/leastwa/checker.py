"""Exact vector checker following the contest rules (docs/02 - Đề thi, "Quy ước hình học").

For each submitted piece:
  1. rigid copy: fit rotation + translation from the input polygon to the submitted
     vertices (vertex means + complex rotation); every vertex must lie within EPS of
     the fit. All later checks use the fitted copy, an exact rotation of the input.
  2. inside the sheet: [-EPS, L+EPS] x [-EPS, W+EPS].
  3. complete sets: every set_id holds every piece type with exactly `quantity` copies.
  4. gap: every pair of pieces (same set or not) at Euclidean distance >= g - EPS.

Team policy (design.md D5): any error -> valid = False and n = 0. `n_after_removal`
follows the statement's "sets with violations are subtracted" and is informational.
"""

from __future__ import annotations

import time
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field

import numpy as np
import shapely
from shapely.strtree import STRtree

from .problem import EPS, GAP, Problem
from .solution import Placement

# Candidate pairs are searched within gap + this margin, so min_gap is also reported
# for valid layouts (None if no two pieces are closer than gap + margin).
REPORT_MARGIN = 1.0


@dataclass
class CheckReport:
    valid: bool
    n: int
    n_after_removal: int
    n_submitted: int
    pieces: int
    WA: float
    utilization: float
    min_gap: float | None
    max_fit_deviation: float
    errors: list[dict] = field(default_factory=list)
    timings: dict = field(default_factory=dict)

    def to_dict(self, max_errors: int | None = 50) -> dict:
        d = asdict(self)
        d["error_count"] = len(self.errors)
        d["error_types"] = dict(Counter(e["type"] for e in self.errors))
        if max_errors is not None:
            d["errors"] = self.errors[:max_errors]
        return d


def _fit_rigid(P: np.ndarray, Q: np.ndarray) -> tuple[np.ndarray, float]:
    """Best rotation + translation of P onto Q. Returns (fitted P, max vertex deviation)."""
    pc, qc = P.mean(axis=0), Q.mean(axis=0)
    zp = (P[:, 0] - pc[0]) + 1j * (P[:, 1] - pc[1])
    zq = (Q[:, 0] - qc[0]) + 1j * (Q[:, 1] - qc[1])
    r = np.sum(np.conj(zp) * zq)
    rot = r / abs(r) if abs(r) > 0 else 1.0 + 0j
    zf = rot * zp + complex(qc[0], qc[1])
    fitted = np.column_stack([zf.real, zf.imag])
    dev = float(np.max(np.hypot(fitted[:, 0] - Q[:, 0], fitted[:, 1] - Q[:, 1])))
    return fitted, dev


def _as_dicts(solution) -> list:
    if isinstance(solution, dict):
        pl = solution.get("placements")
        return pl if isinstance(pl, list) else None
    if isinstance(solution, (list, tuple)):
        return [p.to_dict() if isinstance(p, Placement) else p for p in solution]
    return None


def check(problem: Problem, solution, gap: float = GAP, eps: float = EPS) -> CheckReport:
    t0 = time.perf_counter()
    L, W = problem.L, problem.W
    raw = _as_dicts(solution)
    errors: list[dict] = []
    bad_sets: set = set()
    if raw is None:  # not {"placements": [...]}: invalid file, never an exception
        errors.append({"type": "format", "index": None, "set_id": None, "piece_id": None,
                       "detail": 'solution must be {"placements": [...]}'})
        raw = []

    def err(kind: str, i: int | None, sid, pid, **detail):
        errors.append({"type": kind, "index": i, "set_id": sid, "piece_id": pid, **detail})
        if sid is not None:
            bad_sets.add(sid)

    # ---- 1. parse + rigid fit ------------------------------------------------
    # geoms: exact shapes (circles as their center point, distance minus radius);
    # search: shapes for the candidate search (circles as their bounding square).
    geoms, search, radii, owner = [], [], [], []  # owner[k] = (index, set_id, piece_id)
    set_counts: dict = defaultdict(Counter)
    max_dev = 0.0
    for i, p in enumerate(raw):
        if not isinstance(p, dict):
            err("format", i, None, None, detail="placement is not an object")
            continue
        sid, pid = p.get("set_id"), p.get("piece_id")
        if not isinstance(sid, int) or isinstance(sid, bool):
            err("format", i, None, pid, detail="set_id must be an integer")
            continue
        piece = problem.by_id.get(pid)
        if piece is None:
            err("unknown_piece", i, sid, pid)
            continue
        set_counts[sid][pid] += 1
        try:
            if piece.is_circle:
                c = np.asarray(p["center"], dtype=np.float64)
                if c.shape != (2,) or not np.all(np.isfinite(c)):
                    raise ValueError
                g, r = shapely.Point(c), piece.radius
                lo, hi = c - r, c + r
            else:
                Q = np.asarray(p["vertices"], dtype=np.float64)
                if Q.ndim != 2 or Q.shape[1] != 2 or not np.all(np.isfinite(Q)):
                    raise ValueError
                if Q.shape[0] != piece.vertices.shape[0]:
                    err("vertex_count", i, sid, pid,
                        expected=int(piece.vertices.shape[0]), got=int(Q.shape[0]))
                    continue
                fitted, dev = _fit_rigid(piece.vertices, Q)
                max_dev = max(max_dev, dev)
                if dev > eps:
                    err("not_rigid", i, sid, pid, deviation=dev)
                g, r = shapely.Polygon(fitted), 0.0
                lo, hi = fitted.min(axis=0), fitted.max(axis=0)
        except (KeyError, ValueError, TypeError):
            key = "center" if piece.is_circle else "vertices"
            err("format", i, sid, pid, detail=f"missing or malformed {key}")
            continue
        # ---- 2. inside the sheet --------------------------------------------
        if lo[0] < -eps or lo[1] < -eps or hi[0] > L + eps or hi[1] > W + eps:
            err("outside_sheet", i, sid, pid, bbox=[*map(float, lo), *map(float, hi)])
        geoms.append(g)
        search.append(shapely.box(lo[0], lo[1], hi[0], hi[1]) if r > 0 else g)
        radii.append(r)
        owner.append((i, sid, pid))
    t_fit = time.perf_counter()

    # ---- 3. complete sets ------------------------------------------------------
    for sid, cnt in set_counts.items():
        for piece in problem.pieces:
            if cnt[piece.id] != piece.quantity:
                err("incomplete_set", None, sid, piece.id,
                    expected=piece.quantity, got=cnt[piece.id])

    # ---- 4. gap ---------------------------------------------------------------
    min_gap = None
    if len(geoms) >= 2:
        garr = np.array(geoms, dtype=object)
        rad = np.asarray(radii)
        sarr = np.array(search, dtype=object)
        tree = STRtree(sarr)
        # every circle lies inside its square, so this finds every pair closer than reach
        a, b = tree.query(sarr, predicate="dwithin", distance=gap + REPORT_MARGIN)
        keep = a < b
        a, b = a[keep], b[keep]
        if a.size:
            dist = shapely.distance(garr[a], garr[b]) - rad[a] - rad[b]
            min_gap = float(dist.min())
            for k in np.nonzero(dist < gap - eps)[0]:
                i1, s1, p1 = owner[a[k]]
                i2, s2, p2 = owner[b[k]]
                err("gap", i1, s1, p1, other_index=i2, other_set_id=s2,
                    other_piece_id=p2, distance=float(dist[k]))
                bad_sets.add(s2)
    t_gap = time.perf_counter()

    n_sub = len(set_counts)
    valid = not errors
    n = n_sub if valid else 0
    n_rm = sum(1 for s in set_counts if s not in bad_sets)
    A = problem.set_area
    return CheckReport(
        valid=valid, n=n, n_after_removal=n_rm, n_submitted=n_sub, pieces=len(raw),
        WA=L * W - n * A, utilization=n * A / (L * W),
        min_gap=min_gap, max_fit_deviation=max_dev, errors=errors,
        timings={"fit_s": round(t_fit - t0, 4), "gap_s": round(t_gap - t_fit, 4),
                 "total_s": round(t_gap - t0, 4)},
    )
