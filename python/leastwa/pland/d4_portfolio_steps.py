"""Plan D4: Phase 2/3 Sparrow search & bounded polish steps for AI Portfolio."""

from __future__ import annotations

import math
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from ..checker import check
from ..problem import Problem
from ..solution import Placement
from .d1_tight_bounds import BoundReport
from .d5_compaction import compact_layout_left, try_tail_squeeze
from .sparrow_bridge import (
    crop_to_L,
    from_sparrow_extended,
    placement_bbox,
    run_sparrow_controlled,
    to_sparrow_extended,
)

SAFETY_MARGIN_S = 2.0


@dataclass(frozen=True)
class BestLayout:
    """Immutable incumbent layout tracked across D4 portfolio phases."""

    pl: list[Placement]
    n: int
    used_x: float


def layout_used_x(problem: Problem, placements: list[Placement]) -> float:
    return max((placement_bbox(problem.by_id[p.piece_id], p)[2] for p in placements), default=float("inf"))


def pick_better_layout(cur: BestLayout, cand_pl: list[Placement], cand_n: int, cand_ux: float) -> BestLayout:
    return BestLayout(cand_pl, cand_n, cand_ux) if (cand_n > cur.n or (cand_n == cur.n and cand_ux < cur.used_x - 1e-6)) else cur


def d3_budget_seconds(budget_s: float, n_pred: int, p_global_gain: float, tight_bound: int) -> float:
    high_scale = n_pred >= 24 or tight_bound >= 28
    if budget_s >= 60.0:
        if high_scale:
            return min(26.0, budget_s * 0.26)
        return min(14.0, budget_s * 0.15) if p_global_gain >= 0.45 else min(20.0, budget_s * 0.22)
    if high_scale:
        return min(20.0, budget_s * 0.72)
    return min(10.0, budget_s * 0.38) if p_global_gain >= 0.45 else min(14.0, budget_s * 0.50)


def _sparrow_step(
    problem: Problem, best: BestLayout, n_target: int, req_secs: int,
    seed: int, wd: Path, threads: int, hard_cap: float, t0: float, label: str,
) -> tuple[BestLayout, str]:
    rem_hard = hard_cap - (time.perf_counter() - t0)
    secs = min(int(req_secs), int(rem_hard - 1.5))
    if n_target <= 0 or rem_hard < 3.0 or secs < 1:
        return best, f"{label}(skip)"
    try:
        inst = to_sparrow_extended(problem, n_target, f"d4_n{n_target}")
        ext = run_sparrow_controlled(inst, wd, secs, seed=seed, threads=threads, timeout=max(2.0, rem_hard + 1.0))
        pls = from_sparrow_extended(problem, ext)
    except (subprocess.TimeoutExpired, RuntimeError, OSError, ValueError):
        return best, f"{label}(err)"
    rep = check(problem, pls)
    if rep.valid and rep.n >= n_target:
        return pick_better_layout(best, pls, rep.n, layout_used_x(problem, pls)), f"{label}({n_target}->{rep.n})"
    cropped = crop_to_L(problem, pls)
    crep = check(problem, cropped)
    got_n = crep.n if (crep.valid and crep.n > 0) else 0
    nxt = pick_better_layout(best, cropped, got_n, layout_used_x(problem, cropped)) if got_n > 0 else best
    return nxt, f"{label}({n_target}->{got_n})"


def _phase2_two_stage(
    problem: Problem, bound: BoundReport, target_n: int, n_stretch: int, best: BestLayout,
    rem: float, seed: int, threads: int, root: Path, hard_cap: float, t0: float,
) -> tuple[BestLayout, list[str]]:
    best, tag1 = _sparrow_step(problem, best, target_n, max(1, int(rem * 0.58)), seed + 10, root / "leap1", threads, hard_cap, t0, "p2_s1")
    notes = [tag1]
    rem2 = hard_cap - (time.perf_counter() - t0) - SAFETY_MARGIN_S
    sec2 = max(1, int(rem2 - 6.0)) if rem2 >= 20.0 else max(1, int(rem2))
    if best.n < target_n and target_n > best.n + 1 and rem2 >= 12.0:
        best, t2 = _sparrow_step(problem, best, best.n + 1, sec2, seed + 30, root / "step", threads, hard_cap, t0, "p2_step")
        notes.append(t2)
    elif best.n >= target_n and best.n < min(bound.tight_bound, n_stretch) and rem2 >= 12.0:
        best, t2 = _sparrow_step(problem, best, best.n + 1, sec2, seed + 20, root / "leap2", threads, hard_cap, t0, "p2_leap")
        notes.append(t2)
    elif best.n < target_n and rem2 >= 10.0:
        best, t2 = _sparrow_step(problem, best, target_n, sec2, seed + 77, root / "retry", threads, hard_cap, t0, "p2_retry")
        notes.append(t2)
    return best, notes


