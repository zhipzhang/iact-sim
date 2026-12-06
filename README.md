# iact-sim (`iactsim`)

A TOML-driven Python toolkit for configuring, running, and submitting **CORSIKA + `sim_telarray`** (CTA Prod6 & MAGIC) air-shower and telescope simulations.

- **Documentation**: <https://zhipzhang.github.io/iact-sim/>
- **Repository**: <https://github.com/zhipzhang/iact-sim>

## Key Features

- **Declarative TOML Configuration & Pre-flight Validation**: Replaces fragile Bash wrapper scripts (`prod6_run`, `generic_run.sh`, `run_sim_cta`) with strongly typed TOML configs, rejecting unknown keys, invalid physics ranges, path escapes, and missing `array_trigger_*.dat` tables before submission.
- **Minimal Read-Only Dependency on `../simulation`**: Never modifies the upstream simulation installation. Drives `corsika_autoinputs`, `corsika`, `multipipe_corsika`, and `sim_telarray` directly while reusing `sim_telarray/cfg/` read-only.
- **Four Execution Modes**:
  - `pipe`: stream CORSIKA photon bunches directly into `sim_telarray` (minimal disk usage).
  - `pipe_and_keep`: run `sim_telarray` while archiving `.corsika.zst` in parallel.
  - `corsika_only`: generate `.corsika.zst` shower libraries only.
  - `simtel_only`: reprocess existing `.corsika.zst` files with updated NSB, moonlight, or trigger settings.
- **Atomic & Reproducible Campaigns**: Self-contained campaign directories with config snapshots, `manifest.json`, archived CORSIKA inputs (with actual generated `SEED`s), atomic file publishing, and independent worker status verification.
- **PJM Batch Integration**: Submits per-run jobs via `simplepjsub` with `--dry-run`, `--skip-existing`, and `--limit`.

## Installation

```bash
git clone git@github.com:zhipzhang/iact-sim.git
cd iact-sim
pip install --no-build-isolation --no-deps -e .
```

## Quickstart

```bash
# List built-in sites, official Prod6 array counts, and primary particles
iactsim presets

# Validate a TOML configuration before running or submitting
iactsim check examples/lapalma_lst_magic_gamma.toml

# Preview generated CORSIKA input card, multipipe.cfg, sim_telarray command, and PJM script
iactsim preview examples/lapalma_lst_magic_gamma.toml

# Run a single simulation locally
iactsim run examples/lapalma_lst_magic_gamma.toml --run-number 200

# Dry-run and submit to PJM
iactsim submit examples/lapalma_lst_magic_gamma.toml --dry-run
iactsim submit examples/lapalma_lst_magic_gamma.toml

# Check campaign progress
iactsim status /path/to/output_root/lapalma_lst_magic_gamma_za70_north
```

## Documentation & Examples

Full documentation is available in [`docs/`](docs/index.rst) and published at <https://zhipzhang.github.io/iact-sim/>. Example TOML configurations are provided in [`examples/`](examples/).
