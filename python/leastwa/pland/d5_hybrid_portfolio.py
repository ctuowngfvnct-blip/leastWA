"""Plan D5: Hybrid Portfolio Solver (D1 Guard + D3 Floor + Targeted Sparrow + Compaction)."""

from __future__ import annotations

import math
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from ..checker import check
from ..problem import Problem
from ..solution import Placement
from .d1_tight_bounds import BoundReport, compute_bounds
from .d3_periodic_tiling import solve_d3_periodic_tiling
from .d5_compaction import compact_layout_left, try_tail_squeeze
from .sparrow_bridge import (
    crop_to_L,
    from_sparrow_extended,
    placement_bbox,
    run_sparrow_controlled,
    to_sparrow_extended,
)

SAFETY_MARGIN_S = 2.0
HARD_CAP_CEILING_S = 110.0


@dataclass(frozen=True)
class _BestLayout:
    pl: list[Placement]
    n: int
    used_x: float


def _used_x(problem: Problem, placements: list[Placement]) -> float:
    return max((placement_bbox(problem.by_id[p.piece_id], p)[2] for p in placements), default=float("inf"))


def _pick_better(cur: _BestLayout, cand_pl: list[Placement], cand_n: int, cand_ux: float) -> _BestLayout:
    if cand_n > cur.n or (cand_n == cur.n and cand_ux < cur.used_x - 1e-6):
        return _BestLayout(cand_pl, cand_n, cand_ux)
    return cur


def _sparrow_try(
    problem: Problem, n_target: int, req_secs: int, seed: int,
    wd: Path, threads: int, hard_cap: float, t0: float,
) -> tuple[list[Placement], int, float]:
    rem_hard = hard_cap - (time.perf_counter() - t0)
    secs = min(int(req_secs), int(rem_hard - 1.5))
    if n_target <= 0 or rem_hard < 3.0 or secs < 1:
        return [], 0, float("inf")
    try:
        inst = to_sparrow_extended(problem, n_target, f"d5_n{n_target}")
        ext = run_sparrow_controlled(inst, wd, secs, seed=seed, threads=threads, timeout=max(2.0, rem_hard + 1.0))
        pls = from_sparrow_extended(problem, ext)
    except (subprocess.TimeoutExpired, RuntimeError, OSError, ValueError):
        return [], 0, float("inf")
    rep = check(problem, pls)
    if rep.valid and rep.n >= n_target:
        return pls, rep.n, _used_x(problem, pls)
    cropped = crop_to_L(problem, pls)
    crep = check(problem, cropped)
    return (cropped, crep.n, _used_x(problem, cropped)) if (crep.valid and crep.n > 0) else ([], 0, float("inf"))


def _run_step(
    problem: Problem, best: _BestLayout, n_target: int, req_secs: int,
    seed: int, wd: Path, threads: int, hard_cap: float, t0: float, label: str,
) -> tuple[_BestLayout, str]:
    pls, got_n, got_ux = _sparrow_try(problem, n_target, req_secs, seed, wd, threads, hard_cap, t0)
    nxt = _pick_better(best, pls, got_n, got_ux)
    return nxt, f"{label}({n_target}->{got_n})"


def _phase2_global(
    problem: Problem, bound: BoundReport, best: _BestLayout,
    budget_s: float, seed: int, threads: int, root: Path, hard_cap: float, t0: float,
) -> tuple[_BestLayout, list[str]]:
    notes: list[str] = []
    rem = hard_cap - (time.perf_counter() - t0) - SAFETY_MARGIN_S
    if best.n == 0 and rem >= 3.0:
        n_probe = max(1, min(bound.tight_bound, math.floor(0.70 * bound.area_bound_real)))
        sec_p = max(1, int(rem * 0.50)) if (budget_s >= 60.0 and rem >= 20.0) else max(1, int(rem))
        best, tag = _run_step(problem, best, n_probe, sec_p, seed + 5, root / "probe", threads, hard_cap, t0, "p2_probe")
        notes.append(tag)
        rem = hard_cap - (time.perf_counter() - t0) - SAFETY_MARGIN_S

    if best.n >= bound.tight_bound or rem < 3.5:
        return best, notes
    target_n = min(bound.tight_bound, best.n + 1)
    if budget_s >= 60.0 and rem >= 24.0:
        best, tag1 = _run_step(problem, best, target_n, max(1, int(rem * 0.58)), seed + 10, root / "leap1", threads, hard_cap, t0, "p2_s1")
        notes.append(tag1)
        rem2 = hard_cap - (time.perf_counter() - t0) - SAFETY_MARGIN_S
        if best.n >= target_n and best.n < bound.tight_bound and rem2 >= 12.0:
            sec2 = max(1, int(rem2 - 6.0)) if rem2 >= 20.0 else max(1, int(rem2))
            best, tag2 = _run_step(problem, best, best.n + 1, sec2, seed + 20, root / "leap2", threads, hard_cap, t0, "p2_leap")
            notes.append(tag2)
        elif best.n < target_n and rem2 >= 10.0:
            sec2 = max(1, int(rem2 - 6.0)) if rem2 >= 20.0 else max(1, int(rem2))
            best, tag2 = _run_step(problem, best, target_n, sec2, seed + 77, root / "retry", threads, hard_cap, t0, "p2_retry")
            notes.append(tag2)
    else:
        best, tag = _run_step(problem, best, target_n, max(1, int(rem)), seed + 10, root / "leap1", threads, hard_cap, t0, "p2_short")
        notes.append(tag)
    return best, notes


