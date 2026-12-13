# Progress: group A, phase 1 (session of 13/12/2026)

Earlier history (sparrow benchmark, strict runner v1/v2) is in `../HANDOFF.md`. The source of truth for decisions is `docs/design.md`; tasks are in `docs/plan.md`.

## Goal

Build the base that group B (sparrow wrapper, search over n) needs, as tasks **A1 + A2 + A4 + A9** of `docs/plan.md`:
- repo setup that works on all 5 team machines;
- contest input/output in the exact format of the statement;
- an exact vector checker that acts as referee (design D5: a single gap violation scores n = 0);
- one pre-merge command.

A3 and A5–A8 come later.

## What we did

**Commit `d2952f7` "checker + test v1"** (committed by Tường) added the Python package and scripts:

| File | What |
|---|---|
| `python/leastwa/problem.py` | A4: `load_problem` / `parse_problem`. Contest input `{L, W, pieces:[{id, quantity, vertices \| radius}]}`. Computes `set_area` and `area_bound` (L·W / A_set). |
| `python/leastwa/solution.py` | A4: `place(piece, set_id, θ, tx, ty)` applies Q = T + Rot(θ)·P to the **original** vertices. `write_solution` prints 10 decimals; circles get `center` only. |
| `python/leastwa/checker.py` | A2: `check(problem, solution) -> CheckReport`. Checks, in order: rigid fit per piece (vertex means + complex rotation, ε = 1e-6), inside [−ε, L+ε]×[−ε, W+ε], complete sets, gap ≥ g − ε for every pair. |
| `python/leastwa/sparrow_io.py` | Bridge to sparrow: `to_sparrow`, `from_sparrow`, `run_sparrow`, `strip_length`. |
| `python/leastwa/cli.py`, `__main__.py` | `python -m leastwa check \| convert \| smoke`. |
| `python/tests/test_checker.py`, `test_io.py` | pytest unit tests. |
| `python/pyproject.toml`, `requirements.txt` | Package setup: shapely ≥ 2.0, numpy, pytest. |
| `scripts/setup.ps1` | A1: checks rustc ≥ 1.90, builds with `target-cpu=native`, creates `.venv`, `pip install -e python`, runs a smoke test. |
| `scripts/gate.ps1` | A9: pytest + smoke on train files 0, 4, 11 → ĐẠT / KHÔNG ĐẠT. |
| `scripts/validate_checker.py` | A2 validation: 20 real layouts plus 5 deliberately broken ones, compared with `../benchmark/check.py`. |
| `README.md`, `.gitignore` | Setup and tool docs; ignores `.venv/` and `runs/`. |

The `.ps1` files are saved as UTF-8 **with BOM**; PowerShell 5.1 garbles "ĐẠT" otherwise.

**Uncommitted fixes after a review** (working tree; 43 tests pass, gate ĐẠT):

1. **Edge allowance recovered** (`sparrow_io.py`): jagua-rs also keeps 1.01 mm from the strip edges, but the contest needs no gap at the sheet edge.
   - The strip is now `W + 2·EDGE_SHIFT` tall, with `EDGE_SHIFT = 1.00`, and the layout is shifted back by −1.00 in x and y.
   - Pieces end about 0.01 mm from the edges (measured 0.0098–0.026 on 20 files).
   - New `used_length(problem, ext)`: compare this with L, not sparrow's `strip_width`.
2. **Edge-shift lookup** (`sparrow_io.py`): sparrow's `ExtSPOutput` flattens the instance, so `strip_height` is at the top level, not under `"instance"`.
   - `_edge_shift` read the wrong key and always shifted by 1.0. That was harmless for new runs but wrong for old outputs with strip height 1500.
   - It now reads the top-level key and raises if `strip_height` is missing. The test now uses the real format.
3. **Checker speed with circles** (`checker.py`): for the candidate search, circles become their bounding square instead of widening the search distance by 2·r_max.
   - Test case: one r = 700 circle with 800 pieces. Gap check went from 2.93 s to under 0.3 s.
