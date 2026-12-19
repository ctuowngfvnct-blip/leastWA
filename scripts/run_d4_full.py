"""Batch runner for Plan D4 AI Portfolio across 1000 files + comparison vs B4/B1."""

from __future__ import annotations

import argparse
import concurrent.futures
import csv
import json
import os
import sys
import time
from pathlib import Path

from leastwa import check, load_problem, load_solution, write_solution
from leastwa.pland.d4_ai_predictor import (
    D4Predictor,
    load_d4_predictor,
    solve_d4_ai_portfolio,
)
from leastwa.sparrow_io import REPO

_WORKER_PRED: D4Predictor | None = None


def _init_worker(model_path_s: str) -> None:
    global _WORKER_PRED
    _WORKER_PRED = load_d4_predictor(Path(model_path_s))
    if _WORKER_PRED is None:
        raise RuntimeError(f"D4 model could not be loaded: {model_path_s}")


def _solve_one(args: tuple[str, str, float, int, int]) -> dict:
    prob_path_s, out_dir_s, seconds, seed, threads = args
    prob_path = Path(prob_path_s)
    out_dir = Path(out_dir_s)
    sol_path = out_dir / f"sol_{prob_path.stem}.json"

    t0 = time.perf_counter()
    prob = load_problem(prob_path)
    pl, note = solve_d4_ai_portfolio(
        prob,
        budget_s=seconds,
        seed=seed,
        threads=threads,
        predictor=_WORKER_PRED,
    )
    write_solution(pl, sol_path)
    rep = check(prob, load_solution(sol_path))
    wall_s = time.perf_counter() - t0
    return {
        "file": prob_path.name,
        "n": rep.n,
        "WA": round(rep.WA, 3),
        "utilization": round(rep.utilization, 6),
        "valid": rep.valid,
        "error_count": len(rep.errors),
        "min_gap": round(rep.min_gap, 6) if rep.min_gap is not None else None,
        "max_fit_deviation": rep.max_fit_deviation,
        "wall_s": round(wall_s, 3),
        "note": note,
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


def _load_csv_map(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {r["file"]: r for r in csv.DictReader(f) if "file" in r}


def main(argv=None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Run D4 AI Portfolio on dataset and compare vs B4")
    ap.add_argument(
        "--data-dir",
        default=os.environ.get("LEASTWA_DATA", str(REPO.parent / "data" / "ITHackathon" / "train")),
    )
    ap.add_argument(
        "--model",
        default=str(REPO / "results" / "D4" / "pland_results" / "d4_trained_models.pkl"),
    )
    ap.add_argument("--b4-csv", default=str(REPO / "results" / "runs_b4_full" / "b4_results.csv"))
    ap.add_argument("--b1-csv", default=str(REPO / "results" / "runs_b1_full" / "b1_results.csv"))
    ap.add_argument(
        "--out-dir",
        default=str(REPO / "results" / "D4" / "runs_d4_full"),
    )
    ap.add_argument("--seconds", type=float, default=105.0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--limit", type=int, default=0, help="0 means all files")
    ap.add_argument("--mod", type=int, default=1)
    ap.add_argument("--rem", type=int, default=0)
    ap.add_argument("--resume", action="store_true")
    a = ap.parse_args(argv)

    model_path = Path(a.model)
    if not model_path.exists():
        raise SystemExit(f"Model not found: {model_path}")

    data_dir = Path(a.data_dir)
    out_dir = Path(a.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "d4_results.jsonl"
    csv_path = out_dir / "d4_results.csv"
    cmp_path = out_dir / "d4_vs_b4_comparison.csv"
    summary_path = out_dir / "d4_summary.json"

    files = sorted(data_dir.glob("*.json"))
    if a.mod > 1:
        files = [p for idx, p in enumerate(files) if idx % a.mod == a.rem]
    if a.limit > 0:
        files = files[: a.limit]

    done_map = _load_done(jsonl_path) if a.resume else {}
    pending = [p for p in files if p.name not in done_map]
    print(
        f"D4 target: {len(files)} | Done: {len(done_map)} | Pending: {len(pending)} | Model: {model_path}",
        flush=True,
    )

    t0 = time.perf_counter()
    mode = "a" if a.resume else "w"
    with open(jsonl_path, mode, encoding="utf-8") as logf:
        tasks = [(str(p), str(out_dir), a.seconds, a.seed, a.threads) for p in pending]
        if a.workers <= 1:
            _init_worker(str(model_path))
            for idx, rec in enumerate(map(_solve_one, tasks), 1):
                logf.write(json.dumps(rec) + "\n")
                logf.flush()
                done_map[rec["file"]] = rec
                print(
                    f"[{idx}/{len(pending)}] {rec['file']} n={rec['n']} util={rec['utilization']:.4f} "
                    f"wall={rec['wall_s']}s valid={rec['valid']}",
                    flush=True,
                )
        else:
            with concurrent.futures.ProcessPoolExecutor(
                max_workers=a.workers,
                initializer=_init_worker,
                initargs=(str(model_path),),
            ) as ex:
                for idx, rec in enumerate(ex.map(_solve_one, tasks), 1):
                    logf.write(json.dumps(rec) + "\n")
                    logf.flush()
                    done_map[rec["file"]] = rec
                    print(
                        f"[{idx}/{len(pending)}] {rec['file']} n={rec['n']} util={rec['utilization']:.4f} "
                        f"wall={rec['wall_s']}s valid={rec['valid']}",
                        flush=True,
                    )

    records = [done_map[p.name] for p in files if p.name in done_map]
    cols = [
        "file", "n", "WA", "utilization", "valid", "error_count",
        "min_gap", "max_fit_deviation", "wall_s", "note",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as cf:
        w = csv.DictWriter(cf, fieldnames=cols)
        w.writeheader()
        for r in records:
            w.writerow({k: r.get(k) for k in cols})

    b4_map = _load_csv_map(Path(a.b4_csv))
    b1_map = _load_csv_map(Path(a.b1_csv))
    cmp_rows = []
    for r in records:
        fn = r["file"]
        b4 = b4_map.get(fn)
        b1 = b1_map.get(fn)
        b4_n = int(b4["n"]) if b4 else None
        b1_n = int(b1["n_checked"]) if b1 else None
        cmp_rows.append({
            "file": fn,
            "b1_n": b1_n,
            "b4_n": b4_n,
            "d4_n": r["n"],
            "d4_minus_b4_n": (r["n"] - b4_n) if b4_n is not None else None,
            "b4_util": float(b4["utilization"]) if b4 else None,
            "d4_util": r["utilization"],
            "b4_WA": float(b4["WA"]) if b4 else None,
            "d4_WA": r["WA"],
            "d4_wall_s": r["wall_s"],
        })
    if cmp_rows:
        with open(cmp_path, "w", newline="", encoding="utf-8") as cf:
            w = csv.DictWriter(cf, fieldnames=list(cmp_rows[0].keys()))
            w.writeheader()
            w.writerows(cmp_rows)

    total = len(records)
    zero_score = [r["file"] for r in records if not r.get("valid") or r.get("n", 0) <= 0]
    over_110 = [r["file"] for r in records if r.get("wall_s", 0.0) > 110.0]
    compared = [c for c in cmp_rows if c["d4_minus_b4_n"] is not None]
    summary = {
        "total_files": total,
        "zero_score_count": len(zero_score),
        "over_110s_count": len(over_110),
        "sum_n": sum(r["n"] for r in records),
        "sum_WA": round(sum(r["WA"] for r in records), 3),
        "mean_utilization": round(sum(r["utilization"] for r in records) / total, 6) if total else 0.0,
        "max_wall_s": max((r["wall_s"] for r in records), default=0.0),
        "total_wall_s": round(time.perf_counter() - t0, 2),
        "vs_b4": {
            "compared_files": len(compared),
            "b4_sum_n": sum(c["b4_n"] for c in compared),
            "d4_sum_n": sum(c["d4_n"] for c in compared),
            "delta_n": sum(c["d4_minus_b4_n"] for c in compared),
            "d4_wins": sum(1 for c in compared if c["d4_minus_b4_n"] > 0),
            "d4_ties": sum(1 for c in compared if c["d4_minus_b4_n"] == 0),
            "d4_losses": sum(1 for c in compared if c["d4_minus_b4_n"] < 0),
        },
        "csv": str(csv_path),
        "comparison_csv": str(cmp_path),
    }
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("D4 SUMMARY:", json.dumps(summary, indent=2), flush=True)
    return 0 if (total > 0 and len(zero_score) == 0 and len(over_110) == 0) else 1


if __name__ == "__main__":
    raise SystemExit(main())
