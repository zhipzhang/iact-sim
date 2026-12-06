CLI Reference
=============

``iactsim`` provides six subcommands:

``iactsim check <config.toml>``
-------------------------------

Parses the TOML file, runs pre-flight validation (paths, binaries, array
trigger tables, physics ranges, naming safety, and ``simtel_only`` file
matching), and prints a resolved summary plus any non-fatal warnings.

``iactsim preview <config.toml>``
---------------------------------

Prints the generated CORSIKA input card, ``custom_array.cfg`` (if applicable),
``multipipe.cfg``, a sample ``sim_telarray`` command line, and a sample PJM job
script without executing any simulation.

``iactsim run <config.toml>``
-----------------------------

Executes a single simulation job locally:

- ``--run-number N``: Run number to execute (defaults to the first configured run).
- ``--corsika-file PATH``: Explicit ``.corsika.zst`` file in ``simtel_only`` mode.
- ``--no-cleanup``: Keep ``work/runXXXXXX/`` even after a successful run.

``iactsim submit <config.toml>``
--------------------------------

Prepares the campaign directory and submits per-run jobs to PJM via
``simplepjsub``:

- ``--dry-run``: Render and save PJM scripts under ``generated/pjm_scripts/``
  and record them in ``manifest.json`` without calling ``pjsub``.
- ``--skip-existing``: Skip runs whose status marker is ``"ok"`` and whose
  expected output files exist and are non-empty.
- ``--limit N``: Submit at most ``N`` jobs (must be ``>= 1``).

``iactsim status <campaign_dir>``
---------------------------------

Reads ``<campaign_dir>/logs/status/*.json`` and prints completed vs. failed run
counts along with archived log paths for any failed runs.

``iactsim presets [--site LaPalma|Paranal]``
--------------------------------------------

Lists built-in site metadata, official Prod6 ``NUM_TELESCOPES`` combinations,
and primary particle presets.
