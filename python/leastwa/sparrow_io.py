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

REPO = Path(__file__).resolve().parents[2]


def solver_exe() -> Path:
    env = os.environ.get("LEASTWA_SOLVER")
    if env:
        return Path(env)
    name = "nesting-solver.exe" if os.name == "nt" else "nesting-solver"
    return REPO / "target" / "release" / name


def to_sparrow(problem: Problem, n: int, name: str = "instance") -> dict:
    """Strip-packing instance with demand = quantity * n and strip height W."""
    items = []
    for i, p in enumerate(problem.pieces):
        if p.is_circle:
            raise NotImplementedError("circles are not supported yet (task B2)")
        items.append({
            "id": i,
            "demand": p.quantity * n,
            "orientation": {"rotation": {"mode": "continuous"}},
            "shape": {"type": "simple_polygon", "data": p.vertices.tolist()},
        })
    return {"name": name, "items": items, "strip_height": float(problem.W),
            "min_item_separation": MIN_ITEM_SEPARATION}


def from_sparrow(problem: Problem, ext_output: dict) -> list[Placement]:
    """Sparrow's ExtSPOutput -> contest placements, complete sets only.

    The k-th copy of piece type i goes to set k // quantity + 1; sets beyond the
    number of complete sets are dropped."""
    by_type = defaultdict(list)
    for pi in ext_output["solution"]["layout"]["placed_items"]:
        by_type[int(pi["item_id"])].append(pi["transformation"])
    n = min(len(by_type[i]) // p.quantity for i, p in enumerate(problem.pieces))
    out = []
    for i, piece in enumerate(problem.pieces):
        for k, t in enumerate(by_type[i][: n * piece.quantity]):
            tx, ty = t["translation"]
            out.append(place(piece, k // piece.quantity + 1, math.radians(t["rotation"]), tx, ty))
    out.sort(key=lambda p: p.set_id)
    return out


def strip_length(ext_output: dict) -> float:
    return float(ext_output["solution"]["strip_width"])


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
