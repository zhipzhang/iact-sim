"""Local execution runner for CORSIKA and sim_telarray jobs."""

from __future__ import annotations

import json
import os
import resource
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import SimulationConfig
from .corsika import render_corsika_input_card
from .layout import (
    CampaignLayout,
    build_corsika_filename,
    build_simtel_stem,
    format_run_tag,
)
from .presets import (
    compute_corsika_azimuth_deg,
    compute_geomagnetic_parameters,
    get_primary_preset,
    get_site_preset,
)
from .simtel import render_custom_array_cfg, render_multipipe_config


def ensure_stack_limit(min_kilobytes: int = 12000) -> None:
    """Raise soft stack limit to at least *min_kilobytes* if permitted."""
    try:
        soft, hard = resource.getrlimit(resource.RLIMIT_STACK)
        target = min_kilobytes * 1024
        if soft != resource.RLIM_INFINITY and soft < target:
            new_soft = target if hard == resource.RLIM_INFINITY else min(target, hard)
            if new_soft > soft:
                resource.setrlimit(resource.RLIMIT_STACK, (new_soft, hard))
    except (OSError, ValueError):
        pass


def build_runtime_environment(
    config: SimulationConfig,
    layout: CampaignLayout,
) -> dict[str, str]:
    """Construct clean subprocess environment for CORSIKA and sim_telarray binaries."""
    env = os.environ.copy()
    sim_root = config.paths.simulation_root

    simtel_dir = sim_root / "sim_telarray"
    corsika_dir = sim_root / "corsika-run"
    hessio_lib = sim_root / "hessioxxx/lib"
    stdtools_lib = sim_root / "stdtools/lib"

    ld_parts = [str(hessio_lib), str(stdtools_lib)]
    if env.get("LD_LIBRARY_PATH"):
        ld_parts.append(env["LD_LIBRARY_PATH"])
    env["LD_LIBRARY_PATH"] = ":".join(ld_parts)

    path_parts = [str(simtel_dir / "bin"), str(sim_root / "hessioxxx/bin")]
    zstd_path = shutil.which("zstd")
    if zstd_path:
        path_parts.append(str(Path(zstd_path).parent))
    if env.get("PATH"):
        path_parts.append(env["PATH"])
    env["PATH"] = ":".join(path_parts)

    env["SIM_TELARRAY_PATH"] = str(simtel_dir)
    env["CORSIKA_PATH"] = str(corsika_dir)
    env["CORSIKA_DATA"] = str(layout.work_dir)
    env["SIM_TELARRAY_DATA"] = str(layout.campaign_dir / "simtel")
    return env


def _atomic_write_text(path: Path, content: str) -> None:
    """Write *content* atomically via temp file + replace, skipping if unchanged."""
    if path.is_file():
        try:
            if path.read_text(encoding="utf-8") == content:
                return
        except OSError:
            pass
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.parent / f".{path.name}.tmp.{os.getpid()}"
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(path)


def prepare_campaign(
    config: SimulationConfig,
    source_toml_path: Path | None = None,
) -> CampaignLayout:
    """Create campaign directories, snapshot configs, and write generated templates."""
    layout = CampaignLayout.from_config(config)
    layout.ensure_directories(config)

    if source_toml_path is not None:
        src = source_toml_path.resolve()
        dst = layout.config_snapshot_path.resolve()
        if src != dst:
            _atomic_write_text(dst, src.read_text(encoding="utf-8"))

    _atomic_write_text(
        layout.resolved_config_json_path,
        json.dumps(config.to_serializable_dict(), indent=2) + "\n",
    )

    resolved_array = config.resolve_array()

    if config.campaign.mode != "simtel_only":
        corsika_card = render_corsika_input_card(config, resolved_array, layout)
        _atomic_write_text(layout.corsika_template_path, corsika_card)

    if config.campaign.mode != "corsika_only":
        if resolved_array.requires_custom_simtel_cfg:
            custom_cfg = render_custom_array_cfg(config, resolved_array)
            _atomic_write_text(layout.custom_array_cfg_path, custom_cfg)
        multipipe_cfg = render_multipipe_config(config, layout)
        _atomic_write_text(layout.multipipe_cfg_path, multipipe_cfg)

    return layout


