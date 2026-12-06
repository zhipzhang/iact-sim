Recipes & Workflows
===================

1. Validate, Preview, and Smoke-Test Locally
--------------------------------------------

.. code-block:: bash

   # 1. Static validation of paths, physics ranges, and trigger tables
   iactsim check examples/lapalma_lst_magic_gamma.toml

   # 2. Preview generated CORSIKA card, multipipe.cfg, sim_telarray cmd, and PJM script
   iactsim preview examples/lapalma_lst_magic_gamma.toml

   # 3. Run a single job locally (use --no-cleanup to inspect work/runXXXXXX/)
   iactsim run examples/lapalma_lst_magic_gamma.toml --run-number 200

2. Batch Submission & Resuming Failed Runs on PJM
-------------------------------------------------

.. code-block:: bash

   # Dry-run first: writes PJM scripts under <campaign>/generated/pjm_scripts/
   iactsim submit examples/lapalma_lst_magic_gamma.toml --dry-run

   # Submit all runs
   iactsim submit examples/lapalma_lst_magic_gamma.toml

   # Check progress and locate any failed run logs
   iactsim status /disk/gamma/cta/work/zhipz/mc_data/lapalma_lst_magic_gamma_za70_north

   # Re-submit only missing or failed runs (verifies non-empty output files)
   iactsim submit examples/lapalma_lst_magic_gamma.toml --skip-existing

3. Archive CORSIKA Showers & Reprocess Offline
----------------------------------------------

1. Run your initial campaign with ``mode = "pipe_and_keep"`` (see
   ``examples/lapalma_lst_magic_muon_fixhei.toml``) so ``.corsika.zst`` files
   are saved under ``<campaign>/corsika/``.
2. Create a ``mode = "simtel_only"`` TOML pointing ``from_campaign`` at the
   first campaign (see ``examples/offline_simtel_reprocess.toml``):

.. code-block:: bash

   iactsim check examples/offline_simtel_reprocess.toml
   iactsim submit examples/offline_simtel_reprocess.toml

4. Multi-Variant Production (``dark`` + ``halfmoon`` + ``nsb2x``)
-----------------------------------------------------------------

Add multiple ``[[simtel.variants]]`` blocks to fan out a single CORSIKA shower
stream to parallel ``sim_telarray`` workers. Remember to increase
``[pjm].vnode_core`` to match the concurrent worker processes:

.. code-block:: toml

   [[simtel.variants]]
   name = "dark"
   moonlight = "dark"
   nsb_autoscale = true

   [[simtel.variants]]
   name = "halfmoon"
   moonlight = "halfmoon"

   [[simtel.variants]]
   name = "nsb2x"
   moonlight = "dark"
   nsb_scaling = 2.0

   [pjm]
   vnode_core = 4

5. Custom Subarrays & ``-I`` Config Overrides
---------------------------------------------

.. code-block:: toml

   [paths]
   simulation_root = "/disk/gamma/cta/work/zhipz/useful_software/simulation"
   custom_cfg_dirs = ["./my_custom_cfg"]  # searched before official cfg/

   [array]
   site = "LaPalma"
   custom_telescope_ids = ["LSTN-01", "LSTN-02", "MAGIC-1", "MAGIC-2"]