def _phase3_polish(
    problem: Problem, bound: BoundReport, best: _BestLayout,
    seed: int, threads: int, root: Path, hard_cap: float, t0: float,
) -> tuple[_BestLayout, list[str]]:
    notes: list[str] = []
    if not best.pl or best.n >= bound.tight_bound:
        return best, notes
    now = time.perf_counter()
    if hard_cap - (now - t0) >= 5.5:
        comp_deadline = min(now + 4.0, t0 + hard_cap - 4.0)
        comp = compact_layout_left(problem, best.pl, deadline=comp_deadline)
        crep = check(problem, comp)
        if crep.valid:
            c_ux = _used_x(problem, comp)
            if _pick_better(best, comp, crep.n, c_ux) is not best:
                best = _BestLayout(comp, crep.n, c_ux)
                notes.append(f"p3_compact(u={c_ux:.0f})")
    rem_ts = hard_cap - (time.perf_counter() - t0) - 1.5
    if rem_ts >= 3.5 and best.n < bound.tight_bound:
        squeezed, ok = try_tail_squeeze(problem, best.pl, rem_ts, seed + 99, root / "tail", threads)
        if ok:
            srep = check(problem, squeezed)
            if srep.valid and srep.n > best.n:
                best = _BestLayout(squeezed, srep.n, _used_x(problem, squeezed))
                notes.append(f"p3_squeeze(n={srep.n})")
    return best, notes


def solve_d5_hybrid_portfolio(
    problem: Problem, budget_s: float = 105.0, seed: int = 1, threads: int = 4,
) -> tuple[list[Placement], str]:
    """Solve via D1 Guard -> D3 Periodic Floor -> Global Sparrow Leap -> Compaction/Tail Squeeze."""
    t0 = time.perf_counter()
    bound = compute_bounds(problem)
    if bound.tight_bound <= 0:
        return [], "tight_bound=0"

    d3_budget = min(18.0, budget_s * 0.22) if budget_s >= 60.0 else min(13.0, budget_s * 0.45)
    pl_d3, tag_d3 = solve_d3_periodic_tiling(problem, budget_s=d3_budget, seed=seed, threads=threads)
    rep_d3 = check(problem, pl_d3)
    best = _BestLayout(pl_d3, rep_d3.n, _used_x(problem, pl_d3)) if (rep_d3.valid and rep_d3.n > 0) else _BestLayout([], 0, float("inf"))
    if best.n >= bound.tight_bound:
        return best.pl, f"d3_optimal(n={best.n})"

    hard_cap = min(budget_s, HARD_CAP_CEILING_S)
    notes = [f"d3={best.n}({tag_d3})"]
    with tempfile.TemporaryDirectory(prefix="leastwa_d5_") as tmp:
        root = Path(tmp)
        best, p2_notes = _phase2_global(problem, bound, best, budget_s, seed, threads, root, hard_cap, t0)
        notes.extend(p2_notes)
        best, p3_notes = _phase3_polish(problem, bound, best, seed, threads, root, hard_cap, t0)
        notes.extend(p3_notes)

    final_rep = check(problem, best.pl) if best.pl else None
    if final_rep is None or not final_rep.valid or final_rep.n <= 0:
        return [], " | ".join([*notes, "empty"])
    return best.pl, " | ".join(notes)
