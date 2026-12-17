"""Plan D experimental modules: tighter bounds, alternative solvers, and benchmark suites."""

from .d1_tight_bounds import BoundReport, compute_bounds
from .datasets import MILESTONE_INDICES, build_synthetic_circle_suite, select_sample_30

__all__ = [
    "BoundReport",
    "MILESTONE_INDICES",
    "build_synthetic_circle_suite",
    "compute_bounds",
    "select_sample_30",
]
