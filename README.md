# leastWA

Nesting solver for IT Hackathon 2026 (fixed sheet, maximize complete sets, 1 mm gap).

## Credits

The packing engine is **[sparrow](https://github.com/JeroenGar/sparrow)** by Jeroen Gardeyn and contributors,
built on **[jagua-rs](https://github.com/JeroenGar/jagua-rs)**, both MIT-licensed.
We use sparrow unmodified, as a Cargo git dependency pinned to commit
`6186a79ecc33ba74a4b559b74eb68910c830e073` (see `Cargo.toml`). If you use this work,
please also cite sparrow (see its `CITATION.cff`).

## Build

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
