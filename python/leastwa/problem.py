"""Contest input: read and validate a problem file.

Format: {"L": int, "W": int, "pieces": [{"id", "quantity", "vertices" | "radius"}]}.
Polygon vertices are counter-clockwise; circles give an integer radius instead.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import shapely

GAP = 1.0  # contest cutting gap g (mm), fixed for every test, not in the file
EPS = 1e-6  # contest checker tolerance (mm)

# Limits stated in the problem (Đề thi, "Giới hạn" / "Cam kết về dữ liệu đầu vào").
MAX_TYPES, MAX_PIECES_PER_SET = 30, 40
MIN_VERTICES, MAX_VERTICES = 3, 256


class ProblemError(ValueError):
    pass


@dataclass(frozen=True)
class Piece:
    id: str
    quantity: int
    vertices: np.ndarray | None = None  # (m, 2) float64, input order
    radius: float | None = None

    @property
    def is_circle(self) -> bool:
        return self.radius is not None

    @property
    def area(self) -> float:
        if self.is_circle:
            return math.pi * self.radius**2
        return shapely.Polygon(self.vertices).area


@dataclass(frozen=True)
class Problem:
    L: float
    W: float
    pieces: list[Piece]
    warnings: list[str] = field(default_factory=list, compare=False)
    by_id: dict[str, Piece] = field(init=False, repr=False, compare=False)

    def __post_init__(self):
        object.__setattr__(self, "by_id", {p.id: p for p in self.pieces})

    @property
    def set_area(self) -> float:
        """A_set: total area of one complete set (mm^2)."""
        return sum(p.area * p.quantity for p in self.pieces)

    @property
    def pieces_per_set(self) -> int:
        return sum(p.quantity for p in self.pieces)

    @property
    def area_bound(self) -> float:
        """Naive upper bound on n: L*W / A_set (real value, not floored)."""
        return self.L * self.W / self.set_area

    def waste(self, n: int) -> float:
        return self.L * self.W - n * self.set_area


def parse_problem(d: dict, strict: bool = False) -> Problem:
    """Parse and validate a problem.

    Input that cannot be solved at all (missing fields, zero area, duplicate ids) raises
    ProblemError. Input that breaks a stated contest limit but is still solvable (e.g. 300
    vertices, radius 2.5) is recorded in `Problem.warnings`; with strict=True it raises.
    The solver parses non-strictly: refusing a solvable file would score it as n = 0."""
    warnings: list[str] = []
    try:
        L, W = float(d["L"]), float(d["W"])
        raw = d["pieces"]
    except (KeyError, TypeError) as e:
        raise ProblemError(f"missing L, W or pieces: {e}") from None
    if L <= 0 or W <= 0:
        raise ProblemError("L and W must be positive")
    pieces, seen = [], set()
    for i, p in enumerate(raw):
        pid = p.get("id")
        if not isinstance(pid, str) or not pid:
            raise ProblemError(f"piece #{i}: missing id")
        if pid in seen:
            raise ProblemError(f"duplicate piece id {pid!r}")
        seen.add(pid)
        q = p.get("quantity")
        if not isinstance(q, int) or q < 1:
            raise ProblemError(f"piece {pid!r}: quantity must be an integer >= 1")
        has_v, has_r = "vertices" in p, "radius" in p
        if has_v == has_r:
            raise ProblemError(f"piece {pid!r}: needs exactly one of vertices / radius")
        if has_r:
            r = float(p["radius"])
            if not math.isfinite(r) or r <= 0:
                raise ProblemError(f"piece {pid!r}: radius must be positive")
            if r < 1 or r != int(r):
                warnings.append(f"piece {pid!r}: radius {r} is not an integer >= 1")
            pieces.append(Piece(pid, q, radius=r))
        else:
            v = np.asarray(p["vertices"], dtype=np.float64)
            if v.ndim != 2 or v.shape[1] != 2 or v.shape[0] < MIN_VERTICES:
                raise ProblemError(f"piece {pid!r}: vertices must be >= 3 points [x, y]")
            if not np.all(np.isfinite(v)):
                raise ProblemError(f"piece {pid!r}: non-finite vertex")
            if v.shape[0] > MAX_VERTICES:
                warnings.append(f"piece {pid!r}: {v.shape[0]} vertices (limit {MAX_VERTICES})")
            if shapely.Polygon(v).area <= 0:
                raise ProblemError(f"piece {pid!r}: polygon area must be positive")
            pieces.append(Piece(pid, q, vertices=v))
    if not pieces:
        raise ProblemError("no pieces")
    if L != int(L) or W != int(W):
        warnings.append(f"L, W should be integers (got {L}, {W})")
    if len(pieces) > MAX_TYPES:
        warnings.append(f"{len(pieces)} piece types (limit {MAX_TYPES})")
    total = sum(p.quantity for p in pieces)
    if total > MAX_PIECES_PER_SET:
        warnings.append(f"{total} pieces per set (limit {MAX_PIECES_PER_SET})")
    if strict and warnings:
        raise ProblemError("; ".join(warnings))
    return Problem(L, W, pieces, warnings)


def load_problem(path: str | Path, strict: bool = False) -> Problem:
    with open(path, encoding="utf-8") as f:
        return parse_problem(json.load(f), strict=strict)
