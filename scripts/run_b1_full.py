"""Batch runner for B1 only (single sparrow call per file) + CSV/JSON table export."""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

from leastwa import check, load_problem, write_solution
from leastwa.sparrow_io import REPO, from_sparrow, run_sparrow, to_sparrow, used_length


def _run_b1_one(args: tuple[str, str, int, int, float]) -> dict:
    prob_path_s, out_dir_s, seconds, seed, ratio = args
    prob_path = Path(prob_path_s)
    out_dir = Path(out_dir_s)
    t0 = time.perf_counter()

    prob = load_problem(prob_path)
    n_target = max(1, math.floor(ratio * prob.area_bound))
    sol_path = out_dir / f"sol_{prob_path.stem}.json"

    with tempfile.TemporaryDirectory(prefix=f"b1_{prob_path.stem}_") as tmp_wd:
        ext = run_sparrow(
            to_sparrow(prob, n_target, prob_path.stem),
            tmp_wd,
            seconds=seconds,
            seed=seed,
        )
    ulen = used_length(prob, ext)
    placements = from_sparrow(prob, ext)
    write_solution(placements, sol_path)
    rep = check(prob, placements)
    wall_s = time.perf_counter() - t0
    return {
        "file": prob_path.name,
        "n_target": n_target,
        "n_checked": rep.n,
        "ok": bool(rep.valid and rep.n == n_target),
        "valid": rep.valid,
        "WA": round(rep.WA, 3),
        "utilization": round(rep.utilization, 6),
        "used_length": round(ulen, 3),
        "fits_L": ulen <= prob.L,
        "min_gap": round(rep.min_gap, 6) if rep.min_gap is not None else None,
        "wall_s": round(wall_s, 3),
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


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Run B1 on dataset and export CSV/JSON table")
    ap.add_argument(
        "--data-dir",
        default=os.environ.get("LEASTWA_DATA", str(REPO.parent / "data" / "ITHackathon" / "train")),
    )
    ap.add_argument("--out-dir", default=r"A:\Setting File\runs_b1_full")
    ap.add_argument("--seconds", type=int, default=10)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ratio", type=float, default=0.6, help="n_target = floor(ratio * area_bound)")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0, help="0 means all files")
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)

    data_dir = Path(a.data_dir)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "b1_results.jsonl"
    csv_path = out_dir / "b1_results.csv"
    summary_path = out_dir / "b1_summary.json"

    files = sorted(data_dir.glob("*.json"))
    if a.limit > 0:
        files = files[: a.limit]

    done_map = _load_done(jsonl_path) if a.resume else {}
    pending = [p for p in files if p.name not in done_map]
    print(f"B1 target: {len(files)} | Done: {len(done_map)} | Pending: {len(pending)}", flush=True)

    t0 = time.perf_counter()
    mode = "a" if a.resume else "w"
    with open(jsonl_path, mode, encoding="utf-8") as logf:
        tasks = [(str(p), str(out_dir), a.seconds, a.seed, a.ratio) for p in pending]
        if a.workers <= 1:
            it = map(_run_b1_one, tasks)
            for idx, rec in enumerate(it, 1):
                logf.write(json.dumps(rec) + "\n")
                logf.flush()
                done_map[rec["file"]] = rec
                print(
                    f"[{idx}/{len(pending)}] {rec['file']} n={rec['n_checked']}/{rec['n_target']} "
                    f"ok={rec['ok']} len={rec['used_length']} wall={rec['wall_s']}s",
                    flush=True,
                )
        else:
            with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as ex:
                for idx, rec in enumerate(ex.map(_run_b1_one, tasks), 1):
                    logf.write(json.dumps(rec) + "\n")
                    logf.flush()
                    done_map[rec["file"]] = rec
                    print(
                        f"[{idx}/{len(pending)}] {rec['file']} n={rec['n_checked']}/{rec['n_target']} "
                        f"ok={rec['ok']} len={rec['used_length']} wall={rec['wall_s']}s",
                        flush=True,
                    )

    records = [done_map[p.name] for p in files if p.name in done_map]
    cols = ["file", "n_target", "n_checked", "ok", "valid", "WA", "utilization",
            "used_length", "fits_L", "min_gap", "wall_s"]
    with open(csv_path, "w", newline="", encoding="utf-8") as cf:
        w = csv.DictWriter(cf, fieldnames=cols)
        w.writeheader()
        w.writerows(records)

    total = len(records)
    summary = {
        "total_files": total,
        "ok_count": sum(1 for r in records if r["ok"]),
        "valid_count": sum(1 for r in records if r["valid"]),
        "sum_n_checked": sum(r["n_checked"] for r in records),
        "sum_WA": round(sum(r["WA"] for r in records), 3),
        "mean_utilization": round(sum(r["utilization"] for r in records) / total, 6) if total else 0.0,
        "max_wall_s": max((r["wall_s"] for r in records), default=0.0),
        "total_wall_s": round(time.perf_counter() - t0, 2),
        "csv": str(csv_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("B1 SUMMARY:", json.dumps(summary, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
