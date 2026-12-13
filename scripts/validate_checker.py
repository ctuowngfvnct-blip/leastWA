"""A2 validation: run the checker on real sparrow layouts and on deliberately broken ones.

usage: python scripts/validate_checker.py [--files 20] [--seconds 20] [--jobs 3] [--ratio 0.76]
                                          [--reference ../benchmark/check.py] [--out runs/validate]

For each of the first --files train files (spread over the 1000), sparrow packs
floor(ratio * area bound) sets; the layout is converted to the contest format and checked.
If the prototype reference checker exists, its verdict on sparrow's own output is compared
(gap violations, min gap, fits in L / W). Then five broken copies of one layout must be
caught with the right error type. Exit code 0 only if everything agrees.
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import shapely
import shapely.ops

from leastwa import check, load_problem, load_solution
from leastwa.cli import data_dir
from leastwa.solution import write_solution
from leastwa.sparrow_io import REPO, from_sparrow, run_sparrow, to_sparrow


def run_one(path: Path, seconds: int, ratio: float, out: Path) -> dict:
    prob = load_problem(path)
    n = max(1, math.floor(ratio * prob.area_bound))
    wd = out / path.stem
    run_sparrow(to_sparrow(prob, n, path.stem), wd, seconds)
    ext = json.loads((wd / "sparrow_out.json").read_text(encoding="utf-8"))
    write_solution(from_sparrow(prob, ext), wd / "solution.json")
    return {"file": path, "n": n, "wd": wd}


def reference(ref: Path, sparrow_out: Path) -> dict | None:
    if not ref.exists():
        return None
    r = subprocess.run([sys.executable, str(ref), str(sparrow_out)], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


def compare(job: dict, ref_path: Path) -> dict:
    prob = load_problem(job["file"])
    sol = load_solution(job["wd"] / "solution.json")
    t = time.perf_counter()
    rep = check(prob, sol)
    t = time.perf_counter() - t
    row = {"file": job["file"].stem, "n": job["n"], "pieces": rep.pieces, "valid": rep.valid,
           "errors": rep.to_dict()["error_types"], "min_gap": rep.min_gap, "check_s": round(t, 3)}
    ref = reference(ref_path, job["wd"] / "sparrow_out.json")
    V = np.concatenate([np.asarray(p["vertices"]) for p in sol["placements"] if "vertices" in p])
    lo, hi = V.min(axis=0), V.max(axis=0)
    row["edge_margin"] = float(min(lo[0], lo[1], prob.W - hi[1], prob.L - hi[0]))
    if ref is not None:
        # the reference reads sparrow's raw (unshifted) coordinates with W = 1500, so only
        # the shift-invariant gap results are compared
        ref_valid = ref["gap_violations"] == 0
        ours_gap = row["errors"].get("gap", 0)
        ref_gap = ref["gap_violations"]
        ref_min = ref["min_gap"] if math.isfinite(ref["min_gap"]) else None
        gap_ok = (rep.min_gap is None and ref_min is None) or (
            rep.min_gap is not None and ref_min is not None and abs(rep.min_gap - ref_min) < 1e-6)
        row.update(ref_valid=ref_valid, ref_gap=ref_gap, ref_min_gap=ref_min,
                   agree=(ref_gap == ours_gap) and gap_ok)
    return row


def broken_cases(prob, sol: dict) -> list[tuple[str, dict, str]]:
    """(name, solution, expected error type) built from a valid layout."""
    pl = sol["placements"]
    poly_idx = [i for i, p in enumerate(pl) if "vertices" in p]
    i0 = poly_idx[0]
    cases = []

    # 1. move a piece so it ends up 0.5 mm from its nearest neighbour
    s = copy.deepcopy(sol)
    geoms = [shapely.Polygon(p["vertices"]) for p in pl]
    a = np.array(geoms, dtype=object)
    d = shapely.distance(a[i0], a)
    d[i0] = np.inf
    j = int(np.argmin(d))
    pa, pb = shapely.ops.nearest_points(geoms[i0], geoms[j])
    v = np.array([pb.x - pa.x, pb.y - pa.y])
    shift = v / np.linalg.norm(v) * (d[j] - 0.5)
    s["placements"][i0]["vertices"] = (np.array(pl[i0]["vertices"]) + shift).tolist()
    cases.append(("gap_0.5mm", s, "gap"))

    # 2. mirror a piece in place (reflect x about its own centre)
    s = copy.deepcopy(sol)
    V = np.array(pl[i0]["vertices"])
    V[:, 0] = 2 * V[:, 0].mean() - V[:, 0]
    s["placements"][i0]["vertices"] = V.tolist()
    cases.append(("mirrored", s, "not_rigid"))

    # 3. drop one vertex
    s = copy.deepcopy(sol)
    s["placements"][i0]["vertices"] = pl[i0]["vertices"][:-1]
    cases.append(("missing_vertex", s, "vertex_count"))

    # 4. push the right-most piece past x = L
    s = copy.deepcopy(sol)
    k = max(poly_idx, key=lambda i: max(x for x, _ in pl[i]["vertices"]))
    xmax = max(x for x, _ in pl[k]["vertices"])
    s["placements"][k]["vertices"] = [[x + (prob.L - xmax) + 0.01, y] for x, y in pl[k]["vertices"]]
    cases.append(("outside_sheet", s, "outside_sheet"))

    # 5. remove one piece from a set
    s = copy.deepcopy(sol)
    del s["placements"][i0]
    cases.append(("incomplete_set", s, "incomplete_set"))
    return cases


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--files", type=int, default=20)
    ap.add_argument("--seconds", type=int, default=20)
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--ratio", type=float, default=0.76)
    ap.add_argument("--reference", default=str(REPO.parent / "benchmark" / "check.py"))
    ap.add_argument("--out", default=str(REPO / "runs" / "validate"))
    a = ap.parse_args()

    files = sorted(data_dir().glob("set_*.json"))
    step = max(1, len(files) // a.files)
    files = files[::step][: a.files]
    out = Path(a.out)
    with ThreadPoolExecutor(a.jobs) as ex:
        jobs = list(ex.map(lambda f: run_one(f, a.seconds, a.ratio, out), files))

    ref = Path(a.reference)
    rows = [compare(j, ref) for j in jobs]
    ok = True
    print(f"{'file':<12}{'n':>4}{'pieces':>7}  {'valid':<6}{'ref':<6}{'min_gap':>14}{'ref_min':>14}"
          f"{'edge':>8}{'check_s':>8}  errors")
    for r in rows:
        agree = r.get("agree")
        ok &= agree is not False and r["check_s"] < 1.0
        mg = f"{r['min_gap']:.9f}" if r["min_gap"] is not None else "-"
        rm = r.get("ref_min_gap")
        rm = f"{rm:.9f}" if rm is not None else "-"
        print(f"{r['file']:<12}{r['n']:>4}{r['pieces']:>7}  {str(r['valid']):<6}"
              f"{str(r.get('ref_valid', '-')):<6}{mg:>14}{rm:>14}{r['edge_margin']:>8.4f}{r['check_s']:>8}  "
              f"{r['errors'] or ''}{'' if agree is not False else '  <-- DISAGREE'}")
    if not ref.exists():
        print(f"(reference checker not found at {ref}; comparison skipped)")

    base = next((r for r in rows if r["valid"]), None)
    if base is None:
        print("no valid layout to break")
        return 1
    job = next(j for j in jobs if j["file"].stem == base["file"])
    prob = load_problem(job["file"])
    sol = load_solution(job["wd"] / "solution.json")
    print(f"\nbroken copies of {base['file']}:")
    for name, s, expected in broken_cases(prob, sol):
        rep = check(prob, s)
        got = rep.to_dict()["error_types"]
        hit = (not rep.valid) and rep.n == 0 and expected in got
        ok &= hit
        print(f"  {name:<16} expected {expected:<15} got {got}  {'OK' if hit else 'MISSED'}")

    print("\nĐẠT" if ok else "\nKHÔNG ĐẠT")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