def expected_outputs_for_run(
    config: SimulationConfig,
    layout: CampaignLayout,
    run_number: int,
) -> list[Path]:
    """Return list of expected non-empty output files for a single CORSIKA run."""
    outputs: list[Path] = []
    if config.campaign.mode in ("pipe_and_keep", "corsika_only"):
        site_preset = get_site_preset(config.array.site)
        primary_name = get_primary_preset(config.shower.primary).canonical_name
        decl, _, _ = compute_geomagnetic_parameters(
            site_preset.site_key, config.atmosphere.year, config.atmosphere.align_b_field
        )
        az_deg, _ = compute_corsika_azimuth_deg(config.shower.pointing, decl)
        outputs.append(
            layout.corsika_output_dir
            / build_corsika_filename(
                primary_name=primary_name,
                zenith_deg=config.shower.zenith_deg,
                azimuth_deg=az_deg,
                run_number=run_number,
                rn_format=config.runs.rn_format,
            )
        )
    if config.campaign.mode in ("pipe", "pipe_and_keep"):
        for variant in config.simtel_variants:
            stem = build_simtel_stem(config, variant.name, run_number)
            vdirs = layout.simtel_variant_dirs(variant.name)
            outputs.append(vdirs.data_dir / f"{stem}.simtel.zst")
    return outputs


def _write_status_marker(status_path: Path, payload: dict[str, Any]) -> None:
    _atomic_write_text(status_path, json.dumps(payload, indent=2) + "\n")


def _corsika_log_completed(log_path: Path) -> bool:
    if not log_path.is_file():
        return False
    try:
        # Read tail of log for CORSIKA's canonical completion banner
        with log_path.open("rb") as handle:
            handle.seek(0, os.SEEK_END)
            size = handle.tell()
            handle.seek(max(0, size - 8192))
            tail = handle.read().decode("utf-8", errors="replace")
        return "END OF RUN" in tail
    except OSError:
        return False


def _collect_variant_worker_results(
    config: SimulationConfig,
    layout: CampaignLayout,
    run_number: int,
) -> tuple[bool, list[str], list[str]]:
    """Verify every sim_telarray worker branch succeeded independently of multipipe."""
    if config.campaign.mode == "corsika_only":
        return True, [], []

    all_ok = True
    failed_variants: list[str] = []
    outputs: list[str] = []
    for variant in config.simtel_variants:
        marker = layout.status_dir / f".worker_{variant.name}_run{run_number:06d}.json"
        if not marker.is_file():
            all_ok = False
            failed_variants.append(variant.name)
            continue
        info = json.loads(marker.read_text(encoding="utf-8"))
        out_path = info.get("output_file")
        if out_path:
            outputs.append(out_path)
        if info.get("status") != "ok":
            all_ok = False
            failed_variants.append(variant.name)
    return all_ok, failed_variants, outputs