def run_d4_phase2(
    problem: Problem, bound: BoundReport, n_pred: int, n_stretch: int, best: BestLayout,
    budget_s: float, seed: int, threads: int, root: Path, hard_cap: float, t0: float,
) -> tuple[BestLayout, list[str]]:
    notes: list[str] = []
    rem = hard_cap - (time.perf_counter() - t0) - SAFETY_MARGIN_S
    if best.n == 0 and rem >= 3.0:
        n_probe = max(1, min(bound.tight_bound, n_pred or math.floor(0.70 * bound.area_bound_real)))
        sec_p = max(1, int(rem * 0.50)) if (budget_s >= 60.0 and rem >= 20.0) else max(1, int(rem))
        best, tag = _sparrow_step(problem, best, n_probe, sec_p, seed + 5, root / "probe", threads, hard_cap, t0, "p2_probe")
        notes.append(tag)
        rem = hard_cap - (time.perf_counter() - t0) - SAFETY_MARGIN_S
    if best.n >= bound.tight_bound or rem < 3.5:
        return best, notes
    if best.n > n_stretch:
        best, tag = _sparrow_step(problem, best, best.n + 1, min(16, max(1, int(rem))), seed + 10, root / "stretch", threads, hard_cap, t0, "p2_quick")
        return best, [*notes, tag]
    target_n = min(bound.tight_bound, max(best.n + 1, n_pred))
    if budget_s >= 60.0 and rem >= 24.0:
        best, p2_notes = _phase2_two_stage(problem, bound, target_n, n_stretch, best, rem, seed, threads, root, hard_cap, t0)
        return best, [*notes, *p2_notes]
    high_scale = n_pred >= 24 or bound.tight_bound >= 28
    if budget_s < 60.0 and high_scale and best.n >= n_pred and rem < 8.0:
        return best, [*notes, "p2_short(skip_low_rem)"]
    sec_s = min(10, max(1, int(rem))) if (budget_s < 60.0 and high_scale and best.n >= n_pred) else max(1, int(rem))
    best, tag = _sparrow_step(problem, best, target_n, sec_s, seed + 10, root / "leap1", threads, hard_cap, t0, "p2_short")
    return best, [*notes, tag]


def run_d4_phase3(
    problem: Problem, bound: BoundReport, best: BestLayout,
    seed: int, threads: int, root: Path, hard_cap: float, t0: float,
) -> tuple[BestLayout, list[str]]:
    notes: list[str] = []
    if not best.pl or best.n >= bound.tight_bound:
        return best, notes
    now = time.perf_counter()
    if hard_cap - (now - t0) >= 5.5:
        comp = compact_layout_left(problem, best.pl, deadline=min(now + 4.0, t0 + hard_cap - 4.0))
        crep = check(problem, comp)
        if crep.valid:
            c_ux = layout_used_x(problem, comp)
            if pick_better_layout(best, comp, crep.n, c_ux) is not best:
                best = BestLayout(comp, crep.n, c_ux)
                notes.append(f"p3_compact(u={c_ux:.0f})")
    rem = hard_cap - (time.perf_counter() - t0)
    if rem >= 5.5 and best.n < bound.tight_bound:
        squeezed, ok = try_tail_squeeze(problem, best.pl, rem - 1.5, seed + 99, root / "tail", threads)
        if ok:
            srep = check(problem, squeezed)
            if srep.valid and srep.n > best.n:
                best = BestLayout(squeezed, srep.n, layout_used_x(problem, squeezed))
                notes.append(f"p3_squeeze(n={srep.n})")
    return best, notes
