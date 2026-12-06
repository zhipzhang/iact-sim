TOML Configuration Reference
============================

This page documents every TOML section, field, default, physical unit, and
validation rule supported by ``iactsim``.

.. important::
   To prevent silent typos, **all unknown keys in any TOML section are rejected**
   during loading, and boolean fields require strict TOML booleans
   (``true``/``false``, not strings).

``[campaign]``
--------------

.. list-table::
   :header-rows: 1
   :widths: 22 18 14 46

   * - Field
     - Type
     - Default
     - Description
   * - ``output_root``
     - string (path)
     - *required*
     - Root directory under which the campaign directory is created.
   * - ``name``
     - string
     - auto
     - Campaign subdirectory name (``[A-Za-z0-9._-]+``, no ``.`` or ``..``). Auto-generated as ``{site}_{array_tag}_{primary}_za{za}_az{az}`` when omitted.
   * - ``mode``
     - string
     - ``"pipe"``
     - ``"pipe"`` | ``"pipe_and_keep"`` | ``"corsika_only"`` | ``"simtel_only"``.
   * - ``cleanup_work``
     - bool
     - ``true``
     - Remove ``work/runXXXXXX/`` after a successful run (real ``input`` and ``log`` are archived to ``logs/corsika/`` first; failed runs always keep ``work/runXXXXXX/``).
   * - ``filename_template``
     - string
     - ``null``
     - Optional relative stem template for ``sim_telarray`` outputs. Placeholders: ``{primary}``, ``{za}``, ``{az}``, ``{run}``, ``{run_number}``, ``{site}``, ``{array}``, ``{variant}``.

``[paths]``
-----------

.. list-table::
   :header-rows: 1
   :widths: 22 18 14 46

   * - Field
     - Type
     - Default
     - Description
   * - ``simulation_root``
     - string (path)
     - ``$IACT_SIMULATION_ROOT`` or ``../simulation``
     - Path to the read-only CORSIKA + ``sim_telarray`` tree.
   * - ``custom_cfg_dirs``
     - list[string]
     - ``[]``
     - Extra ``sim_telarray`` config directories prepended via ``-I`` with highest priority.

``[array]``
-----------

.. list-table::
   :header-rows: 1
   :widths: 24 18 14 44

   * - Field
     - Type
     - Default
     - Description
   * - ``site``
     - string
     - ``"LaPalma"``
     - ``"LaPalma"`` (2156 m) or ``"Paranal"`` (2147 m).
   * - ``layout``
     - string
     - ``"baseline"``
     - ``"alpha"`` | ``"baseline"`` | ``"hyper"``.
   * - ``include_lst``
     - bool
     - ``true``
     - Include the 4 LSTs (combine with ``lst1_only`` on La Palma).
   * - ``lst1_only``
     - bool
     - ``false``
     - Include only ``LSTN-01`` (La Palma only).
   * - ``include_mst``
     - bool
     - ``true``
     - Include MSTs from the chosen ``layout``.
   * - ``include_sst``
     - bool
     - ``true``
     - Include SSTs from the chosen ``layout`` (Paranal only).
   * - ``include_magic``
     - bool
     - ``false``
     - Include MAGIC-1 and MAGIC-2 (La Palma only).
   * - ``mst_camera``
     - string
     - ``null``
     - ``"nectarcam"`` or ``"flashcam"`` (defaults to ``nectarcam`` on La Palma, ``flashcam`` on Paranal).
   * - ``custom_telescope_ids``
     - list[string]
     - ``null``
     - Explicit list of telescope labels (e.g. ``["LSTN-01", "LSTN-02", "MAGIC-1", "MAGIC-2"]``); generates ``custom_array.cfg``.
   * - ``stereo_trigger``
     - bool
     - ``true``
     - Set ``false`` to pass ``-DNO_STEREO_TRIGGER``.

``[atmosphere]``
----------------

