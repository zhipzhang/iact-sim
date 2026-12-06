iact-sim Documentation
======================

**iact-sim** (``iactsim``) is a TOML-driven Python toolkit for configuring,
running, and submitting **CORSIKA + sim_telarray** (CTA Prod6 & MAGIC)
air-shower and telescope simulations.

It replaces fragile Bash wrapper scripts (``prod6_run``,
``examples_common.sh``, ``run_sim_cta``, and ``generic_run.sh``) with a
validated, reproducible Python workflow while keeping the upstream
``simulation`` directory strictly read-only.

Highlights
----------

- **Declarative TOML configs** with strict pre-flight validation (unknown keys,
  physical ranges, path safety, and ``array_trigger_*.dat`` availability).
- **Four execution modes**: ``pipe``, ``pipe_and_keep``, ``corsika_only``, and
  ``simtel_only``.
- **Parallel sim_telarray variants** (``dark``, ``halfmoon``, ``fullmoon``,
  ``nsb_scaling``) routed through ``multipipe_corsika``.
- **Atomic publishing & independent exit verification** so crashed CORSIKA or
  ``sim_telarray`` workers are never misclassified as successful.
- **Fujitsu PJM batch submission** via ``simplepjsub`` with ``--dry-run`` and
  ``--skip-existing``.

Quickstart
----------

.. code-block:: bash

   iactsim presets
   iactsim check examples/lapalma_lst_magic_gamma.toml
   iactsim preview examples/lapalma_lst_magic_gamma.toml
   iactsim run examples/lapalma_lst_magic_gamma.toml --run-number 200
   iactsim submit examples/lapalma_lst_magic_gamma.toml --dry-run

.. toctree::
   :maxdepth: 2
   :caption: User Guide

   installation
   architecture
   config_reference
   physics_and_simtel_notes
   recipes
   cli

.. toctree::
   :maxdepth: 2
   :caption: Reference

   api
