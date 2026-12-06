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


def _replace_cmd_option(cmd: list[str], key: str, new_value: str) -> tuple[list[str], Path | None]:
    """Replace ``-C key=...`` in *cmd* and return ``(updated_cmd, original_path)``."""
    updated = list(cmd)
    prefix = f"{key}="
    original: Path | None = None
    for idx, token in enumerate(updated):
        if token.startswith(prefix):
            original = Path(token[len(prefix) :])
            updated[idx] = f"{prefix}{new_value}"
            break
    return updated, original


def _write_worker_status(
    layout: CampaignLayout,
    status_key: str,
    payload: dict[str, Any],
) -> None:
    status_path = layout.status_dir / f".worker_{status_key}.json"
    tmp_path = layout.status_dir / f".worker_{status_key}.tmp.{os.getpid()}.json"
    status_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    tmp_path.replace(status_path)


def run_simtel_worker(resolved_config_path: Path, variant_name: str) -> int:
    """Execute ``sim_telarray`` for *variant_name* using atomic temp outputs and gzipped logs."""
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
    run_number, _, _, _, _, _ = resolve_runtime_metadata(config, os.environ)
    pid = os.getpid()

    # Write to temporary paths (preserving .zst extension for libhessio) so retries never append
    # and partial crashes never pollute final output paths.
    cmd, final_out = _replace_cmd_option(cmd, "output_file", "")
    cmd, final_hist = _replace_cmd_option(cmd, "histogram_file", "")
    assert final_out is not None and final_hist is not None

    tmp_out = final_out.parent / f".{final_out.stem}.tmp.{pid}.simtel.zst"
    tmp_hist = final_hist.parent / f".{final_hist.stem}.tmp.{pid}.hdata.zst"
    tmp_log = log_gz_path.parent / f".{log_gz_path.name}.tmp.{pid}"

    cmd, _ = _replace_cmd_option(cmd, "output_file", str(tmp_out))
    cmd, _ = _replace_cmd_option(cmd, "histogram_file", str(tmp_hist))

    for p in (final_out, final_hist, log_gz_path):
        p.parent.mkdir(parents=True, exist_ok=True)

    simtel_cwd = config.paths.simulation_root / "sim_telarray"
    saw_finished_marker = False
    rc = 1

    try:
        proc = subprocess.Popen(
            cmd,
            cwd=str(simtel_cwd),
            stdin=sys.stdin.buffer,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
        )
        assert proc.stdout is not None
        with gzip.open(tmp_log, "wb") as gz_handle:
            gz_handle.write(f"iact-sim sim_telarray command: {' '.join(cmd)}\n".encode("utf-8"))
            tail_bytes = b""
            while True:
                chunk = proc.stdout.read(65536)
                if not chunk:
                    break
                gz_handle.write(chunk)
                combined = tail_bytes + chunk
                if b"Sim_telarray finished" in combined or b"\nFinished.\n" in combined:
                    saw_finished_marker = True
                tail_bytes = combined[-128:]
        rc = proc.wait()

        outputs_valid = (
            rc == 0
            and saw_finished_marker
            and tmp_out.is_file()
            and tmp_out.stat().st_size > 0
        )
        if outputs_valid:
            tmp_out.replace(final_out)
            if tmp_hist.is_file():
                tmp_hist.replace(final_hist)
            tmp_log.replace(log_gz_path)
        else:
            # Preserve log on failure for debugging, clean partial data outputs
            tmp_out.unlink(missing_ok=True)
            tmp_hist.unlink(missing_ok=True)
            if tmp_log.is_file():
                tmp_log.replace(log_gz_path)
            if rc == 0:
                rc = 1

        _write_worker_status(
            layout,
            f"{variant_name}_run{run_number:06d}",
            {
                "variant": variant_name,
                "run_number": run_number,
                "status": "ok" if outputs_valid else "failed",
                "exit_code": rc,
                "saw_finished_marker": saw_finished_marker,
                "output_file": str(final_out),
            },
        )
        return rc
    except Exception:
        tmp_out.unlink(missing_ok=True)
        tmp_hist.unlink(missing_ok=True)
        tmp_log.unlink(missing_ok=True)
        raise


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
