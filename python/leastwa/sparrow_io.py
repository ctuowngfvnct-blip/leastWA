"""Bridge between the contest format and sparrow's strip-packing JSON.

Minimal version for group A (smoke test, checker validation). Group B extends it
(circles -> circumscribed polygons, time budget, outer search over n).
"""

from __future__ import annotations

import json
import math
import os
import subprocess
from collections import defaultdict
from pathlib import Path

from .problem import Problem
from .solution import Placement, place

MIN_ITEM_SEPARATION = 1.01  # 1 mm gap + 0.01 safety margin for sparrow's f32 math

# jagua-rs keeps every piece MIN_ITEM_SEPARATION away from the strip edges too (it inflates
# items and deflates the strip by half of it each), but the contest needs no gap at the
# sheet edge. So the strip is made 2 * EDGE_SHIFT taller and the layout is moved back by
# EDGE_SHIFT in x and y: pieces still keep EDGE_MARGIN (f32 safety) from every edge.
EDGE_MARGIN = 0.01
EDGE_SHIFT = MIN_ITEM_SEPARATION - EDGE_MARGIN

REPO = Path(__file__).resolve().parents[2]


def solver_exe() -> Path:
    env = os.environ.get("LEASTWA_SOLVER")
    if env:
        return Path(env)
    name = "nesting-solver.exe" if os.name == "nt" else "nesting-solver"
    return REPO / "target" / "release" / name


DEFAULT_CIRCLE_SIDES = 48


def circle_polygon_vertices(radius: float, sides: int = DEFAULT_CIRCLE_SIDES) -> list[list[float]]:
    """Regular circumscribed polygon (apothem = radius) centered at (0, 0), CCW."""
    if sides < 3:
        raise ValueError("circle polygon needs at least 3 sides")
    r_outer = float(radius) / math.cos(math.pi / sides)
    return [
        [r_outer * math.cos(2.0 * math.pi * k / sides),
         r_outer * math.sin(2.0 * math.pi * k / sides)]
        for k in range(sides)
    ]


def to_sparrow(problem: Problem, n: int, name: str = "instance",
               circle_sides: int = DEFAULT_CIRCLE_SIDES) -> dict:
    """Strip-packing instance with demand = quantity * n and strip height W + 2 * EDGE_SHIFT."""
    items = []
    for i, p in enumerate(problem.pieces):
        if p.is_circle:
            shape_data = circle_polygon_vertices(p.radius, circle_sides)
            orientation = {"rotation": {"mode": "discrete", "angles": [0.0]}}
        else:
            shape_data = p.vertices.tolist()
            orientation = {"rotation": {"mode": "continuous"}}
        items.append({
            "id": i,
            "demand": p.quantity * n,
            "orientation": orientation,
            "shape": {"type": "simple_polygon", "data": shape_data},
        })
    return {"name": name, "items": items, "strip_height": float(problem.W) + 2 * EDGE_SHIFT,
            "min_item_separation": MIN_ITEM_SEPARATION}


def from_sparrow(problem: Problem, ext_output: dict) -> list[Placement]:
    """Sparrow's ExtSPOutput -> contest placements, complete sets only.

    The k-th copy of piece type i goes to set k // quantity + 1; sets beyond the
    number of complete sets are dropped. The layout is moved by -shift in x and y, where
    shift = (strip_height - W) / 2 is read from the instance (EDGE_SHIFT for to_sparrow's)."""
    shift = _edge_shift(problem, ext_output)
    by_type = defaultdict(list)
    for pi in ext_output["solution"]["layout"]["placed_items"]:
        by_type[int(pi["item_id"])].append(pi["transformation"])
    n = min(len(by_type[i]) // p.quantity for i, p in enumerate(problem.pieces))
    out = []
    for i, piece in enumerate(problem.pieces):
        for k, t in enumerate(by_type[i][: n * piece.quantity]):
            tx, ty = t["translation"]
            out.append(place(piece, k // piece.quantity + 1, math.radians(t["rotation"]),
                             tx - shift, ty - shift))
    out.sort(key=lambda p: p.set_id)
    return out


def _inside_sheet(piece, pl: Placement, L: float, W: float) -> bool:
    if pl.center is not None:
        cx, cy = pl.center
        r = float(piece.radius)
        return cx - r >= 0.0 and cy - r >= 0.0 and cx + r <= L and cy + r <= W
    if pl.vertices is not None:
        v = pl.vertices
        return bool(
            v[:, 0].min() >= 0.0 and v[:, 1].min() >= 0.0
            and v[:, 0].max() <= L and v[:, 1].max() <= W
        )
    return False


def crop_to_L(problem: Problem, placements: list[Placement]) -> list[Placement]:
    """Keep only placements fully inside [0, L] x [0, W], form complete sets, reassign set_id."""
    kept_by_id: dict[str, list[Placement]] = defaultdict(list)
    for pl in placements:
        piece = problem.by_id.get(pl.piece_id)
        if piece is not None and _inside_sheet(piece, pl, problem.L, problem.W):
            kept_by_id[piece.id].append(pl)
    if not kept_by_id:
        return []
    n_kept = min(len(kept_by_id[p.id]) // p.quantity for p in problem.pieces)
    if n_kept <= 0:
        return []
    out: list[Placement] = []
    for piece in problem.pieces:
        for k, pl in enumerate(kept_by_id[piece.id][: n_kept * piece.quantity]):
            out.append(Placement(
                set_id=k // piece.quantity + 1,
                piece_id=piece.id,
                vertices=pl.vertices,
                center=pl.center,
            ))
    out.sort(key=lambda p: p.set_id)
    return out


def strip_length(ext_output: dict) -> float:
    """Strip length sparrow reports (includes the edge allowance at both ends)."""
    return float(ext_output["solution"]["strip_width"])


def _edge_shift(problem: Problem, ext_output: dict) -> float:
    # ExtSPOutput flattens the instance: strip_height sits at the top level
    height = ext_output.get("strip_height", ext_output.get("instance", {}).get("strip_height"))
    if height is None:
        raise ValueError("sparrow output has no strip_height: cannot tell the edge shift")
    return (float(height) - problem.W) / 2


def used_length(problem: Problem, ext_output: dict) -> float:
    """Sheet length the converted layout needs: compare this with L, not strip_length."""
    return strip_length(ext_output) - 2 * _edge_shift(problem, ext_output)


def run_sparrow(instance: dict, workdir: str | Path, seconds: int, seed: int = 1,
                exe: str | Path | None = None, timeout: float | None = None) -> dict:
    """Write the instance, run the solver binary, return its ExtSPOutput."""
    wd = Path(workdir).resolve()
    wd.mkdir(parents=True, exist_ok=True)
    inp, out = wd / "sparrow_in.json", wd / "sparrow_out.json"
    inp.write_text(json.dumps(instance), encoding="utf-8")
    r = subprocess.run([str(exe or solver_exe()), str(inp), str(int(seconds)), str(seed), str(out)],
                       cwd=wd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
                       timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError(f"solver exited with {r.returncode}: {r.stderr.strip()[-2000:]}")
    with open(out, encoding="utf-8") as f:
        return json.load(f)