def run_single_corsika_job(
    config: SimulationConfig,
    layout: CampaignLayout,
    run_number: int,
    cleanup_work_override: bool | None = None,
) -> int:
    """Execute one CORSIKA (+ optional multipipe sim_telarray) run locally."""
    if shutil.which("zstd") is None:
        raise RuntimeError(
            "'zstd' executable was not found on PATH. Activate the conda environment first."
        )

    ensure_stack_limit()
    env = build_runtime_environment(config, layout)
    resolved_array = config.resolve_array()

    run_tag = format_run_tag(run_number, config.runs.rn_format)
    per_run_input = layout.work_dir / f"inputs.{run_tag}.{os.getpid()}.tmp"
    per_run_input.write_text(
        render_corsika_input_card(
            config, resolved_array, layout, run_number_for_output=run_number
        ),
        encoding="utf-8",
    )

    corsika_autoinputs = config.paths.simulation_root / "sim_telarray/bin/corsika_autoinputs"
    corsika_binary = config.paths.simulation_root / "corsika-run/corsika"

    cmd = [
        str(corsika_autoinputs),
        "--run",
        str(corsika_binary),
        "--run-number",
        str(run_number),
        "-p",
        str(layout.work_dir),
        str(per_run_input),
    ]

    started = time.monotonic()
    try:
        proc = subprocess.run(cmd, env=env, cwd=str(layout.work_dir))
        exit_code = proc.returncode
    finally:
        per_run_input.unlink(missing_ok=True)

    wall_seconds = round(time.monotonic() - started, 2)

    # Archive real CORSIKA input (with regenerated SEEDs) & run log
    corsika_run_dir = layout.work_dir / f"run{run_number:06d}"
    archived_input = layout.corsika_log_dir / f"{run_tag}.input"
    archived_log = layout.corsika_log_dir / f"{run_tag}.log"
    if (corsika_run_dir / "input").is_file():
        shutil.copy2(corsika_run_dir / "input", archived_input)
    raw_log = corsika_run_dir / f"run{run_number}.log"
    if raw_log.is_file():
        shutil.copy2(raw_log, archived_log)

    expected = expected_outputs_for_run(config, layout, run_number)
    missing_or_empty = [
        str(path) for path in expected if not (path.is_file() and path.stat().st_size > 0)
    ]
    corsika_ok = _corsika_log_completed(archived_log)
    workers_ok, failed_variants, _ = _collect_variant_worker_results(config, layout, run_number)

    succeeded = (
        exit_code == 0
        and corsika_ok
        and workers_ok
        and not missing_or_empty
    )
    should_cleanup = (
        config.campaign.cleanup_work
        if cleanup_work_override is None
        else cleanup_work_override
    )
    if succeeded and should_cleanup and corsika_run_dir.is_dir():
        shutil.rmtree(corsika_run_dir, ignore_errors=True)

    _write_status_marker(
        layout.status_file_for_run(run_number, config.runs.rn_format),
        {
            "run_number": run_number,
            "mode": config.campaign.mode,
            "status": "ok" if succeeded else "failed",
            "exit_code": exit_code,
            "corsika_log_completed": corsika_ok,
            "failed_variants": failed_variants,
            "wall_seconds": wall_seconds,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "outputs": [str(p) for p in expected],
            "missing_or_empty_outputs": missing_or_empty,
            "archived_input": str(archived_input) if archived_input.is_file() else None,
            "archived_log": str(archived_log) if archived_log.is_file() else None,
        },
    )

    if exit_code != 0:
        return exit_code
    if not succeeded:
        return 1
    return 0


def run_single_simtel_only_job(
    config: SimulationConfig,
    layout: CampaignLayout,
    corsika_file_path: Path,
) -> int:
    """Reprocess a single existing CORSIKA file through ``multipipe_corsika``."""
    if shutil.which("zstd") is None:
        raise RuntimeError(
            "'zstd' executable was not found on PATH. Activate the conda environment first."
        )

    ensure_stack_limit()
    env = build_runtime_environment(config, layout)
    multipipe_bin = config.paths.simulation_root / "sim_telarray/bin/multipipe_corsika"
    cmd = [
        str(multipipe_bin),
        "-c",
        str(layout.multipipe_cfg_path),
        str(corsika_file_path),
    ]

    started = time.monotonic()
    proc = subprocess.run(cmd, env=env, cwd=str(config.paths.simulation_root / "sim_telarray"))
    wall_seconds = round(time.monotonic() - started, 2)

    # Identify the worker markers created for this run
    worker_markers = sorted(layout.status_dir.glob(".worker_*.json"))
    outputs: list[str] = []
    failed_variants: list[str] = []
    variant_names = {v.name for v in config.simtel_variants}
    matched_variants: set[str] = set()
    for marker in worker_markers:
        info = json.loads(marker.read_text(encoding="utf-8"))
        vname = info.get("variant")
        if vname in variant_names:
            out_file = info.get("output_file")
            if out_file:
                out_path = Path(out_file)
                if out_path.is_file() and out_path.stat().st_size > 0:
                    outputs.append(str(out_path))
                    if info.get("status") == "ok":
                        matched_variants.add(vname)
                    else:
                        failed_variants.append(vname)
                else:
                    failed_variants.append(vname)

    succeeded = (
        proc.returncode == 0
        and not failed_variants
        and matched_variants == variant_names
    )

    status_key = corsika_file_path.name.replace(".corsika.zst", "").replace(".corsika", "")
    status_path = layout.status_dir / f"{status_key}.json"
    _write_status_marker(
        status_path,
        {
            "corsika_file": str(corsika_file_path),
            "mode": "simtel_only",
            "status": "ok" if succeeded else "failed",
            "exit_code": proc.returncode,
            "failed_variants": sorted(set(failed_variants)),
            "outputs": sorted(set(outputs)),
            "wall_seconds": wall_seconds,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        },
    )
    if proc.returncode != 0:
        return proc.returncode
    return 0 if succeeded else 1
