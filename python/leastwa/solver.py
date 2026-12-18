"""Group B solver pipeline: never-zero-score wrapper around sparrow.

B1: contest Problem -> sparrow instance (min_item_separation = 1.01) & run_sparrow
B2: circles -> circumscribed regular polygon (32-64 sides) -> center
B3: original-vertex transform + crop-at-L fallback + rollback to best checker-verified n
B4: outer search over n (safe probe ~0.76 * area_bound, then predicted n, hard cap ~105 s)
"""

from __future__ import annotations

import math
import subprocess
import tempfile
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .checker import CheckReport, check
from .problem import Problem
from .solution import Placement
from .sparrow_io import (
    DEFAULT_CIRCLE_SIDES,
    crop_to_L,
    from_sparrow,
    run_sparrow,
    to_sparrow,
    used_length,
)

DEFAULT_TIME_LIMIT = 105.0
SAFE_PROBE_RATIO = 0.76
MIN_RUN_BUDGET_S = 3.0
RESERVE_BUFFER_S = 2.5


@dataclass
class SolveResult:
    n: int
    WA: float
    utilization: float
    valid: bool
    wall_s: float
    placements: list[Placement] = field(default_factory=list)
    report: CheckReport | None = None
    history: list[dict] = field(default_factory=list)

    def solution_dict(self) -> dict:
        return {"placements": [p.to_dict() for p in self.placements]}

    def to_dict(self, include_placements: bool = False) -> dict:
        d = {
            "n": self.n,
            "WA": self.WA,
            "utilization": round(self.utilization, 6),
            "valid": self.valid,
            "wall_s": round(self.wall_s, 3),
            "min_gap": self.report.min_gap if self.report else None,
            "history": self.history,
        }
        if include_placements:
            d["placements"] = [p.to_dict() for p in self.placements]
        return d


def _empty_result(problem: Problem, wall_s: float, history: list[dict]) -> SolveResult:
    rep = check(problem, [])
    return SolveResult(
        n=0,
        WA=problem.waste(0),
        utilization=0.0,
        valid=rep.valid,
        wall_s=wall_s,
        placements=[],
        report=rep,
        history=history,
    )


