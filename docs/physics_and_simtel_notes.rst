Physics & sim_telarray Notes
============================

This page documents the underlying CORSIKA and ``sim_telarray`` conventions
that ``iact-sim`` encodes and validates automatically.

1. How ``sim_telarray`` Resolves Subarrays
------------------------------------------

Subarray selection works across two coordinated stages:

1. **CORSIKA** defines which telescopes exist via ``TELESCOPE x y z r`` lines
   ordered strictly as ``LST -> MST -> MAGIC`` (La Palma) or
   ``LST -> MST -> SST -> SCT`` (Paranal).
2. **``sim_telarray``** reads ``NUM_TELESCOPES`` (passed via
   ``-DNUM_TELESCOPES=<N>``) and maps it to telescope types in
   ``CTA-PROD6-LaPalma-Array.cfg`` / ``CTA-PROD6-Paranal-Array.cfg``:

   - ``NUM_TELESCOPES = 1`` → 1 LST (``LST1_MONO``)
   - ``NUM_TELESCOPES = 3`` → 1 LST + 2 MAGIC (``LST1_MONO``)
   - ``NUM_TELESCOPES = 4`` → 4 LST subarray
   - ``NUM_TELESCOPES = 6`` → 4 LST + 2 MAGIC
   - ``NUM_TELESCOPES = 13`` → Alpha (4 LST + 9 MST)
   - ``NUM_TELESCOPES = 15`` → 15 MST (with ``-DMST_ONLY``) or Alpha+ (4 LST + 9 MST + 2 MAGIC)
   - ``NUM_TELESCOPES = 19 / 21`` → Baseline (4 LST + 15 MST) / Baseline+ (+ 2 MAGIC)
   - ``NUM_TELESCOPES = 30 / 32`` → Hyper (4 LST + 26 MST) / Hyper+ (+ 2 MAGIC)

   It then loads ``array_trigger_prod6_lapalma_<LST>_<MST>_<MAGIC>.dat``.

Caveats Handled by ``iact-sim``
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

- **Missing upstream ``4_9_2`` trigger file**: La Palma Alpha+ (4 LST + 9 MST +
  2 MAGIC) is listed in ``CTA-PROD6-LaPalma-Array.cfg``, but
  ``array_trigger_prod6_lapalma_4_9_2.dat`` is missing in ``sim_telarray/cfg/CTA/``.
  ``iactsim check`` catches missing trigger files during pre-flight validation
  (searching ``custom_cfg_dirs`` first, then ``sim_telarray/cfg/CTA/``).
- **Custom subarrays**: When ``custom_telescope_ids`` (or an unsupported count
  combination) is used, ``iactsim`` generates ``generated/custom_array.cfg``
  while still including official telescope/camera configs via ``-I``. Custom
  arrays use generic ``trigger_telescopes = 2`` with ``array_trigger = none``
  (they do not inherit an official ``array_trigger_*.dat`` pattern). If a
  custom selection contains only ``LSTN-01``, ``#define LST1_MONO 1`` is
  preserved automatically.

2. Coordinate System & Geomagnetic Declination
----------------------------------------------

- **Astronomical Azimuth (``AZM``)**: Clockwise from geographic North
  (``North=0°``, ``East=90°``, ``South=180°``, ``West=270°``), indicating where
  showers arrive *from*.
- **CORSIKA ``PHIP`` & ``ARRANG``**: ``PHIP`` is the particle propagation
  direction relative to geomagnetic North, and ``ARRANG`` rotates the array
  coordinate system by the geomagnetic declination ``declination_deg``:

  .. math::

     \mathrm{PHIP} = \mathrm{declination\_deg} + 180^\circ - \mathrm{AZM}

- **Upstream interpolation bug fixed**: The bundled Prod6 ``.inc`` templates
  contain a typo (``BFDECL2025 - BFDECL2025``) that freezes declination at the
  2020 value for custom years. ``iact-sim`` performs the true linear
  interpolation between the 2020 and 2025 IGRF reference points.
- **CORSIKA float32 rounding**: Because CORSIKA computes ``CORSIKA_PHI`` in
  single precision (e.g. ``0.000301297`` for ``North``), ``iact-sim`` prefers
  ``AZM`` when present and snaps values within ``0.005°`` of integers so output
  filenames cleanly read ``az0``.

3. Moonlight & NSB Scaling (``dark`` vs ``halfmoon`` vs ``fullmoon``)
---------------------------------------------------------------------

CORSIKA simulates only air showers and Cherenkov photons; night-sky background
(NSB) is injected by ``sim_telarray``:

.. list-table::
   :header-rows: 1
   :widths: 18 32 22 28

   * - Mode
     - NSB Level (20° reference)
     - Zenith Autoscaling
     - LST Trigger Behavior
   * - ``dark``
     - LST-1: ~0.241 GHz, LST 2-4: ~0.250 GHz, MAGIC-1: ~0.117 GHz
     - ``-DNSB_AUTOSCALE`` (when ``nsb_scaling`` is unset or ``1.0``)
     - ``asum_threshold = 260.7 mV``
   * - ``halfmoon``
     - ~5x dark (fixed): LST-1: 1.175 GHz, LST 2-4: 1.211 GHz, MAGIC-1: 0.611 GHz
     - Disabled
     - ``asum_threshold = 319.1 mV``
   * - ``fullmoon``
     - ~25–30x dark
     - Disabled
     - **LST triggers disabled** (SST/SCT only)

.. warning::
   1. In ``sim_telarray`` (``sim_config.c``), ``nsb_autoscale_airmass`` is only
      applied when ``nsb_scaling_factor == 1.0``. Setting ``nsb_scaling`` to any
      other value (e.g. ``2.0``) overrides zenith-dependent autoscaling.
   2. In ``MAGIC1.cfg`` / ``MAGIC2.cfg``, ``-DHALFMOON`` increases
      ``nightsky_background`` without raising ``discriminator_threshold``
      (4 mV). Override it explicitly via ``config_overrides`` if needed.

4. Atmospheric Profiles, ``FIXHEI``, Seeds, and ``zstd``
--------------------------------------------------------

- **``IACT ATMOFILE`` ordering**: CORSIKA requires ``IACT ATMOFILE <fname>`` to
  appear *before* ``ATMOSPHERE 99 Y``; ``iact-sim`` enforces this ordering.
- **Seed reproducibility**: ``corsika_autoinputs`` replaces the placeholder
  ``SEED`` lines per run. ``iact-sim`` archives each run's actual
  ``work/runXXXXXX/input`` to ``logs/corsika/runXXXXXX.input``.
- **Stack limit & ``zstd``**: Both the local runner and generated PJM scripts
  raise the soft stack limit (``ulimit -S -s 12000``) and require ``zstd`` on
  ``PATH``.
