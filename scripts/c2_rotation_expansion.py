
import csv
from pathlib import Path

from leastwa.cli import smoke

ROOT = Path(r"C:\Users\LENOVO\Documents\data\ITHackathon\train")
OUT = Path("results/c2_rotation_expansion.csv")

DATASETS = {
    341: 6,
    807: 5,
    536: 4,
    115: 4,
}

CONFIGS = {
    "continuous": {"mode": "continuous"},
    "discrete_4": {
        "mode": "discrete",
        "angles": [0, 90, 180, 270],
    },
}

SEEDS = [42, 123, 2026]
SECONDS = 8

FIELDS = [
    "dataset", "n", "config", "seed",
    "valid", "complete", "fits_L",
    "n_checked", "used_length", "min_gap",
    "wall_s", "error", "status",
]


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)

    existing = set()

    if OUT.exists():
        with OUT.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if row.get("status") in {
                    "valid", "invalid", "incomplete", "over_limit"
                }:
                    existing.add((
                        int(row["dataset"]),
                        row["config"],
                        int(row["seed"]),
                    ))

    file_exists = OUT.exists() and OUT.stat().st_size > 0

    with OUT.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)

        if not file_exists:
            writer.writeheader()
            f.flush()

        for dataset, n in DATASETS.items():
            problem = ROOT / f"set_{dataset:06d}.json"

            for config_name, rotation in CONFIGS.items():
                for seed in SEEDS:
                    key = (dataset, config_name, seed)

                    if key in existing:
                        print("SKIP already recorded:", key)
                        continue

                    print(
                        f"\nRunning dataset={dataset}, n={n}, "
                        f"config={config_name}, seed={seed}"
                    )

                    try:
                        result = smoke(
                            problem,
                            n,
                            SECONDS,
                            seed,
                            rotation=rotation,
                        )

                        valid = bool(result["valid"])
                        complete = result.get("n_checked", 0) == n
                        fits_L = bool(result["fits_L"])

                        if not valid:
                            status = "invalid"
                        elif not complete:
                            status = "incomplete"
                        elif not fits_L:
                            status = "over_limit"
                        else:
                            status = "valid"

                        row = {
                            "dataset": dataset,
                            "n": n,
                            "config": config_name,
                            "seed": seed,
                            "valid": valid,
                            "complete": complete,
                            "fits_L": fits_L,
                            "n_checked": result.get("n_checked", ""),
                            "used_length": result.get("used_length", ""),
                            "min_gap": result.get("min_gap", ""),
                            "wall_s": result.get("wall_s", ""),
                            "error": "",
                            "status": status,
                        }

                    except OSError as exc:
                        blocked = getattr(exc, "winerror", None) == 4551

                        row = {
                            "dataset": dataset,
                            "n": n,
                            "config": config_name,
                            "seed": seed,
                            "valid": False,
                            "complete": False,
                            "fits_L": False,
                            "n_checked": "",
                            "used_length": "",
                            "min_gap": "",
                            "wall_s": "",
                            "error": str(exc),
                            "status": "blocked" if blocked else "error",
                        }

                    except Exception as exc:
                        row = {
                            "dataset": dataset,
                            "n": n,
                            "config": config_name,
                            "seed": seed,
                            "valid": False,
                            "complete": False,
                            "fits_L": False,
                            "n_checked": "",
                            "used_length": "",
                            "min_gap": "",
                            "wall_s": "",
                            "error": repr(exc),
                            "status": "error",
                        }

                    writer.writerow(row)
                    f.flush()
                    existing.add(key)

                    print("Result:", row)

                    if row["status"] == "blocked":
                        print(
                            "\nSTOP: Windows Application Control blocked "
                            "the solver. Results saved; remaining runs skipped."
                        )
                        return

    print(f"\nBenchmark finished. Results: {OUT}")


if __name__ == "__main__":
    main()
