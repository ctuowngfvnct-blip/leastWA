"""Contest output: place pieces and read/write a solution file.

Format: {"placements": [{"set_id": int, "piece_id": str, "vertices": [[x, y], ...]}
                        | {"set_id", "piece_id", "center": [x, y]}]}
Vertices are the final positions of the piece's ORIGINAL vertices, in input order.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .problem import Piece

DECIMALS = 10  # contest asks for >= 9 decimal places


@dataclass
class Placement:
    set_id: int
    piece_id: str
    vertices: np.ndarray | None = None  # (m, 2), polygons only
    center: tuple[float, float] | None = None  # circles only

    def to_dict(self) -> dict:
        d = {"set_id": self.set_id, "piece_id": self.piece_id}
        if self.center is not None:
            d["center"] = [float(self.center[0]), float(self.center[1])]
        else:
            d["vertices"] = np.asarray(self.vertices, dtype=np.float64).tolist()
        return d


def rotate_translate(vertices: np.ndarray, theta: float, tx: float, ty: float) -> np.ndarray:
    """Q = T + Rot(theta) . P for every vertex (theta in radians, CCW)."""
    c, s = math.cos(theta), math.sin(theta)
    v = np.asarray(vertices, dtype=np.float64)
    out = np.empty_like(v)
    out[:, 0] = c * v[:, 0] - s * v[:, 1] + tx
    out[:, 1] = s * v[:, 0] + c * v[:, 1] + ty
    return out


def place(piece: Piece, set_id: int, theta: float, tx: float, ty: float) -> Placement:
    """Place `piece` by rotating its input coordinates about the origin by `theta`
    (radians) and translating by (tx, ty). For a circle, (tx, ty) is the center."""
    if piece.is_circle:
        return Placement(set_id, piece.id, center=(float(tx), float(ty)))
    return Placement(set_id, piece.id, vertices=rotate_translate(piece.vertices, theta, tx, ty))


def _num(x: float) -> str:
    if not math.isfinite(x):
        raise ValueError(f"non-finite coordinate {x!r}: refusing to write invalid JSON")
    s = f"{x:.{DECIMALS}f}"
    return "0." + "0" * DECIMALS if s.startswith("-") and float(s) == 0 else s


def dumps_solution(placements: list[Placement]) -> str:
    lines = []
    for p in placements:
        head = f'{{"set_id": {int(p.set_id)}, "piece_id": {json.dumps(p.piece_id)}, '
        if p.center is not None:
            body = f'"center": [{_num(p.center[0])}, {_num(p.center[1])}]}}'
        else:
            pts = ", ".join(f"[{_num(x)}, {_num(y)}]" for x, y in np.asarray(p.vertices))
            body = f'"vertices": [{pts}]}}'
        lines.append("  " + head + body)
    return '{"placements": [\n' + ",\n".join(lines) + "\n]}\n"


def write_solution(placements: list[Placement], path: str | Path) -> None:
    Path(path).write_text(dumps_solution(placements), encoding="utf-8")


def load_solution(path: str | Path) -> dict:
    """Raw solution dict; the checker validates its contents."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)
