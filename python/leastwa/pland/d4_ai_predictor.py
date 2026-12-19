"""Plan D4: Leakage-free 970/30 AI Predictor & Dynamic Portfolio Orchestrator."""

from __future__ import annotations

import logging
import math
import pickle
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, mean_absolute_error, r2_score
from sklearn.model_selection import KFold, StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from ..checker import check
from ..problem import Problem, load_problem
from ..solution import Placement
from ..sparrow_io import REPO
from .d1_tight_bounds import BoundReport, compute_bounds
from .d3_periodic_tiling import solve_d3_periodic_tiling
from .d4_ablation_report import read_csv_rows
from .d4_features import FEATURE_NAMES, extract_features, feature_vector
from .d4_portfolio_steps import (
    BestLayout,
    d3_budget_seconds,
    layout_used_x,
    run_d4_phase2,
    run_d4_phase3,
)
from .datasets import select_sample_30

logger = logging.getLogger(__name__)

# Model used at solve time: the committed artifact, trained on all 1000 files (Sample-30 included).
DEFAULT_MODEL_PATH = REPO / "results" / "D4" / "pland_results" / "d4_trained_models.pkl"
# Where `fit_d4_models` saves, kept separate so a refit never overwrites the committed artifact.
DEFAULT_FIT_PATH = REPO.parent / "pland_results" / "d4_trained_models.pkl"
DEFAULT_B4_CSV = REPO.parent / "b4_results.csv"
DEFAULT_CMP_CSV = REPO.parent / "b1_vs_b4_comparison.csv"
HARD_CAP_CEILING_S = 110.0


@dataclass(frozen=True)
class D4Predictor:
    """Bundled offline sklearn models and empirical OOF residual quantiles."""

    eta_model: object
    strategy_model: object
    feature_names: tuple[str, ...]
    q_low: float
    q_high: float
    cv_metrics: dict[str, float]


@dataclass(frozen=True)
class D4Guidance:
    """Per-instance AI predictions and portfolio control targets."""

    eta_hat: float
    n_pred: int
    n_stretch: int
    p_global_gain: float
    d3_budget_share: float
    target_n: int


def select_non_sample30_stems(
    train_dir: Path, sample30_stems: set[str] | None = None,
) -> list[str]:
    """Return sorted training stems strictly disjoint from `Sample-30`."""
    all_files = sorted(train_dir.glob("set_*.json"))
    s30 = {p.stem for p in select_sample_30(train_dir)} if sample30_stems is None else set(sample30_stems)
    train_stems = sorted(p.stem for p in all_files if p.stem not in s30)
    assert set(train_stems).isdisjoint(s30), "Sample-30 leakage detected in train_stems"
    if len(all_files) == 1000 and len(s30) == 30:
        assert len(train_stems) == 970, f"Expected 970 train stems, got {len(train_stems)}"
    return train_stems


def _build_training_matrix(
    train_dir: Path, b4_csv: Path, cmp_csv: Path, sample30_stems: set[str] | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    stems = select_non_sample30_stems(train_dir, sample30_stems)
    if not stems:
        raise ValueError("no non-Sample-30 training stems available")
    b4_map = {Path(r["file"]).stem: r for r in read_csv_rows(b4_csv)}
    cmp_map = {Path(r["file"]).stem: r for r in read_csv_rows(cmp_csv)}
    feats, etas = [], []
    for stem in stems:
        if stem in b4_map and stem in cmp_map:
            feats.append(feature_vector(load_problem(train_dir / f"{stem}.json")))
            etas.append(float(b4_map[stem]["utilization"]))
    if not feats:
        raise ValueError("no non-Sample-30 training rows available")
    y_eta = np.asarray(etas, dtype=np.float64)
    return np.vstack(feats), y_eta, (y_eta >= float(np.median(y_eta))).astype(np.int64)


def fit_d4_models(
    train_dir: Path,
    b4_csv: Path = DEFAULT_B4_CSV,
    cmp_csv: Path = DEFAULT_CMP_CSV,
    out_path: Path | set[str] | None = DEFAULT_FIT_PATH,
    sample30_stems: set[str] | None = None,
) -> D4Predictor:
    """Train D4 eta & strategy models on non-Sample-30 rows with 5-fold CV."""
    is_csv_first = train_dir.suffix.lower() == ".csv"
    t_dir = cmp_csv if is_csv_first else train_dir
    b4_p, cmp_p = (train_dir, b4_csv) if is_csv_first else (b4_csv, cmp_csv)
    s30 = out_path if isinstance(out_path, set) else sample30_stems
    save_p = None if isinstance(out_path, set) else out_path
    X, y_eta, y_gain = _build_training_matrix(t_dir, b4_p, cmp_p, s30)
    eta_reg = GradientBoostingRegressor(max_depth=3, n_estimators=80, learning_rate=0.08, random_state=42)
    strat_clf = Pipeline([("scaler", StandardScaler()), ("clf", LogisticRegression(max_iter=1000, random_state=42))])
    oof_eta = cross_val_predict(eta_reg, X, y_eta, cv=KFold(n_splits=5, shuffle=True, random_state=42))
    oof_cls = cross_val_predict(strat_clf, X, y_gain, cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42))
    res = y_eta - oof_eta
    q_low, q_med, q_high = (float(np.quantile(res, q)) for q in (0.15, 0.50, 0.85))
    cv_metrics = {
        "n_train": float(len(y_eta)), "eta_mae": float(mean_absolute_error(y_eta, oof_eta)),
        "eta_r2": float(r2_score(y_eta, oof_eta)), "strategy_acc": float(accuracy_score(y_gain, oof_cls)),
        "q15": q_low, "q50": q_med, "q85": q_high,
    }
    eta_reg.fit(X, y_eta)
    strat_clf.fit(X, y_gain)
    pred = D4Predictor(eta_reg, strat_clf, FEATURE_NAMES, q_low, q_high, cv_metrics)
    if save_p is not None:
        save_p.parent.mkdir(parents=True, exist_ok=True)
        save_p.write_bytes(pickle.dumps(pred))
    return pred


