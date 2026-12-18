"""Batch runner for Group B Gate 1 (B4): run leastwa.solve across dataset files.

Supports --workers, --resume, --limit, and --mod/--rem for distributed runs.
Every written solution.json is re-verified from disk with leastwa.check().
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
import tempfile
import time
from pathlib import Path

from leastwa import check, load_problem, load_solution, solve, write_solution
from leastwa.sparrow_io import REPO


def _solve_one(args: tuple[str, str, float, int]) -> dict:
    prob_path_s, out_dir_s, seconds, seed = args
    prob_path = Path(prob_path_s)
    out_dir = Path(out_dir_s)
    sol_path = out_dir / f"sol_{prob_path.stem}.json"

    prob = load_problem(prob_path)
    with tempfile.TemporaryDirectory(prefix=f"b4_{prob_path.stem}_") as tmp_wd:
        res = solve(prob, time_limit=seconds, seed=seed, workdir=tmp_wd, name=prob_path.stem)

    write_solution(res.placements, sol_path)
    # Re-verify the exact file written to disk
    rep = check(prob, load_solution(sol_path))
    return {
        "file": prob_path.name,
        "n": rep.n,
        "WA": rep.WA,
        "utilization": round(rep.utilization, 6),
        "valid": rep.valid,
        "error_count": len(rep.errors),
        "min_gap": rep.min_gap,
        "max_fit_deviation": rep.max_fit_deviation,
        "wall_s": round(res.wall_s, 3),
        "history": res.history,
        "solution": str(sol_path),
    }


def _load_done(log_path: Path) -> dict[str, dict]:
    done: dict[str, dict] = {}
    if not log_path.exists():
        return done
    with open(log_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                if "file" in rec:
                    done[rec["file"]] = rec
            except json.JSONDecodeError:
                continue
    return done


def summarize(records: list[dict]) -> dict:
    total = len(records)
    zero_score = [r["file"] for r in records if not r.get("valid") or r.get("n", 0) <= 0]
    over_110 = [r["file"] for r in records if r.get("wall_s", 0.0) > 110.0]
    sum_n = sum(r.get("n", 0) for r in records)
    sum_wa = sum(r.get("WA", 0.0) for r in records)
    mean_util = (sum(r.get("utilization", 0.0) for r in records) / total) if total else 0.0
    max_wall = max((r.get("wall_s", 0.0) for r in records), default=0.0)
    return {
        "total_files": total,
        "zero_score_count": len(zero_score),
        "zero_score_files": zero_score[:20],
        "over_110s_count": len(over_110),
        "over_110s_files": over_110[:20],
        "sum_n": sum_n,
        "sum_WA": round(sum_wa, 3),
        "mean_utilization": round(mean_util, 6),
        "max_wall_s": round(max_wall, 3),
        "gate1_pass": total > 0 and len(zero_score) == 0 and len(over_110) == 0,
    }


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Group B Gate 1 batch runner")
    ap.add_argument(
        "--data-dir",
        default=os.environ.get("LEASTWA_DATA", str(REPO.parent / "data" / "ITHackathon" / "train")),
    )
    ap.add_argument("--out-dir", default=r"A:\Setting File\runs_full")
    ap.add_argument("--seconds", type=float, default=105.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0, help="0 means all files")
    ap.add_argument("--mod", type=int, default=1, help="shard divisor (e.g. 5)")
    ap.add_argument("--rem", type=int, default=0, help="shard remainder (0..mod-1)")
    ap.add_argument("--resume", action="store_true", help="skip files already in results.jsonl")
    a = ap.parse_args(argv)

    data_dir = Path(a.data_dir)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log_path = out_dir / "results.jsonl"

    files = sorted(data_dir.glob("*.json"))
    if a.mod > 1:
        files = [p for idx, p in enumerate(files) if idx % a.mod == a.rem]
    if a.limit > 0:
        files = files[: a.limit]

    done_map = _load_done(log_path) if a.resume else {}
    pending = [p for p in files if p.name not in done_map]
    print(f"Total target: {len(files)} | Already done: {len(done_map)} | Pending: {len(pending)}", flush=True)

    t0 = time.perf_counter()
    mode = "a" if a.resume else "w"
    with open(log_path, mode, encoding="utf-8") as logf:
        if a.workers <= 1:
            for idx, p in enumerate(pending, 1):
                rec = _solve_one((str(p), str(out_dir), a.seconds, a.seed))
                logf.write(json.dumps(rec) + "\n")
                logf.flush()
                done_map[rec["file"]] = rec
                print(
                    f"[{idx}/{len(pending)}] {rec['file']} n={rec['n']} util={rec['utilization']:.4f} "
                    f"wall={rec['wall_s']}s valid={rec['valid']}",
                    flush=True,
                )
        else:
            tasks = [(str(p), str(out_dir), a.seconds, a.seed) for p in pending]
            with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as ex:
                for idx, rec in enumerate(ex.map(_solve_one, tasks), 1):
                    logf.write(json.dumps(rec) + "\n")
                    logf.flush()
                    done_map[rec["file"]] = rec
                    print(
                        f"[{idx}/{len(pending)}] {rec['file']} n={rec['n']} util={rec['utilization']:.4f} "
                        f"wall={rec['wall_s']}s valid={rec['valid']}",
                        flush=True,
                    )

    ordered_records = [done_map[p.name] for p in files if p.name in done_map]
    summary = summarize(ordered_records)
    summary["total_wall_s"] = round(time.perf_counter() - t0, 2)
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("SUMMARY:", json.dumps(summary, indent=2), flush=True)
    return 0 if summary["gate1_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
