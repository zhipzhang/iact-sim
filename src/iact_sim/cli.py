"""Command-line interface for iactsim."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import (
    ConfigValidationError,
    load_config,
    resolve_simtel_only_files,
    validate_config,
)
from .corsika import render_corsika_input_card
from .layout import CampaignLayout
from .presets import (
    OFFICIAL_LAPALMA_COUNTS,
    OFFICIAL_PARANAL_COUNTS,
    PRIMARY_PRESETS,
    SITE_PRESETS,
    compute_corsika_azimuth_deg,
    compute_geomagnetic_parameters,
)
from .runner import (
    prepare_campaign,
    run_single_corsika_job,
    run_single_simtel_only_job,
)
from .scheduler import build_pjm_job_script, submit_campaign_pjm
from .simtel import build_simtel_command, render_custom_array_cfg, render_multipipe_config


def _cmd_check(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    warnings = validate_config(config)
    layout = CampaignLayout.from_config(config)
    resolved_array = config.resolve_array()

    print(f"Campaign: {layout.campaign_name}")
    print(f"Campaign dir: {layout.campaign_dir}")
    print(f"Mode: {config.campaign.mode}")
    print(
        f"Array: {resolved_array.site_key} | {resolved_array.array_tag} "
        f"({resolved_array.telescope_count} telescopes: "
        f"LST={resolved_array.lst_count}, MST={resolved_array.mst_count}, "
        f"SST={resolved_array.sst_count}, MAGIC={resolved_array.magic_count})"
    )
    if resolved_array.expected_trigger_file:
        print(f"Trigger table: {resolved_array.expected_trigger_file}")

    if config.campaign.mode == "simtel_only":
        files = resolve_simtel_only_files(config)
        print(f"Input CORSIKA files: {len(files)} matched")
    else:
        decl, fh, fz = compute_geomagnetic_parameters(
            resolved_array.site_key, config.atmosphere.year, config.atmosphere.align_b_field
        )
        azm, phip = compute_corsika_azimuth_deg(config.shower.pointing, decl)
        runs = config.runs.resolve_run_numbers()
        print(
            f"Shower: primary={config.shower.primary}, ZA={config.shower.zenith_deg} deg, "
            f"AZM={azm} deg (CORSIKA PHIP={phip} deg, decl={decl} deg, H={fh} uT, Z={fz} uT)"
        )
        print(f"Runs: {len(runs)} run(s) -> {runs[0]}..{runs[-1]}")

    if config.campaign.mode != "corsika_only":
        var_desc = ", ".join(f"{v.name}({v.moonlight})" for v in config.simtel_variants)
        print(f"SimTel variants: {var_desc}")

    for warn in warnings:
        print(f"WARNING: {warn}", file=sys.stderr)
    print("Check passed.")
    return 0


def _cmd_preview(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    warnings = validate_config(config)
    layout = CampaignLayout.from_config(config)
    resolved_array = config.resolve_array()

    for warn in warnings:
        print(f"WARNING: {warn}", file=sys.stderr)

    if config.campaign.mode != "simtel_only":
        print("=" * 72)
        print("CORSIKA INPUT CARD PREVIEW")
        print("=" * 72)
        print(render_corsika_input_card(config, resolved_array, layout))

    if config.campaign.mode != "corsika_only":
        if resolved_array.requires_custom_simtel_cfg:
            print("=" * 72)
            print("CUSTOM SIM_TELARRAY .CFG PREVIEW")
            print("=" * 72)
            print(render_custom_array_cfg(config, resolved_array))

        print("=" * 72)
        print("MULTIPIPE.CFG PREVIEW")
        print("=" * 72)
        print(render_multipipe_config(config, layout))

        print("=" * 72)
        print(f"SAMPLE SIM_TELARRAY COMMAND (variant='{config.simtel_variants[0].name}')")
        print("=" * 72)
        cmd, log_path = build_simtel_command(
            config, resolved_array, config.simtel_variants[0], layout
        )
        print(" ".join(cmd))
        print(f"Log file: {log_path}")

    if config.pjm.enabled:
        print("\n" + "=" * 72)
        print("SAMPLE PJM JOB SCRIPT PREVIEW")
        print("=" * 72)
        if config.campaign.mode == "simtel_only":
            files = resolve_simtel_only_files(config)
            print(build_pjm_job_script(config, layout, corsika_file=files[0]))
        else:
            first_run = config.runs.resolve_run_numbers()[0]
            print(build_pjm_job_script(config, layout, run_number=first_run))

    return 0


def _cmd_run(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    warnings = validate_config(config)
    for warn in warnings:
        print(f"WARNING: {warn}", file=sys.stderr)

    layout = prepare_campaign(config, source_toml_path=Path(args.config))
    cleanup_override = False if args.no_cleanup else None

    if config.campaign.mode == "simtel_only":
        if args.corsika_file:
            target = Path(args.corsika_file).expanduser().resolve()
        else:
            files = resolve_simtel_only_files(config)
            target = files[0]
        return run_single_simtel_only_job(config, layout, target)

    run_number = (
        args.run_number
        if args.run_number is not None
        else config.runs.resolve_run_numbers()[0]
    )
    return run_single_corsika_job(
        config, layout, run_number=run_number, cleanup_work_override=cleanup_override
    )


def _cmd_submit(args: argparse.Namespace) -> int:
    config = load_config(args.config)
    warnings = validate_config(config)
    for warn in warnings:
        print(f"WARNING: {warn}", file=sys.stderr)

    layout = prepare_campaign(config, source_toml_path=Path(args.config))
    submitted = submit_campaign_pjm(
        config,
        layout,
        dry_run=args.dry_run,
        skip_existing=args.skip_existing,
        limit=args.limit,
    )

    action = "Prepared (dry-run)" if args.dry_run else "Submitted"
    print(f"{action} {len(submitted)} job(s) for campaign '{layout.campaign_name}'.")
    for item in submitted:
        label = item.get("run_number") or item.get("corsika_file")
        print(f"  - {label}: job_id={item['job_id']} script={item['script_path']}")
    return 0


def _cmd_status(args: argparse.Namespace) -> int:
    campaign_dir = Path(args.campaign_dir).expanduser().resolve()
    status_dir = campaign_dir / "logs" / "status"
    if not status_dir.is_dir():
        print(f"No status directory found under {campaign_dir}", file=sys.stderr)
        return 1

    records = []
    for path in sorted(status_dir.glob("*.json")):
        if path.name.startswith("."):
            continue
        records.append(json.loads(path.read_text(encoding="utf-8")))

    ok_count = sum(1 for r in records if r.get("status") == "ok")
    fail_records = [r for r in records if r.get("status") != "ok"]

    print(f"Campaign: {campaign_dir.name}")
    print(f"Recorded runs: {len(records)} | Completed: {ok_count} | Failed: {len(fail_records)}")
    for item in fail_records:
        ident = item.get("run_number") or item.get("corsika_file")
        print(
            f"  FAILED [{ident}] exit_code={item.get('exit_code')} "
            f"log={item.get('archived_log')}"
        )
    return 0


def _cmd_presets(args: argparse.Namespace) -> int:
    print("Sites:")
    for site_key, site in SITE_PRESETS.items():
        if args.site and site_key.lower() != args.site.lower():
            continue
        profiles = ", ".join(site.atmospheric_profiles)
        print(
            f"  - {site_key} (OBSLEV={site.observation_level_m:g} m, "
            f"default_mst={site.default_mst_camera}, profiles=[{profiles}])"
        )

    print("\nOfficial LaPalma Array Counts (LST, MST, MAGIC):")
    for counts, label in OFFICIAL_LAPALMA_COUNTS.items():
        print(f"  - {counts} -> {label}")

    print("\nOfficial Paranal Array Counts (LST, MST, SST, SCT):")
    for counts, label in OFFICIAL_PARANAL_COUNTS.items():
        print(f"  - {counts} -> {label}")

    print("\nPrimary Particles:")
    for name, prim in PRIMARY_PRESETS.items():
        print(
            f"  - {name:14s} (ID={prim.corsika_particle_id:4d}, "
            f"default E=[{prim.default_emin_tev:g}, {prim.default_emax_tev:g}] TeV, "
            f"pl={prim.default_simtel_power_law_index:.2f})"
        )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level ``iactsim`` argument parser."""
    parser = argparse.ArgumentParser(
        prog="iactsim",
        description="TOML-driven CORSIKA + sim_telarray configuration, runner, and PJM toolkit",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser("check", help="Validate TOML config and display resolved settings")
    p_check.add_argument("config", type=Path)
    p_check.set_defaults(func=_cmd_check)

    p_preview = sub.add_parser("preview", help="Preview generated CORSIKA, multipipe, and PJM files")
    p_preview.add_argument("config", type=Path)
    p_preview.set_defaults(func=_cmd_preview)

    p_run = sub.add_parser("run", help="Run a single simulation job locally")
    p_run.add_argument("config", type=Path)
    p_run.add_argument("--run-number", type=int, default=None)
    p_run.add_argument("--corsika-file", type=str, default=None)
    p_run.add_argument("--no-cleanup", action="store_true")
    p_run.set_defaults(func=_cmd_run)

    p_submit = sub.add_parser("submit", help="Submit simulation campaign to PJM via simplepjsub")
    p_submit.add_argument("config", type=Path)
    p_submit.add_argument("--dry-run", action="store_true")
    p_submit.add_argument("--skip-existing", action="store_true")
    p_submit.add_argument("--limit", type=int, default=None)
    p_submit.set_defaults(func=_cmd_submit)

    p_status = sub.add_parser("status", help="Inspect completion status of a campaign directory")
    p_status.add_argument("campaign_dir", type=Path)
    p_status.set_defaults(func=_cmd_status)

    p_presets = sub.add_parser("presets", help="List built-in sites, array layouts, and primaries")
    p_presets.add_argument("--site", type=str, default=None)
    p_presets.set_defaults(func=_cmd_presets)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point for ``iactsim``."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except (ConfigValidationError, ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