def solve(
    problem: Problem,
    time_limit: float = DEFAULT_TIME_LIMIT,
    seed: int = 1,
    workdir: str | Path | None = None,
    exe: str | Path | None = None,
    circle_sides: int = DEFAULT_CIRCLE_SIDES,
    name: str = "instance",
) -> SolveResult:
    """Solve `problem` within `time_limit` seconds, returning a checker-verified layout."""
    t0 = time.perf_counter()
    deadline = t0 + max(1.0, float(time_limit))
    n_ub = math.floor(problem.area_bound)
    history: list[dict] = []

    if n_ub < 1:
        return _empty_result(problem, time.perf_counter() - t0, history)

    if workdir is None:
        tmp = tempfile.TemporaryDirectory(prefix="leastwa_solve_")
        wd = Path(tmp.name)
    else:
        tmp = None
        wd = Path(workdir).resolve()
        wd.mkdir(parents=True, exist_ok=True)

    best_n = 0
    best_placements: list[Placement] = []
    best_report: CheckReport | None = None
    tried: set[int] = set()

    def _run_probe(n_try: int, alloc_secs: float, tag: str) -> tuple[float | None, int]:
        nonlocal best_n, best_placements, best_report
        tried.add(n_try)
        rem = deadline - time.perf_counter()
        if rem < MIN_RUN_BUDGET_S:
            return None, 0

        run_secs = max(1, min(int(alloc_secs), int(max(1.0, rem - RESERVE_BUFFER_S))))
        sub_timeout = max(1.5, rem - 0.5)
        probe_t0 = time.perf_counter()
        ulen: float | None = None
        cropped = False
        err_msg: str | None = None
        rep: CheckReport | None = None
        placements: list[Placement] = []

        try:
            inst = to_sparrow(problem, n_try, name=f"{name}_{tag}", circle_sides=circle_sides)
            ext = run_sparrow(
                inst,
                wd / tag,
                seconds=run_secs,
                seed=seed,
                exe=exe,
                timeout=sub_timeout,
            )
            ulen = used_length(problem, ext)
            placements = from_sparrow(problem, ext)
            rep = check(problem, placements)

            if (not rep.valid or rep.n == 0) and placements:
                cropped_pl = crop_to_L(problem, placements)
                if cropped_pl:
                    rep_c = check(problem, cropped_pl)
                    if rep_c.valid and rep_c.n > 0:
                        placements = cropped_pl
                        rep = rep_c
                        cropped = True
        except (subprocess.TimeoutExpired, RuntimeError, ValueError, OSError) as exc:
            err_msg = str(exc)

        if rep is not None and rep.valid and rep.n > best_n:
            best_n = rep.n
            best_placements = placements
            best_report = rep

        entry = {
            "tag": tag,
            "n_target": n_try,
            "seconds": run_secs,
            "used_length": round(ulen, 3) if ulen is not None else None,
            "fits_L": (ulen <= problem.L) if ulen is not None else False,
            "n_checked": rep.n if rep is not None else 0,
            "valid": rep.valid if rep is not None else False,
            "cropped": cropped,
            "wall_s": round(time.perf_counter() - probe_t0, 3),
        }
        if err_msg is not None:
            entry["error"] = err_msg[:300]
        history.append(entry)
        return ulen, (rep.n if rep is not None and rep.valid else 0)

    try:
        # 1. Safe initial probe (~0.76 * area_bound)
        n0 = max(1, min(n_ub, math.floor(SAFE_PROBE_RATIO * problem.area_bound)))
        rem = deadline - time.perf_counter()
        probe0_secs = min(25.0, max(3.0, rem * 0.25))
        last_n = n0
        last_ulen, _ = _run_probe(n0, probe0_secs, f"probe0_n{n0}")

        # 2. Fallback halving if safe probe still yielded 0 valid sets
        curr = n0
        while best_n == 0 and curr > 1 and (deadline - time.perf_counter()) > MIN_RUN_BUDGET_S:
            curr = max(1, curr // 2)
            if curr in tried:
                break
            rem = deadline - time.perf_counter()
            last_n = curr
            last_ulen, _ = _run_probe(curr, min(15.0, max(2.0, rem * 0.4)), f"fallback_n{curr}")

        # 3. Predicted n based on used_length, then greedy +1 if time remains
        while (deadline - time.perf_counter()) > (MIN_RUN_BUDGET_S + 1.0) and best_n < n_ub:
            if last_ulen is not None and last_ulen > 0:
                n_pred = math.floor(problem.L * last_n / last_ulen)
            else:
                n_pred = best_n + 1
            n_pred = max(1, min(n_ub, n_pred))
            if best_n > 0 and n_pred <= best_n:
                n_pred = min(n_ub, best_n + 1)

            if n_pred in tried:
                # Pick next untried step above best_n if available
                if best_n + 1 <= n_ub and (best_n + 1) not in tried:
                    n_pred = best_n + 1
                else:
                    break

            rem = deadline - time.perf_counter()
            alloc = max(1.0, rem - RESERVE_BUFFER_S)
            last_n = n_pred
            last_ulen, _ = _run_probe(n_pred, alloc, f"pred_n{n_pred}")

            # Stop if we couldn't fit and didn't improve, unless there's enough time for best_n + 1
            if best_n < n_pred and best_n + 1 not in tried and (deadline - time.perf_counter()) > 6.0:
                continue
            if best_n >= n_pred and best_n < n_ub and (deadline - time.perf_counter()) > 6.0:
                continue
            break
    finally:
        if tmp is not None:
            tmp.cleanup()

    wall_s = time.perf_counter() - t0
    if best_report is None:
        return _empty_result(problem, wall_s, history)

    return SolveResult(
        n=best_n,
        WA=best_report.WA,
        utilization=best_report.utilization,
        valid=True,
        wall_s=wall_s,
        placements=best_placements,
        report=best_report,
        history=history,
    )