.. list-table::
   :header-rows: 1
   :widths: 26 16 14 44

   * - Field
     - Type
     - Default
     - Description
   * - ``profile``
     - string
     - ``"winter"``
     - ``"winter"`` | ``"summer"`` | ``"intermediate"`` (La Palma only) | ``"old"``.
   * - ``custom_atmofile``
     - string
     - ``null``
     - Custom ``IACT ATMOFILE`` filename (automatically followed by ``ATMOSPHERE 99 Y``).
   * - ``custom_atmosphere_number``
     - int
     - ``null``
     - Custom CORSIKA ``ATMOSPHERE <n> Y`` number (mutually exclusive with ``custom_atmofile``).
   * - ``year``
     - float
     - ``2025.0``
     - Epoch for IGRF geomagnetic field & declination interpolation.
   * - ``align_b_field``
     - bool
     - ``false``
     - Set ``true`` to zero out geomagnetic declination (``ARRANG 0``).

``[shower]``
------------

Omitted or ignored when ``campaign.mode = "simtel_only"``.

.. list-table::
   :header-rows: 1
   :widths: 22 14 14 14 36

   * - Field
     - Alias
     - Type
     - Default
     - Unit / Description
   * - ``primary``
     - —
     - string
     - ``"gamma"``
     - ``gamma``, ``gamma-diffuse``, ``electron``, ``proton``, ``helium``, ``nitrogen``, ``silicon``, ``iron``, ``muon``, ``muon+``.
   * - ``pointing``
     - —
     - string | float
     - ``"North"``
     - ``"North"``, ``"South"``, ``"East"``, ``"West"``, or astronomical azimuth [deg] (North=0, East=90).
   * - ``zenith_deg``
     - ``zenith``
     - float
     - ``20.0``
     - Zenith angle [deg] in ``[0, 90)``.
   * - ``emin_tev``
     - ``emin``
     - float
     - preset
     - Minimum primary energy **[TeV]** (``> 0``, ``<= emax``).
   * - ``emax_tev``
     - ``emax``
     - float
     - preset
     - Maximum primary energy **[TeV]**.
   * - ``eslope``
     - —
     - float
     - ``-2.0``
     - Differential spectral index.
   * - ``viewcone_deg``
     - ``viewcone``
     - float
     - preset
     - Diffuse viewing cone radius [deg] (``>= 0``).
   * - ``nshow``
     - —
     - int
     - preset
     - Number of showers per run (``>= 1``).
   * - ``nscat``
     - —
     - int
     - preset
     - Core reuse count per shower (``>= 1``).
   * - ``cscat_m``
     - ``cscat``
     - float
     - preset
     - Core scatter radius **[m]** (``> 0``).
   * - ``cersiz``
     - —
     - float
     - ``5.0``
     - Cherenkov photon bunch size limit (``> 0``).
   * - ``fix_height``
     - —
     - string | float
     - ``null``
     - Fixed starting height (e.g. ``"30km"``, ``"30000m"``, ``"3e6cm"``; mutually exclusive with ``fix_depth``).
   * - ``fix_depth_g_cm2``
     - ``fix_depth``
     - float
     - ``null``
     - Fixed starting atmospheric depth **[g/cm²]** (``>= 0``).
   * - ``store_emitter``
     - —
     - bool
     - ``null``
     - Emit ``IACT store-emitter 0|1``.
   * - ``store_particles``
     - —
     - bool
     - ``null``
     - Emit ``IACT store-particles 0|1``.
   * - ``extra_cards``
     - —
     - list[string]
     - ``[]``
     - Raw CORSIKA input lines appended before ``TELFIL``/``EXIT``.

``[runs]``
----------

.. list-table::
   :header-rows: 1
   :widths: 20 14 16 14 36

   * - Field
     - Alias
     - Type
     - Default
     - Description
   * - ``start``
     - —
     - int
     - ``1``
     - Starting run number (mutually exclusive with ``list`` / ``run_numbers``).
   * - ``count``
     - —
     - int
     - ``1``
     - Number of consecutive runs.
   * - ``run_numbers``
     - ``list``
     - list[int]
     - ``null``
     - Explicit list of positive integer run numbers.
   * - ``rn_format``
     - —
     - string
     - ``"%06d"``
     - Printf-style run formatting (produces e.g. ``run000200``).

``[[simtel.variants]]``
-----------------------

One or more ``sim_telarray`` branches executed in parallel by
``multipipe_corsika``. If ``[[simtel.variants]]`` is omitted completely, a
single ``"dark"`` variant is created.

