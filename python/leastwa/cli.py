"""Command line: python -m leastwa {check, convert, smoke} ...

  check   <problem.json> <solution.json>          exact checker, prints a JSON report
  convert <problem.json> <sparrow_out.json> <out>  sparrow output -> contest solution
  smoke   [problem.json] [--n N] [--seconds S]     sparrow -> convert -> check on one file
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

from .checker import check
from .problem import load_problem
from .solution import load_solution, write_solution
from .solver import DEFAULT_TIME_LIMIT, solve
from .sparrow_io import (REPO, from_sparrow, run_sparrow, solver_exe, strip_length, to_sparrow,
                         used_length)


def data_dir() -> Path:
    return Path(os.environ.get("LEASTWA_DATA", REPO.parent / "data" / "ITHackathon" / "train"))


def resolve_problem(arg: str | None) -> Path:
    """A path, or a bare train index like 4 / 000004 / set_000004."""
    if arg is None:
        arg = "0"
    p = Path(arg)
    if p.exists():
        return p
    digits = arg.removeprefix("set_").removesuffix(".json")
    if digits.isdigit():
        return data_dir() / f"set_{int(digits):06d}.json"
    raise SystemExit(f"problem file not found: {arg}")


def cmd_check(a) -> int:
    prob = load_problem(a.problem)
    for w in prob.warnings:
        print(f"warning: {w}", file=sys.stderr)
    try:
        sol = load_solution(a.solution)
    except (OSError, ValueError) as e:  # missing file or not JSON: invalid, not a crash
        sol = None
        print(f"cannot read solution: {e}", file=sys.stderr)
    rep = check(prob, sol)
    print(json.dumps(rep.to_dict(max_errors=a.max_errors), indent=1))
    return 0 if rep.valid else 1


def cmd_convert(a) -> int:
    prob = load_problem(a.problem)
    with open(a.sparrow_output, encoding="utf-8") as f:
        placements = from_sparrow(prob, json.load(f))
    write_solution(placements, a.output)
    rep = check(prob, load_solution(a.output))
    print(f"wrote {a.output}: n={rep.n} valid={rep.valid} errors={rep.to_dict()['error_types']}")
    return 0 if rep.valid else 1


def smoke(problem_path: Path, n: int | None, seconds: int, seed: int,
          workdir: Path | None = None) -> dict:
    t0 = time.perf_counter()
    prob = load_problem(problem_path)
    n = n or max(1, math.floor(0.6 * prob.area_bound))
    wd = workdir or Path(tempfile.mkdtemp(prefix="leastwa_smoke_"))
    ext = run_sparrow(to_sparrow(prob, n, problem_path.stem), wd, seconds, seed)
    placements = from_sparrow(prob, ext)
    write_solution(placements, wd / "solution.json")
    rep = check(prob, load_solution(wd / "solution.json"))
    ok = rep.valid and rep.n == n
    return {"file": problem_path.name, "n": n, "ok": ok, "valid": rep.valid,
            "n_checked": rep.n, "strip_length": round(strip_length(ext), 3),
            "used_length": round(used_length(prob, ext), 3),
            "fits_L": used_length(prob, ext) <= prob.L, "min_gap": rep.min_gap,
            "errors": rep.to_dict()["error_types"], "check_s": rep.timings["total_s"],
            "wall_s": round(time.perf_counter() - t0, 2), "solution": str(wd / "solution.json")}


def cmd_smoke(a) -> int:
    if not solver_exe().exists():
        print(f"solver binary not found: {solver_exe()} (run scripts/setup.ps1)", file=sys.stderr)
        return 2
    r = smoke(resolve_problem(a.problem), a.n, a.seconds, a.seed,
              Path(a.workdir) if a.workdir else None)
    print(json.dumps(r))
    print("ĐẠT" if r["ok"] else "KHÔNG ĐẠT")
    return 0 if r["ok"] else 1


def cmd_solve(a) -> int:
    if not solver_exe().exists():
        print(f"solver binary not found: {solver_exe()} (run scripts/setup.ps1)", file=sys.stderr)
        return 2
    prob_path = resolve_problem(a.problem)
    prob = load_problem(prob_path)
    res = solve(
        prob,
        time_limit=a.seconds,
        seed=a.seed,
        workdir=Path(a.workdir) if a.workdir else None,
        circle_sides=a.circle_sides,
        name=prob_path.stem,
    )
    if a.output:
        write_solution(res.placements, a.output)
    out = {"file": prob_path.name, **res.to_dict(include_placements=a.stdout_solution)}
    if a.output:
        out["output"] = str(Path(a.output))
    print(json.dumps(out))
    return 0 if res.valid else 1


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="leastwa")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="exact contest checker")
    c.add_argument("problem")
    c.add_argument("solution")
    c.add_argument("--max-errors", type=int, default=50)
    c.set_defaults(func=cmd_check)
    v = sub.add_parser("convert", help="sparrow output -> contest solution")
    v.add_argument("problem")
    v.add_argument("sparrow_output")
    v.add_argument("output")
    v.set_defaults(func=cmd_convert)
    s = sub.add_parser("smoke", help="sparrow -> convert -> check on one file")
    s.add_argument("problem", nargs="?", help="path or train index (default 0)")
    s.add_argument("--n", type=int, help="number of sets (default floor(0.6 * area bound))")
    s.add_argument("--seconds", type=int, default=10)
    s.add_argument("--seed", type=int, default=1)
    s.add_argument("--workdir")
    s.set_defaults(func=cmd_smoke)
    sv = sub.add_parser("solve", help="full group B solver: problem JSON -> solution JSON")
    sv.add_argument("problem", nargs="?", help="path or train index (default 0)")
    sv.add_argument("-o", "--output", help="write contest solution JSON to this path")
    sv.add_argument("--seconds", type=float, default=DEFAULT_TIME_LIMIT,
                    help=f"hard wall-clock budget in seconds (default {DEFAULT_TIME_LIMIT})")
    sv.add_argument("--seed", type=int, default=1)
    sv.add_argument("--circle-sides", type=int, default=48)
    sv.add_argument("--workdir")
    sv.add_argument("--stdout-solution", action="store_true",
                    help="include placements in JSON printed to stdout")
    sv.set_defaults(func=cmd_solve)
    a = ap.parse_args(argv)
    return a.func(a)


if __name__ == "__main__":
    raise SystemExit(main())
