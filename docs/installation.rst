Installation
============

Prerequisites
-------------

1. **Python >= 3.11** (uses the standard-library ``tomllib`` module; core
   execution has zero third-party Python dependencies).
2. **A compiled CORSIKA + sim_telarray tree** (referred to as
   ``simulation_root`` in TOML configs), containing:

   - ``corsika-run/corsika`` (plus its adjacent runtime physics tables and
     ``atmprof*.dat`` files)
   - ``sim_telarray/bin/corsika_autoinputs``
   - ``sim_telarray/bin/multipipe_corsika``
   - ``sim_telarray/bin/sim_telarray``
   - ``hessioxxx/lib`` and ``stdtools/lib``
   - ``sim_telarray/cfg/``

3. **``zstd`` on ``PATH``**: ``libhessio.so`` invokes ``zstd`` via ``popen``
   when reading or writing ``.zst`` files. On clusters where ``zstd`` lives in a
   Conda environment, configure ``[pjm].conda_activate`` and ``conda_env`` so
   compute nodes activate it automatically.
4. **Optional: ``simplepjsub``** for Fujitsu PJM job submission (``iactsim submit``).

Install Package
---------------

.. code-block:: bash

   git clone git@github.com:zhipzhang/iact-sim.git
   cd iact-sim
   pip install --no-build-isolation --no-deps -e .

Optional extras:

.. code-block:: bash

   # Development / unit tests
   pip install -e ".[dev]"

   # Sphinx documentation build
   pip install -e ".[docs]"

Verify Installation
-------------------

.. code-block:: bash

   iactsim --help
   iactsim presets --site LaPalma