def load_d4_predictor(path: Path = DEFAULT_MODEL_PATH) -> D4Predictor | None:
    """Load persisted `D4Predictor` artifact; log a warning and return `None` if unavailable."""
    if not path.exists():
        logger.warning("D4 model not found: %s. Falling back to the heuristic formula (AI OFF).", path)
        return None
    try:
        return pickle.loads(path.read_bytes())
    except Exception as exc:  # unpickling can raise almost anything, e.g. on a scikit-learn mismatch
        logger.warning(
            "D4 model failed to load: %s (%s: %s). Falling back to the heuristic formula (AI OFF). "
            "Check that the scikit-learn version matches requirements.txt.",
            path, type(exc).__name__, exc,
        )
        return None


def predict_guidance(
    problem_or_pred: Problem | D4Predictor | None,
    bound_or_feats: BoundReport | dict[str, float],
    predictor_or_bound: D4Predictor | BoundReport | None = None,
) -> D4Guidance:
    """Predict packing efficiency, stretch target, and D3 budget share (< 10 ms)."""
    if isinstance(bound_or_feats, dict):
        predictor, feats, bound = problem_or_pred, bound_or_feats, predictor_or_bound
    else:
        predictor, feats, bound = predictor_or_bound, extract_features(problem_or_pred, bound_or_feats), bound_or_feats
    if predictor is not None:
        vec = feature_vector(feats).reshape(1, -1)
        eta_hat = float(np.clip(predictor.eta_model.predict(vec)[0], 0.35, 0.98))
        eta_hi = float(np.clip(eta_hat + predictor.q_high, eta_hat, 0.99))
        p_gain = float(predictor.strategy_model.predict_proba(vec)[0, 1])
    else:
        eta_hat = float(np.clip(0.78 - 0.12 * feats["wide_piece_share"] - 0.08 * (1.0 - feats["mean_convexity"]), 0.45, 0.90))
        eta_hi = min(0.95, eta_hat + 0.04)
        p_gain = float(np.clip(0.50 + 0.25 * (feats["mean_convexity"] - 0.75) - 0.20 * feats["wide_piece_share"], 0.15, 0.85))
    n_pred = max(0, min(bound.tight_bound, math.floor(eta_hat * bound.area_bound_real)))
    n_stretch = max(n_pred, min(bound.tight_bound, math.floor(eta_hi * bound.area_bound_real)))
    high_scale = n_pred >= 24 or bound.tight_bound >= 28
    d3_share = 0.25 if high_scale else (0.15 if p_gain >= 0.45 else 0.22)
    target_n = min(bound.tight_bound, max(1, n_pred)) if bound.tight_bound > 0 else 0
    return D4Guidance(eta_hat, n_pred, n_stretch, p_gain, d3_share, target_n)


def solve_d4_ai_portfolio(
    problem: Problem,
    budget_s: float = 105.0,
    seed: int = 1,
    threads: int = 4,
    predictor: D4Predictor | None = None,
) -> tuple[list[Placement], str]:
    """Solve via D1 Bounds -> D4 AI Guidance -> Dynamic D3 Floor -> Targeted Leap -> Polish."""
    t0 = time.perf_counter()
    bound = compute_bounds(problem)
    if bound.tight_bound <= 0:
        return [], "tight_bound=0"

    active_pred = predictor if predictor is not None else load_d4_predictor()
    guide = predict_guidance(problem, bound, active_pred)
    d3_b = d3_budget_seconds(budget_s, guide.n_pred, guide.p_global_gain, bound.tight_bound)
    pl_d3, tag_d3 = solve_d3_periodic_tiling(problem, budget_s=d3_b, seed=seed, threads=threads)
    rep_d3 = check(problem, pl_d3)
    best = BestLayout(pl_d3, rep_d3.n, layout_used_x(problem, pl_d3)) if (rep_d3.valid and rep_d3.n > 0) else BestLayout([], 0, float("inf"))
    if best.n >= bound.tight_bound:
        return best.pl, f"d3_optimal(n={best.n})"

    hard_cap = min(budget_s, HARD_CAP_CEILING_S)
    notes = [f"ai(np={guide.n_pred},ns={guide.n_stretch},pg={guide.p_global_gain:.2f})", f"d3={best.n}({tag_d3})"]
    with tempfile.TemporaryDirectory(prefix="leastwa_d4_") as tmp:
        root = Path(tmp)
        best, p2 = run_d4_phase2(problem, bound, guide.n_pred, guide.n_stretch, best, budget_s, seed, threads, root, hard_cap, t0)
        best, p3 = run_d4_phase3(problem, bound, best, seed, threads, root, hard_cap, t0)
        notes.extend([*p2, *p3])

    final_rep = check(problem, best.pl) if best.pl else None
    if final_rep is None or not final_rep.valid or final_rep.n <= 0:
        return [], " | ".join([*notes, "empty"])
    return best.pl, " | ".join(notes)