.. list-table::
   :header-rows: 1
   :widths: 22 16 16 46

   * - Field
     - Type
     - Default
     - Description
   * - ``name``
     - string
     - ``"dark"`` (or ``variantN``)
     - Variant name used for ``simtel/<name>/`` and output filenames (``variant1``, ``variant2``, ... when variant tables omit ``name``).
   * - ``moonlight``
     - string
     - ``"dark"``
     - ``"dark"`` | ``"halfmoon"`` | ``"fullmoon"``.
   * - ``nsb_autoscale``
     - bool
     - ``true``
     - Enables ``-DNSB_AUTOSCALE`` in ``dark`` mode when ``nsb_scaling`` is not set to a non-``1.0`` value.
   * - ``nsb_scaling``
     - float
     - ``null``
     - Passes ``-C NSB_SCALING_FACTOR=<f>`` (``> 0``) in ``dark`` mode. Note: values ``!= 1.0`` override ``nsb_autoscale``.
   * - ``offset_deg``
     - float
     - ``0.0``
     - Telescope pointing offset [deg] (``>= 0``).
   * - ``ring_offset``
     - bool
     - ``false``
     - When ``true``, passes ``-C random_viewing_ring=<offset>,<offset>``.
   * - ``defines``
     - list[string]
     - ``[]``
     - Additional ``-D`` preprocessor macros.
   * - ``config_overrides``
     - table
     - ``{}``
     - Additional ``-C key=value`` overrides (e.g. ``{ asum_threshold = 290.0 }``).
   * - ``power_law_index``
     - float
     - primary preset
     - Override ``-C power_law=...`` for ``sim_telarray`` histogram weighting.

``[simtel_only]``
-----------------

Used when ``campaign.mode = "simtel_only"``.

.. list-table::
   :header-rows: 1
   :widths: 22 22 56

   * - Field
     - Type
     - Description
   * - ``from_campaign``
     - string (path)
     - Previous campaign directory; scans ``<from_campaign>/corsika/*.corsika*`` and inherits ``[paths]`` & ``[array]`` from ``<from_campaign>/config.toml``.
   * - ``corsika_files``
     - string | list[string]
     - Explicit list of files, directory path, or glob pattern (e.g. ``"/path/*.corsika.zst"``).

``[pjm]``
---------

.. list-table::
   :header-rows: 1
   :widths: 22 18 14 46

   * - Field
     - Type
     - Default
     - Description
   * - ``enabled``
     - bool
     - ``true``
     - Controls whether ``iactsim preview`` prints a sample PJM script.
   * - ``rscgrp``
     - string
     - ``"gamma"``
     - PJM resource group / queue.
   * - ``vnode``
     - int
     - ``1``
     - Virtual node count (``>= 1``).
   * - ``vnode_core``
     - int
     - ``1``
     - Cores per virtual node (``>= 1``; increase when running multiple concurrent ``[[simtel.variants]]``).
   * - ``elapse``
     - string
     - ``"03:00:00"``
     - Walltime limit.
   * - ``job_name_prefix``
     - string
     - ``campaign.name``
     - Job name prefix (truncated to 63 chars with run tag).
   * - ``conda_activate``
     - string (path)
     - ``null``
     - Path to Conda ``activate`` script sourced on compute nodes (ensures Python & ``zstd``).
   * - ``conda_env``
     - string
     - ``null``
     - Conda environment name passed to ``activate``.
   * - ``extra_setup_cmds``
     - list[string]
     - ``[]``
     - Extra shell commands inserted before ``iactsim run``.
   * - ``extra_pjm_options``
     - table
     - ``{}``
     - Extra keyword options forwarded to ``simplepjsub.PJM(...)``.

Standardized Output Naming
--------------------------

- **CORSIKA**: ``{primary}_za{za}_az{az}_run{run:06d}.corsika.zst``
- **sim_telarray**: ``{primary}_za{za}_az{az}_run{run:06d}_{site}_{array_tag}_{variant}.{simtel.zst|hdata.zst|log.gz}``

Example: ``gamma_za70_az0_run000200_LaPalma_4LST2MAGIC_dark.simtel.zst``.
