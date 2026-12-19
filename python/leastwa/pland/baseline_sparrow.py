"""Sparrow 2-phase baseline solver for Plan D 1-to-1 comparison (supports circles & crop-to-L)."""

from __future__ import annotations

import math
import tempfile
import time
from pathlib import Path

from ..checker import check
from ..problem import Problem
from ..solution import Placement
from ..sparrow_io import used_length
from .d1_tight_bounds import compute_bounds
from .sparrow_bridge import (
    crop_to_L,
    from_sparrow_extended,
    run_sparrow_controlled,
    to_sparrow_extended,
)

SAFE_RATIO = 0.76
SAFETY_MARGIN_S = 2.0


def _try_sparrow(
    problem: Problem,
    n: int,
    seconds: int,
    seed: int,
    workdir: Path,
    threads: int,
) -> tuple[list[Placement], float, bool]:
    if n <= 0 or seconds <= 0:
        return [], 0.0, False
    inst = to_sparrow_extended(problem, n, f"base_n{n}")
    ext = run_sparrow_controlled(inst, workdir, seconds, seed=seed, threads=threads, timeout=seconds + 15)
    u_len = used_length(problem, ext)
    placements = from_sparrow_extended(problem, ext)
    rep = check(problem, placements)
    if rep.valid and rep.n == n:
        return placements, u_len, True
    cropped = crop_to_L(problem, placements)
    crep = check(problem, cropped)
    return (cropped, u_len, False) if crep.valid else ([], u_len, False)


def _update_best(best_pl: list[Placement], best_n: int, cand: list[Placement]) -> tuple[list[Placement], int, int]:
    n_got = len({p.set_id for p in cand})
    return (cand, n_got, n_got) if n_got > best_n else (best_pl, best_n, n_got)


def solve_baseline_sparrow(
    problem: Problem,
    budget_s: float = 28.0,
    seed: int = 1,
    threads: int = 4,
) -> tuple[list[Placement], str]:
    """Two-phase probe + predicted-n Sparrow baseline aligned with Team A's design."""
    t0 = time.perf_counter()
    bound = compute_bounds(problem)
    if bound.tight_bound <= 0:
        return [], "tight_bound=0"

    best_pl, best_n, notes = [], 0, []
    with tempfile.TemporaryDirectory(prefix="leastwa_base_") as tmp:
        root = Path(tmp)
        n0 = max(1, min(bound.tight_bound, math.floor(SAFE_RATIO * bound.area_bound_real)))
        sec0 = max(2, min(20, int(round(budget_s * 0.35))))
        pl0, len0, _ = _try_sparrow(problem, n0, sec0, seed, root / "probe0", threads)
        best_pl, best_n, n_got0 = _update_best(best_pl, best_n, pl0)
        notes.append(f"probe0_n{n0}(got={n_got0},L={len0:.0f})")

        rem = budget_s - (time.perf_counter() - t0) - SAFETY_MARGIN_S
        if rem >= 3.0 and len0 > 1.0:
            n_pred = min(bound.tight_bound, math.floor(problem.L * n0 / len0))
            if n_pred <= best_n < bound.tight_bound:
                n_pred = best_n + 1
            if n_pred > best_n:
                sec1 = max(2, int(rem if budget_s < 60.0 else rem * 0.65))
                pl1, len1, _ = _try_sparrow(problem, n_pred, sec1, seed + 10, root / "pred1", threads)
                best_pl, best_n, n_got1 = _update_best(best_pl, best_n, pl1)
                notes.append(f"pred_n{n_pred}(got={n_got1},L={len1:.0f})")

        rem2 = budget_s - (time.perf_counter() - t0) - SAFETY_MARGIN_S
        if budget_s >= 60.0 and rem2 >= 15.0 and best_n < bound.tight_bound:
            pl2, len2, _ = _try_sparrow(problem, best_n + 1, int(rem2), seed + 20, root / "up2", threads)
            best_pl, best_n, n_got2 = _update_best(best_pl, best_n, pl2)
            notes.append(f"up_n{best_n}(got={n_got2},L={len2:.0f})")

    return best_pl, " -> ".join(notes)
