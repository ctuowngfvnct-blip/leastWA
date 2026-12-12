//! Minimal driver that calls the sparrow library directly.
//!
//! Usage: nesting-solver <input.json> <seconds> [seed] [output.json]
//!
//! `input.json` is a sparrow strip-packing instance (see sparrow's README).
//! The 1 mm contest gap is set with the instance's `min_item_separation` field.

use std::path::Path;
use std::time::Duration;

use anyhow::{Context, Result};
use jagua_rs::io::import::Importer;
use log::Level;
use rand::SeedableRng;
use rand::rngs::Xoshiro256PlusPlus;
use sparrow::EPOCH;
use sparrow::config::DEFAULT_SPARROW_CONFIG;
use sparrow::consts::{DEFAULT_COMPRESS_TIME_RATIO, DEFAULT_EXPLORE_TIME_RATIO};
use sparrow::optimizer::optimize;
use sparrow::util::io::{self, ExtSPOutput};
use sparrow::util::listener::DummySolListener;
use sparrow::util::terminator::BasicTerminator;

fn main() -> Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let input = args
        .get(1)
        .context("usage: nesting-solver <input.json> <seconds> [seed] [output.json]")?;
    let secs: u64 = args.get(2).map(|s| s.parse()).transpose()?.unwrap_or(60);
    let seed: u64 = args.get(3).map(|s| s.parse()).transpose()?.unwrap_or(1);
    let output = args.get(4).cloned().unwrap_or_else(|| "solution.json".into());

    let mut config = DEFAULT_SPARROW_CONFIG;
    let total = Duration::from_secs(secs);
    config.expl_cfg.time_limit = total.mul_f32(DEFAULT_EXPLORE_TIME_RATIO);
    config.cmpr_cfg.time_limit = total.mul_f32(DEFAULT_COMPRESS_TIME_RATIO);

    let (ext_instance, ext_solution) = io::read_spp_input(Path::new(input))?;
    let importer = Importer::new(
        config.cde_config,
        config.poly_simpl_tolerance,
        config.narrow_concavity_cutoff_ratio,
    );
    let instance = jagua_rs::probs::spp::io::import_instance(&importer, &ext_instance)?;
    let initial = ext_solution
        .map(|e| jagua_rs::probs::spp::io::import_solution(&instance, &e))
        .transpose()?;

    let solution = optimize(
        instance,
        Xoshiro256PlusPlus::seed_from_u64(seed),
        &mut DummySolListener,
        &mut BasicTerminator::new(),
        &config.expl_cfg,
        &config.cmpr_cfg,
        initial.as_ref(),
    )?;

    println!(
        "strip_width={:.3} density={:.4}",
        solution.strip_width(),
        solution.density()
    );

    let out = ExtSPOutput {
        instance: ext_instance,
        solution: jagua_rs::probs::spp::io::export(&solution, *EPOCH),
    };
    io::write_json(&out, Path::new(&output), Level::Info)?;
    Ok(())
}
