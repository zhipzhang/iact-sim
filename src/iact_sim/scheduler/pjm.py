"""Fujitsu PJM batch submission backend using ``simplepjsub``."""

from __future__ import annotations

import json
import shlex
from pathlib import Path
from typing import Any

from ..config import SimulationConfig, resolve_simtel_only_files
from ..layout import CampaignLayout, format_run_tag, record_submission
from ..runner import expected_outputs_for_run


def _setup_commands(config: SimulationConfig) -> list[str]:
    cmds = ["set -euo pipefail", "ulimit -S -s 12000 || true"]
    if config.pjm.conda_activate is not None:
        activate_path = shlex.quote(str(config.pjm.conda_activate))
        if config.pjm.conda_env:
            cmds.append(f"source {activate_path} {shlex.quote(config.pjm.conda_env)}")
        else:
            cmds.append(f"source {activate_path}")
    cmds.extend(config.pjm.extra_setup_cmds)
    return cmds


def _create_pjm_job(
    config: SimulationConfig,
    layout: CampaignLayout,
    job_name: str,
    run_command: str,
):
    try:
        from simplepjsub import PJM
    except ImportError as exc:
        raise RuntimeError(
            "simplepjsub is required for PJM submission. "
            "Install it or run locally with 'iactsim run'."
        ) from exc

    job = PJM(
        name=job_name,
        rscgrp=config.pjm.rscgrp,
        vnode=config.pjm.vnode,
        vnode_core=config.pjm.vnode_core,
        elapse=config.pjm.elapse,
        out=str(layout.pjm_log_dir / f"{PJM.JOB_NAME}.{PJM.JOB_ID}.out"),
        err=str(layout.pjm_log_dir / f"{PJM.JOB_NAME}.{PJM.JOB_ID}.err"),
        **config.pjm.extra_pjm_options,
    )
    for line in _setup_commands(config):
        job.add_cmd(line)
    job.add_cmd(run_command)
    return job


def build_pjm_job_script(
    config: SimulationConfig,
    layout: CampaignLayout,
    run_number: int | None = None,
    corsika_file: Path | None = None,
) -> str:
    """Render a PJM job script string without submitting it."""
    prefix = config.pjm.job_name_prefix or layout.campaign_name
    if corsika_file is not None:
        stem = corsika_file.name.replace(".corsika.zst", "").replace(".corsika", "")
        job_name = f"{prefix}_{stem}"[:63]
        cmd = (
            f"iactsim run {shlex.quote(str(layout.config_snapshot_path))} "
            f"--corsika-file {shlex.quote(str(corsika_file))}"
        )
    else:
        assert run_number is not None
        run_tag = format_run_tag(run_number, config.runs.rn_format)
        job_name = f"{prefix}_{run_tag}"[:63]
        cmd = (
            f"iactsim run {shlex.quote(str(layout.config_snapshot_path))} "
            f"--run-number {run_number}"
        )
    job = _create_pjm_job(config, layout, job_name, cmd)
    return job.to_string()


def _is_run_completed(
    config: SimulationConfig,
    layout: CampaignLayout,
    run_number: int,
) -> bool:
    status_file = layout.status_file_for_run(run_number, config.runs.rn_format)
    if not status_file.is_file():
        return False
    data = json.loads(status_file.read_text(encoding="utf-8"))
    if data.get("status") != "ok":
        return False
    expected = expected_outputs_for_run(config, layout, run_number)
    return all(path.is_file() and path.stat().st_size > 0 for path in expected)


def _is_offline_job_completed(status_file: Path) -> bool:
    if not status_file.is_file():
        return False
    data = json.loads(status_file.read_text(encoding="utf-8"))
    if data.get("status") != "ok":
        return False
    outputs = data.get("outputs") or []
    if not outputs:
        return False
    return all(Path(p).is_file() and Path(p).stat().st_size > 0 for p in outputs)


def submit_campaign_pjm(
    config: SimulationConfig,
    layout: CampaignLayout,
    dry_run: bool = False,
    skip_existing: bool = False,
    limit: int | None = None,
) -> list[dict[str, Any]]:
    """Submit all pending runs (or CORSIKA files) in *config* to PJM."""
    if limit is not None and limit < 1:
        raise ValueError(f"limit must be >= 1, got {limit}")

    prefix = config.pjm.job_name_prefix or layout.campaign_name
    submitted: list[dict[str, Any]] = []

    try:
        if config.campaign.mode == "simtel_only":
            targets = resolve_simtel_only_files(config)
            if limit is not None:
                targets = targets[:limit]
            for corsika_file in targets:
                stem = corsika_file.name.replace(".corsika.zst", "").replace(".corsika", "")
                status_file = layout.status_dir / f"{stem}.json"
                if skip_existing and _is_offline_job_completed(status_file):
                    continue
                job_name = f"{prefix}_{stem}"[:63]
                cmd = (
                    f"iactsim run {shlex.quote(str(layout.config_snapshot_path))} "
                    f"--corsika-file {shlex.quote(str(corsika_file))}"
                )
                job = _create_pjm_job(config, layout, job_name, cmd)
                script_path = layout.pjm_scripts_dir / f"{stem}.pjm.sh"
                script_path.write_text(job.to_string() + "\n", encoding="utf-8")
                job_id = None if dry_run else job.pjsub(verbose=False)
                submitted.append(
                    {
                        "corsika_file": str(corsika_file),
                        "job_name": job_name,
                        "job_id": job_id,
                        "script_path": str(script_path),
                    }
                )
        else:
            run_numbers = config.runs.resolve_run_numbers()
            if limit is not None:
                run_numbers = run_numbers[:limit]
            for run_number in run_numbers:
                if skip_existing and _is_run_completed(config, layout, run_number):
                    continue
                run_tag = format_run_tag(run_number, config.runs.rn_format)
                job_name = f"{prefix}_{run_tag}"[:63]
                cmd = (
                    f"iactsim run {shlex.quote(str(layout.config_snapshot_path))} "
                    f"--run-number {run_number}"
                )
                job = _create_pjm_job(config, layout, job_name, cmd)
                script_path = layout.pjm_scripts_dir / f"{run_tag}.pjm.sh"
                script_path.write_text(job.to_string() + "\n", encoding="utf-8")
                job_id = None if dry_run else job.pjsub(verbose=False)
                submitted.append(
                    {
                        "run_number": run_number,
                        "job_name": job_name,
                        "job_id": job_id,
                        "script_path": str(script_path),
                    }
                )
    finally:
        if submitted:
            record_submission(layout, config, submitted, dry_run=dry_run)

    return submitted
