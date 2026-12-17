"""Circle-safe Sparrow bridge, controlled-thread runner, and crop-to-L recovery for Plan D."""

from __future__ import annotations

import copy
import json
import math
import os
import subprocess
from collections import defaultdict
from pathlib import Path

import numpy as np

from ..problem import EPS, Piece, Problem
from ..solution import Placement, place
from ..sparrow_io import EDGE_SHIFT, MIN_ITEM_SEPARATION, solver_exe

CIRCLE_MAX_ERROR_MM = 0.20
CIRCLE_MIN_SIDES = 24
CIRCLE_MAX_SIDES = 64


def circumscribed_circle_polygon(radius: float) -> list[list[float]]:
    """Build a CCW regular polygon circumscribing a circle of exact `radius`.

    Note: jagua-rs already inflates every item by `MIN_ITEM_SEPARATION / 2 = 0.505 mm`,
    so the polygon must circumscribe `radius` directly (NOT `radius + 0.505`) to avoid
    double-inflating the cutting gap to 2 mm.
    """
    ratio = radius / (radius + CIRCLE_MAX_ERROR_MM)
    raw_k = math.ceil(math.pi / math.acos(min(1.0 - 1e-12, ratio)))
    k = max(CIRCLE_MIN_SIDES, min(CIRCLE_MAX_SIDES, raw_k))
    r_poly = radius / math.cos(math.pi / k)
    return [
        [r_poly * math.cos(2.0 * math.pi * j / k), r_poly * math.sin(2.0 * math.pi * j / k)]
        for j in range(k)
    ]


def to_sparrow_extended(
    problem: Problem,
    n: int,
    name: str = "instance",
    rotation: dict | None = None,
) -> dict:
    """Build a Sparrow instance supporting both simple polygons and circles."""
    poly_rot = rotation or {"mode": "continuous"}
    items = []
    for i, piece in enumerate(problem.pieces):
        if piece.is_circle:
            shape_pts = circumscribed_circle_polygon(piece.radius)
            item_rot = {"mode": "discrete", "angles": [0]}
        else:
            shape_pts = piece.vertices.tolist()
            item_rot = copy.deepcopy(poly_rot)
        items.append({
            "id": i,
            "demand": piece.quantity * n,
            "orientation": {"rotation": item_rot},
            "shape": {"type": "simple_polygon", "data": shape_pts},
        })
    return {
        "name": name,
        "items": items,
        "strip_height": float(problem.W) + 2.0 * EDGE_SHIFT,
        "min_item_separation": MIN_ITEM_SEPARATION,
    }


def from_sparrow_extended(problem: Problem, ext_output: dict) -> list[Placement]:
    """Convert Sparrow ExtSPOutput to contest placements (polygons + exact circle centers)."""
    height = ext_output.get("strip_height", ext_output.get("instance", {}).get("strip_height"))
    if height is None:
        raise ValueError("sparrow output missing strip_height")
    shift = (float(height) - problem.W) / 2.0

    by_type: dict[int, list[dict]] = defaultdict(list)
    for pi in ext_output["solution"]["layout"]["placed_items"]:
        by_type[int(pi["item_id"])].append(pi["transformation"])

    n = min(len(by_type[i]) // p.quantity for i, p in enumerate(problem.pieces))
    out: list[Placement] = []
    for i, piece in enumerate(problem.pieces):
        for k, t in enumerate(by_type[i][: n * piece.quantity]):
            tx, ty = t["translation"]
            out.append(place(piece, k // piece.quantity + 1, math.radians(t["rotation"]),
                             tx - shift, ty - shift))
    out.sort(key=lambda pl: pl.set_id)
    return out


def placement_bbox(piece: Piece, pl: Placement) -> tuple[float, float, float, float]:
    """Return (min_x, min_y, max_x, max_y) of a placed polygon or circle."""
    if piece.is_circle:
        cx, cy = pl.center
        r = piece.radius
        return cx - r, cy - r, cx + r, cy + r
    v = np.asarray(pl.vertices, dtype=np.float64)
    return float(v[:, 0].min()), float(v[:, 1].min()), float(v[:, 0].max()), float(v[:, 1].max())


def crop_to_L(problem: Problem, placements: list[Placement]) -> list[Placement]:
    """Keep pieces strictly inside [0, L] x [0, W] and reassemble complete sets."""
    kept: dict[str, list[Placement]] = defaultdict(list)
    for pl in placements:
        piece = problem.by_id[pl.piece_id]
        x0, y0, x1, y1 = placement_bbox(piece, pl)
        if x0 >= -EPS and y0 >= -EPS and x1 <= problem.L + EPS and y1 <= problem.W + EPS:
            kept[pl.piece_id].append(pl)

    n = min(len(kept[p.id]) // p.quantity for p in problem.pieces)
    if n <= 0:
        return []
    out: list[Placement] = []
    for piece in problem.pieces:
        ordered = sorted(kept[piece.id], key=lambda pl: placement_bbox(piece, pl)[2])
        for k, pl in enumerate(ordered[: n * piece.quantity]):
            out.append(Placement(k // piece.quantity + 1, pl.piece_id, pl.vertices, pl.center))
    out.sort(key=lambda pl: pl.set_id)
    return out


def run_sparrow_controlled(
    instance: dict,
    workdir: Path,
    seconds: int,
    seed: int = 1,
    threads: int = 4,
    timeout: float | None = None,
) -> dict:
    """Run Sparrow binary with fixed RAYON_NUM_THREADS for reproducible benchmarking."""
    wd = workdir.resolve()
    wd.mkdir(parents=True, exist_ok=True)
    inp, out = wd / "sparrow_in.json", wd / "sparrow_out.json"
    inp.write_text(json.dumps(instance), encoding="utf-8")
    env = os.environ.copy()
    env["RAYON_NUM_THREADS"] = str(max(1, int(threads)))
    cmd = [str(solver_exe()), str(inp), str(max(1, int(seconds))), str(int(seed)), str(out)]
    res = subprocess.run(cmd, cwd=wd, env=env, stdout=subprocess.DEVNULL,
                         stderr=subprocess.PIPE, text=True, timeout=timeout)
    if res.returncode != 0:
        raise RuntimeError(f"sparrow exited {res.returncode}: {res.stderr.strip()[-1000:]}")
    return json.loads(out.read_text(encoding="utf-8"))


__all__ = [
    "circumscribed_circle_polygon",
    "crop_to_L",
    "from_sparrow_extended",
    "placement_bbox",
    "run_sparrow_controlled",
    "to_sparrow_extended",
]
