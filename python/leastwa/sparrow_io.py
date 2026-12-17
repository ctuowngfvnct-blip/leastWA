"""Bridge between the contest format and sparrow's strip-packing JSON.

Minimal version for group A (smoke test, checker validation). Group B extends it
(circles -> circumscribed polygons, time budget, outer search over n).
"""
from __future__ import annotations

import copy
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



def to_sparrow(
    problem: Problem,
    n: int,
    name: str = "instance",
    rotation: dict | None = None,
) -> dict:
    """Build a Sparrow strip-packing instance.

    rotation supports continuous, discrete and stepped modes.
    Defaults to continuous to preserve existing behavior.
    """
    if rotation is None:
        rotation = {"mode": "continuous"}

    items = []
    for i, p in enumerate(problem.pieces):
        if p.is_circle:
            raise NotImplementedError("circles are not supported yet (task B2)")
        items.append({
            "id": i,
            "demand": p.quantity * n,
            "orientation": {"rotation": copy.deepcopy(rotation)},
            "shape": {"type": "simple_polygon", "data": p.vertices.tolist()},
        })

    return {
        "name": name,
        "items": items,
        "strip_height": float(problem.W) + 2 * EDGE_SHIFT,
        "min_item_separation": MIN_ITEM_SEPARATION,
    }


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