4. **Bad solution files** (`checker.py`, `cli.py`): a file that is not `{"placements": [...]}`, is not JSON, or is missing now gives `valid = false` with a `format` error, not a traceback.
5. **`convert` command** (`cli.py`): now prints `n`, not `n_submitted`, and exits 1 when the layout is invalid.
6. **Input limits** (`problem.py`): limits from the statement (3–256 vertices, integer radius ≥ 1, ≤ 30 types, ≤ 40 pieces per set) go to `Problem.warnings`. They raise only with `strict=True`.
7. **NaN output** (`solution.py`): `_num` raises on non-finite coordinates instead of writing invalid JSON.
8. **`min_gap` scope**: now reported only for pairs closer than g + 1 mm (`REPORT_MARGIN`); otherwise `None`.
9. **`CLAUDE.md`**: added setup, test and CLI commands and the edge-shift note.

## Key decisions and why

- **Package in `python/leastwa/`, with pytest:** chosen by Tường. Group B imports it, and the CLI/JSON interface lets any GUI call it later.
- **Two n values in the report:**
  - `n`: any error makes it 0. This is the team policy (D5), and the wrapper uses it.
  - `n_after_removal`: follows the statement's "subtract violating sets". Informational only.
- **Limit violations are warnings, not rejections:** refusing a solvable test file would score n = 0.
- **Edge shift keeps a 0.01 mm margin:** the same reason as the 1.01 gap, sparrow's f32 math.
- **No pure-Python geometry loops:** STRtree bulk query plus vectorised `shapely.distance`. Checking takes 0.05–0.24 s per file (up to 837 pieces).
- **Data stays out of the repo:** the train set is read from `LEASTWA_DATA`, default `../data/ITHackathon/train`.

## What didn't work / surprises

- **Relative paths with `cwd=workdir` in `run_sparrow`:** the paths were resolved twice. Fixed with `Path.resolve()`, and stderr is now kept for error messages.
- **`min_gap` was `None` on valid layouts:** sparrow keeps every gap ≥ 1.01 mm, so the 1.0 mm search found no pairs. Fixed with `REPORT_MARGIN`.
- **Run-to-run variance:** `set_000450` at n = 27 (0.74 × area bound, 20 s, 3 jobs in parallel) once reached 6017.9 mm and did not fit.
  - The same seed on the same instance gave 5776–5831 mm in 6 reruns.
  - Sparrow stops on time and uses several threads, so a fixed seed is **not** reproducible.
  - Even a "safe" n near 0.76 × bound can fail.

## Current state

**Works and is verified on this machine:**
- `scripts\setup.ps1` → SETUP OK.
- `scripts\gate.ps1` → ĐẠT, and KHÔNG ĐẠT on a missing file.
- 43 unit tests pass.
- `validate_checker.py`, re-run with the edge shift:
  - 20/20 layouts give the same gap results as `../benchmark/check.py` (min gap identical to 9 digits);
  - all 5 broken copies are caught with the right error type;
  - checking takes under 0.25 s per file.

**Untested or open:**
- Setup on the other 4 machines (needed for A1 "done").
- Comparison with the organizers' web demo (https://it-hackathon-2026.vercel.app/). This is manual: upload a few `runs\validate\set_*\solution.json`.
- Whether the edge shift ever wins n+1. It recovers about 2 mm in both W and L, but this is not benchmarked.
- Circles in `to_sparrow`: it raises `NotImplementedError` (task B2).
- The uncommitted fixes listed above still need committing by Tường.

## Next steps

1. **Next:** add "crop at L" to `from_sparrow` (task B3 fallback), with a test.
   - Idea: keep every piece fully inside [0, L], count complete sets per type, and reassign `set_id`.
   - Prototype on the failed `set_000450` layout (6017.9 mm): 455 of 459 pieces kept, **26 valid sets**, min gap 1.010. This gives a free fallback from any overlong run.
   - Waiting for Tường's OK; B3 is unassigned.
2. Commit the working tree (Tường commits; do not commit for the team).
3. Run `setup.ps1` on all 5 machines; compare with the web demo; mark A1/A2/A4/A9 in `docs/plan.md`.
4. Group B wrapper (B1/B4) on top of `leastwa`:
   - safe probe, then predicted n, with a hard stop around 105 s;
   - judge each run with `check` and use `used_length` to decide fit.
5. Consider early stop in `src/main.rs`: a solution listener that stops sparrow once the layout fits in L, freeing time for n+1. This changes only the team's driver, not sparrow. First check that sparrow's listener/terminator API allows it.
6. Then A3 (more edge cases), A5 (distributed benchmark), A6 (50-file sample plus circle data), A7 (SVG viewer), A8 (timings).
