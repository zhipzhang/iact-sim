"""Lightweight stdin workers invoked by multipipe_corsika."""

from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from .config import (
    ArrayConfig,
    AtmosphereConfig,
    CampaignConfig,
    PathsConfig,
    PjmConfig,
    RunsConfig,
    ShowerConfig,
    SimtelOnlyConfig,
    SimtelVariantConfig,
    SimulationConfig,
)
from .layout import CampaignLayout, build_corsika_filename
from .simtel import build_simtel_command, resolve_runtime_metadata


def load_resolved_config_json(json_path: Path) -> SimulationConfig:
    """Reconstruct :class:`SimulationConfig` from ``resolved_config.json``."""
    data: dict[str, Any] = json.loads(json_path.read_text(encoding="utf-8"))
    camp = data["campaign"]
    paths = data["paths"]
    array = data["array"]
    atmo = data["atmosphere"]
    shower = data["shower"]
    runs = data["runs"]
    simtel_only = data["simtel_only"]
    pjm = data["pjm"]

    return SimulationConfig(
        campaign=CampaignConfig(
            name=camp.get("name"),
            output_root=Path(camp["output_root"]),
            mode=camp["mode"],
            cleanup_work=camp["cleanup_work"],
            filename_template=camp.get("filename_template"),
        ),
        paths=PathsConfig(
            simulation_root=Path(paths["simulation_root"]),
            custom_cfg_dirs=[Path(p) for p in paths.get("custom_cfg_dirs", [])],
        ),
        array=ArrayConfig(**array),
        atmosphere=AtmosphereConfig(**atmo),
        shower=ShowerConfig(**shower),
        runs=RunsConfig(**runs),
        simtel_variants=[
            SimtelVariantConfig(**item) for item in data["simtel_variants"]
        ],
        simtel_only=SimtelOnlyConfig(
            from_campaign=(
                Path(simtel_only["from_campaign"])
                if simtel_only.get("from_campaign")
                else None
            ),
            corsika_files=simtel_only.get("corsika_files"),
        ),
        pjm=PjmConfig(
            enabled=pjm["enabled"],
            rscgrp=pjm["rscgrp"],
            vnode=pjm["vnode"],
            vnode_core=pjm["vnode_core"],
            elapse=pjm["elapse"],
            job_name_prefix=pjm.get("job_name_prefix"),
            conda_activate=Path(pjm["conda_activate"]) if pjm.get("conda_activate") else None,
            conda_env=pjm.get("conda_env"),
            extra_setup_cmds=pjm.get("extra_setup_cmds", []),
            extra_pjm_options=pjm.get("extra_pjm_options", {}),
        ),
    )


def run_simtel_worker(resolved_config_path: Path, variant_name: str) -> int:
    """Execute ``sim_telarray`` for *variant_name*, streaming stdin and gzipping logs."""
    config = load_resolved_config_json(resolved_config_path)
    layout = CampaignLayout.from_config(config)
    resolved_array = config.resolve_array()

    variant = next((v for v in config.simtel_variants if v.name == variant_name), None)
    if variant is None:
        print(f"simtel_worker: unknown variant {variant_name!r}", file=sys.stderr)
        return 2

    cmd, log_gz_path = build_simtel_command(
        config=config,
        resolved_array=resolved_array,
        variant=variant,
        layout=layout,
        runtime_env=os.environ,
    )
    log_gz_path.parent.mkdir(parents=True, exist_ok=True)
    simtel_cwd = config.paths.simulation_root / "sim_telarray"

    proc = subprocess.Popen(
        cmd,
        cwd=str(simtel_cwd),
        stdin=sys.stdin.buffer,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    assert proc.stdout is not None
    with gzip.open(log_gz_path, "wb") as gz_handle:
        gz_handle.write(f"iact-sim sim_telarray command: {' '.join(cmd)}\n".encode("utf-8"))
        while True:
            chunk = proc.stdout.read(65536)
            if not chunk:
                break
            gz_handle.write(chunk)
    return proc.wait()


def run_corsika_archive_worker(resolved_config_path: Path) -> int:
    """Compress stdin CORSIKA stream via ``zstd`` into the canonical ``corsika/`` file."""
    config = load_resolved_config_json(resolved_config_path)
    layout = CampaignLayout.from_config(config)
    run_number, primary_name, zenith_deg, azimuth_deg, _, _ = resolve_runtime_metadata(
        config, os.environ
    )

    out_name = build_corsika_filename(
        primary_name=primary_name,
        zenith_deg=zenith_deg,
        azimuth_deg=azimuth_deg,
        run_number=run_number,
        rn_format=config.runs.rn_format,
    )
    layout.corsika_output_dir.mkdir(parents=True, exist_ok=True)
    final_path = layout.corsika_output_dir / out_name
    tmp_path = layout.corsika_output_dir / f".{out_name}.tmp.{os.getpid()}"

    zstd_bin = shutil.which("zstd")
    if zstd_bin is None:
        print("corsika_archive_worker: 'zstd' not found on PATH", file=sys.stderr)
        return 127

    try:
        with tmp_path.open("wb") as out_handle:
            proc = subprocess.Popen(
                [zstd_bin, "-c"],
                stdin=sys.stdin.buffer,
                stdout=out_handle,
            )
            rc = proc.wait()
        if rc != 0:
            tmp_path.unlink(missing_ok=True)
            return rc
        tmp_path.replace(final_path)
        return 0
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for ``python -m iact_sim.simtel_worker``."""
    parser = argparse.ArgumentParser(prog="iact_sim.simtel_worker")
    parser.add_argument("--resolved-config", required=True, type=Path)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--variant", help="Simtel variant name to execute")
    group.add_argument(
        "--archive-corsika",
        action="store_true",
        help="Archive stdin CORSIKA stream to corsika/*.corsika.zst",
    )
    args = parser.parse_args(argv)

    if args.archive_corsika:
        return run_corsika_archive_worker(args.resolved_config)
    return run_simtel_worker(args.resolved_config, args.variant)


if __name__ == "__main__":
    raise SystemExit(main())
