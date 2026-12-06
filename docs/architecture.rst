Architecture & Dataflow
=======================

``iact-sim`` replaces the Bash orchestration layer (``prod6_run``,
``prod6_muon_*``, ``examples_common.sh``, ``run_sim_cta``, and
``generic_run.sh``) with a clean Python + TOML pipeline while keeping the
upstream ``simulation_root`` strictly read-only.

End-to-End Dataflow
-------------------

.. code-block:: text

     config.toml
          |
          v  iactsim (Python 3.11+)
     +--------------------------------------------------------------+
     | 1. Parse & validate TOML config (config.py)                  |
     | 2. Resolve site, array, and primary presets (presets/)       |
     | 3. Atomically write CORSIKA input card & multipipe.cfg       |
     +------------------------------+-------------------------------+
                                    |
            +-----------------------+-----------------------+
            | mode != "simtel_only"                         | mode == "simtel_only"
            v                                               v
     corsika_autoinputs                             multipipe_corsika -c multipipe.cfg <file.corsika.zst>
     (RUNNR, SEEDs, table symlinks)
            |
            v
     corsika (7.7500)
            |
            +-- mode == "corsika_only" --> <campaign>/corsika/*.corsika.zst
            |
            +-- mode in ("pipe", "pipe_and_keep")
                   |  TELFIL | multipipe_corsika -c multipipe.cfg
                   v
             multipipe_corsika (fans out stream + injects CORSIKA_* env vars)
                   +--> simtel_worker (--variant dark)     --> sim_telarray --> simtel/dark/
                   +--> simtel_worker (--variant halfmoon) --> sim_telarray --> simtel/halfmoon/
                   +--> (pipe_and_keep) --archive-corsika  --> corsika/*.corsika.zst

Read-Only Dependency Boundary
-----------------------------

``iact-sim`` never modifies any file inside ``simulation_root``. It only reads
or executes four static categories:

.. list-table::
   :header-rows: 1
   :widths: 22 36 42

   * - Category
     - Path (relative to ``simulation_root``)
     - Purpose
   * - Executables
     - ``corsika-run/corsika``
     - Air-shower simulation binary
   * - Executables
     - ``sim_telarray/bin/corsika_autoinputs``
     - Per-run ``RUNNR``, ``SEED`` regeneration, and table symlinks
   * - Executables
     - ``sim_telarray/bin/multipipe_corsika``
     - Real-time stream fan-out and offline ``.corsika.zst`` replay
   * - Executables
     - ``sim_telarray/bin/sim_telarray``
     - Telescope optics, camera, and trigger simulation
   * - Shared libraries
     - ``hessioxxx/lib``, ``stdtools/lib``
     - Added to ``LD_LIBRARY_PATH`` at runtime
   * - Instrument configs
     - ``sim_telarray/cfg/``
     - Read-only CTA Prod6 / MAGIC ``.cfg`` and ``.dat`` tables
   * - CORSIKA data
     - ``corsika-run/`` physics & ``atmprof*.dat`` tables
     - Symlinked into ``work/runXXXXXX/`` by ``corsika_autoinputs``

Execution Modes (``campaign.mode``)
-----------------------------------

.. list-table::
   :header-rows: 1
   :widths: 18 14 16 18 34

   * - Mode
     - Runs CORSIKA
     - Runs ``sim_telarray``
     - Keeps ``.corsika.zst``
     - Typical Use Case
   * - ``pipe`` (default)
     - Yes
     - Yes
     - No
     - Standard large-scale production (minimal disk usage)
   * - ``pipe_and_keep``
     - Yes
     - Yes
     - **Yes**
     - Produce ``simtel`` data while archiving showers for later reprocessing
   * - ``corsika_only``
     - Yes
     - No
     - **Yes**
     - Build a shared CORSIKA shower library first
   * - ``simtel_only``
     - No
     - Yes
     - Reads existing files
     - Re-run ``sim_telarray`` with different NSB, moonlight, or trigger thresholds

Campaign Directory Layout
-------------------------

Each campaign is self-contained under ``<output_root>/<campaign_name>/``:

.. code-block:: text

   <output_root>/<campaign_name>/
   ├── config.toml                  # Snapshot of the submitted TOML config
   ├── resolved_config.json         # Resolved JSON config read by stream workers
   ├── manifest.json                # Append-only log of PJM submissions & job IDs
   ├── generated/
   │   ├── corsika_template.input   # Generated CORSIKA input template
   │   ├── multipipe.cfg            # Generated multipipe_corsika branch config
   │   ├── custom_array.cfg         # Generated only for non-standard subarrays
   │   └── pjm_scripts/             # Rendered PJM scripts (for inspection / --dry-run)
   ├── corsika/                     # Archived .corsika.zst files (pipe_and_keep / corsika_only)
   ├── simtel/<variant>/
   │   ├── data/                    # *.simtel.zst (ready for ctapipe / lstchain)
   │   ├── hist/                    # *.hdata.zst
   │   └── log/                     # *.log.gz
   ├── logs/
   │   ├── pjm/                     # PJM stdout/stderr logs
   │   ├── corsika/                 # Archived per-run input (with real SEEDs) & run log
   │   └── status/                  # Per-run JSON status markers & hidden worker markers
   └── work/                        # corsika_autoinputs scratch dirs (cleaned when cleanup_work=true)

Reliability & Concurrency Safeguards
------------------------------------

- **Atomic shared-config writes**: ``prepare_campaign`` writes generated files
  via temporary files + ``os.replace()`` and skips rewriting identical
  contents, preventing concurrent PJM jobs from truncating shared files.
- **Atomic worker outputs**: ``simtel_worker`` writes ``.simtel.zst``,
  ``.hdata.zst``, and ``.log.gz`` to per-PID temporary files (preserving the
  ``.zst`` suffix for ``libhessio``) and publishes them atomically only after
  confirming ``rc == 0``, the ``Sim_telarray finished`` banner, and non-empty
  output size. This also prevents ``sim_telarray`` from appending to existing
  files on retries.
- **Independent exit verification**: Because upstream ``corsika_autoinputs`` and
  ``multipipe_corsika`` can discard child exit codes, ``runner`` explicitly
  checks ``END OF RUN`` in the CORSIKA log and every variant's worker status
  marker before recording ``status = "ok"``.
