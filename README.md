# leastWA

Nesting solver for IT Hackathon 2026 (fixed sheet, maximize complete sets, 1 mm gap).

## Credits

The packing engine is **[sparrow](https://github.com/JeroenGar/sparrow)** by Jeroen Gardeyn and contributors,
built on **[jagua-rs](https://github.com/JeroenGar/jagua-rs)**, both MIT-licensed.
We use sparrow unmodified, as a Cargo git dependency pinned to commit
`6186a79ecc33ba74a4b559b74eb68910c830e073` (see `Cargo.toml`). If you use this work,
please also cite sparrow (see its `CITATION.cff`).

## Layout

```
Cargo.toml, src/main.rs   Rust driver around sparrow (sparrow strip-packing JSON in/out)
python/leastwa/           Python package: contest I/O, exact checker, sparrow bridge, CLI
python/tests/             pytest unit tests for the checker and I/O
scripts/setup.ps1         one-time setup on Windows (build, .venv, smoke test)
scripts/gate.ps1          pre-merge check: unit tests + smoke runs, prints ĐẠT / KHÔNG ĐẠT
scripts/validate_checker.py  checker validation on real and deliberately broken layouts
```

Training data is not part of this repo. By default it is read from
`../data/ITHackathon/train` (clone of github.com/miqua2308/ITHackathon); set `LEASTWA_DATA`
to use another folder.

## Setup (Windows)

Requires Rust 1.90+ ([rustup](https://rustup.rs)) and Python 3.10+.

```
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
```

This builds the solver with `-C target-cpu=native` (pass `-NoNative` to skip), creates
`.venv`, installs `requirements.txt` and the `leastwa` package, and runs a 10 s smoke test.
It ends with `SETUP OK`.

## Python tools

```
.venv\Scripts\activate
python -m leastwa check <problem.json> <solution.json>        # exact checker, JSON report
python -m leastwa convert <problem.json> <sparrow_out.json> <solution.json>
python -m leastwa smoke [file-or-index] [--n N] [--seconds 10] # sparrow -> convert -> check
```

The checker follows the contest rules: rigid copy (rotation + translation, no mirroring)
fitted per piece with tolerance ε = 1e-6, inside [0, L] × [0, W], complete sets, and a gap
≥ 1 mm between every pair of pieces (exact Shapely distances, circles exact). Any error makes
the layout invalid (`n = 0`). `n_after_removal` is reported for reference only.

Before merging a solver change:

```
powershell -ExecutionPolicy Bypass -File scripts\gate.ps1
```

## Build (solver only)

Requires Rust 1.90+.

```
cargo build --release --features only_final_svg
```

## Run

```
target/release/nesting-solver <input.json> <seconds> [seed] [output.json]
```

`input.json` is a sparrow strip-packing instance. The minimum gap between pieces is the
instance field `min_item_separation` (jagua-rs inflates every item and deflates the strip
by half of it). We use `1.01` for the contest's 1 mm gap as a float safety margin.
