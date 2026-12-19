"""Unit and integration tests for Plan D4 feature extractor and AI portfolio."""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path

import pytest

from leastwa.cli import data_dir
from leastwa.pland.d1_tight_bounds import compute_bounds
from leastwa.pland.d4_ai_predictor import (
    DEFAULT_FIT_PATH,
    DEFAULT_MODEL_PATH,
    fit_d4_models,
    load_d4_predictor,
    predict_guidance,
    select_non_sample30_stems,
    solve_d4_ai_portfolio,
)
from leastwa.pland.d4_features import FEATURE_NAMES, extract_features, feature_vector
from leastwa.pland.datasets import build_synthetic_circle_suite, select_sample_30
from leastwa.pland.runner import evaluate_one
from leastwa.problem import parse_problem


def _write_mock_dataset(root: Path, stems: list[str]) -> tuple[Path, Path, Path]:
    tdir = root / "train"
    tdir.mkdir(parents=True, exist_ok=True)
    b4_csv, cmp_csv = root / "b4_results.csv", root / "b1_vs_b4_comparison.csv"
    b4_rows, cmp_rows = [], []
    for idx, stem in enumerate(stems):
        w = 100 + (idx % 5) * 20
        spec = {"L": 6000, "W": 1500, "pieces": [{"id": "P", "quantity": 1, "vertices": [[0, 0], [w, 0], [w, 120], [0, 120]]}]}
        (tdir / f"{stem}.json").write_text(json.dumps(spec), encoding="utf-8")
        n_b4 = 40 - (idx % 6)
        util = 0.72 + (idx % 4) * 0.03
        b4_rows.append([f"{stem}.json", n_b4, 2000000.0, util, "True", 0, 1.01, 1e-10, 102.0, 2, "False"])
        cmp_rows.append([f"{stem}.json", n_b4 - 2, n_b4, 2, 2400000.0, 2000000.0, -400000.0, util - 0.05, util, 1.01, 102.0])
    with b4_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "n", "WA", "utilization", "valid", "error_count", "min_gap", "max_fit_deviation", "wall_s", "probes", "used_crop"])
        w.writerows(b4_rows)
    with cmp_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["file", "b1_n", "b4_n", "delta_n", "b1_WA", "b4_WA", "delta_WA", "b1_util", "b4_util", "b4_min_gap", "b4_wall_s"])
        w.writerows(cmp_rows)
    return tdir, b4_csv, cmp_csv


def test_d4_zero_leakage_real_dataset_if_present():
    tdir = data_dir()
    if not (tdir / "set_000000.json").exists():
        pytest.skip("local dataset absent on CI")
    s30 = {p.stem for p in select_sample_30(tdir)}
    train_stems = select_non_sample30_stems(tdir, s30)
    assert len(s30) == 30 and len(train_stems) == 970
    assert set(train_stems).isdisjoint(s30)


def test_d4_fit_excludes_sample30_and_raises_when_empty(tmp_path):
    stems = ["set_000000", *(f"set_0001{i:02d}" for i in range(10))]
    tdir, b4_csv, cmp_csv = _write_mock_dataset(tmp_path, stems)
    pred = fit_d4_models(b4_csv, cmp_csv, tdir, {"set_000000"})
    assert pred.cv_metrics["n_train"] == 10.0
    with pytest.raises(ValueError):
        fit_d4_models(b4_csv, cmp_csv, tdir, set(stems))


def test_d4_extract_features_latency_and_values():
    poly_prob = parse_problem({
        "L": 6000, "W": 1500,
        "pieces": [{"id": "R1", "quantity": 2, "vertices": [[0, 0], [180, 0], [180, 120], [0, 120]]}],
    })
    mixed_prob = dict(build_synthetic_circle_suite())["syn_03_mixed_concave_L"]
    for prob, expect_circle in ((poly_prob, False), (mixed_prob, True)):
        t0 = time.perf_counter()
        feats = extract_features(prob)
        ms = (time.perf_counter() - t0) * 1000.0
        assert ms < 50.0
        assert all(k in feats and math.isfinite(feats[k]) for k in FEATURE_NAMES)
        assert len(feature_vector(feats)) == len(FEATURE_NAMES)
        assert feats["tight_bound"] == compute_bounds(prob).tight_bound
        assert (feats["circle_area_ratio"] > 0.0) is expect_circle


def test_d4_fit_and_predict_guidance_self_contained_latency(tmp_path):
    stems = [f"set_0001{i:02d}" for i in range(20)]
    tdir, b4_csv, cmp_csv = _write_mock_dataset(tmp_path, stems)
    predictor = fit_d4_models(b4_csv, cmp_csv, tdir, {"set_000000", "set_000004"})
    prob = dict(build_synthetic_circle_suite())["syn_03_mixed_concave_L"]
    bound = compute_bounds(prob)
    feats = extract_features(prob, bound)
    t0 = time.perf_counter()
    guidance = predict_guidance(predictor, feats, bound)
    ms = (time.perf_counter() - t0) * 1000.0
    assert ms < 10.0
    assert 0 <= guidance.n_pred <= bound.tight_bound


def test_d4_default_model_is_committed_artifact_and_loads(monkeypatch, tmp_path, caplog):
    monkeypatch.chdir(tmp_path)
    assert DEFAULT_MODEL_PATH.is_file() and DEFAULT_MODEL_PATH != DEFAULT_FIT_PATH
    pred = load_d4_predictor()
    assert pred is not None and tuple(pred.feature_names) == FEATURE_NAMES
    assert not caplog.records


def test_d4_unusable_model_warns(tmp_path, caplog):
    assert load_d4_predictor(tmp_path / "missing.pkl") is None
    assert "not found" in caplog.text
    (tmp_path / "bad.pkl").write_bytes(b"not a pickle")
    assert load_d4_predictor(tmp_path / "bad.pkl") is None
    assert "failed to load" in caplog.text


def test_d4_impossible_width_and_missing_pkl_fallback(tmp_path):
    assert load_d4_predictor(tmp_path / "missing.pkl") is None
    suite = dict(build_synthetic_circle_suite())
    pls, note = solve_d4_ai_portfolio(suite["syn_09_impossible_width"], budget_s=8.0, seed=1, predictor=None)
    assert pls == [] and note == "tight_bound=0"


def test_d4_end_to_end_small_polygon_circle_fallback():
    prob = parse_problem({
        "L": 1000, "W": 500,
        "pieces": [
            {"id": "R1", "quantity": 1, "vertices": [[0, 0], [120, 0], [120, 80], [0, 80]]},
            {"id": "C1", "quantity": 1, "radius": 50},
        ],
    })
    row = evaluate_one(
        "d4_ai",
        lambda p, b, s: solve_d4_ai_portfolio(p, b, s, predictor=None),
        "toy_d4",
        prob,
        budget_s=8.0,
        seed=1,
        suite="unit",
    )
    assert row.valid and row.n >= 1 and row.wall_s < 15.0
