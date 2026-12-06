"""Campaign directory layout, standardized naming conventions, and manifest tracking."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import SimulationConfig, format_angle_tag
from .presets import (
    compute_corsika_azimuth_deg,
    compute_geomagnetic_parameters,
    get_primary_preset,
    get_site_preset,
)


def format_run_tag(run_number: int, rn_format: str = "%06d") -> str:
    """Format a run number tag such as ``run000200``."""
    return "run" + (rn_format % int(run_number))


@dataclass(frozen=True)
class SimtelVariantDirs:
    """Output directories for a single sim_telarray variant."""

    root: Path
    data_dir: Path
    hist_dir: Path
    log_dir: Path


@dataclass(frozen=True)
class CampaignLayout:
    """Deterministic directory layout for one simulation campaign."""

    campaign_name: str
    campaign_dir: Path
    config_snapshot_path: Path
    resolved_config_json_path: Path
    manifest_path: Path
    generated_dir: Path
    corsika_template_path: Path
    multipipe_cfg_path: Path
    custom_array_cfg_path: Path
    pjm_scripts_dir: Path
    corsika_output_dir: Path
    pjm_log_dir: Path
    corsika_log_dir: Path
    status_dir: Path
    work_dir: Path

    @classmethod
    def from_config(cls, config: SimulationConfig) -> "CampaignLayout":
        """Construct a :class:`CampaignLayout` from *config*."""
        campaign_name = config.resolve_campaign_name()
        campaign_dir = config.campaign.output_root / campaign_name
        generated_dir = campaign_dir / "generated"
        return cls(
            campaign_name=campaign_name,
            campaign_dir=campaign_dir,
            config_snapshot_path=campaign_dir / "config.toml",
            resolved_config_json_path=campaign_dir / "resolved_config.json",
            manifest_path=campaign_dir / "manifest.json",
            generated_dir=generated_dir,
            corsika_template_path=generated_dir / "corsika_template.input",
            multipipe_cfg_path=generated_dir / "multipipe.cfg",
            custom_array_cfg_path=generated_dir / "custom_array.cfg",
            pjm_scripts_dir=generated_dir / "pjm_scripts",
            corsika_output_dir=campaign_dir / "corsika",
            pjm_log_dir=campaign_dir / "logs" / "pjm",
            corsika_log_dir=campaign_dir / "logs" / "corsika",
            status_dir=campaign_dir / "logs" / "status",
            work_dir=campaign_dir / "work",
        )

    def simtel_variant_dirs(self, variant_name: str) -> SimtelVariantDirs:
        """Return output directories for *variant_name*."""
        variant_root = self.campaign_dir / "simtel" / variant_name
        return SimtelVariantDirs(
            root=variant_root,
            data_dir=variant_root / "data",
            hist_dir=variant_root / "hist",
            log_dir=variant_root / "log",
        )

    def ensure_directories(self, config: SimulationConfig) -> None:
        """Create all required directories for *config*."""
        dirs = [
            self.campaign_dir,
            self.generated_dir,
            self.pjm_scripts_dir,
            self.pjm_log_dir,
            self.status_dir,
        ]
        if config.campaign.mode != "simtel_only":
            dirs.extend([self.corsika_log_dir, self.work_dir])
        if config.campaign.mode in ("pipe_and_keep", "corsika_only"):
            dirs.append(self.corsika_output_dir)
        if config.campaign.mode != "corsika_only":
            for variant in config.simtel_variants:
                vdirs = self.simtel_variant_dirs(variant.name)
                dirs.extend([vdirs.data_dir, vdirs.hist_dir, vdirs.log_dir])
        for directory in dirs:
            directory.mkdir(parents=True, exist_ok=True)

    def status_file_for_run(self, run_number: int, rn_format: str = "%06d") -> Path:
        """Return path to the per-run status JSON marker."""
        return self.status_dir / f"{format_run_tag(run_number, rn_format)}.json"


def build_corsika_filename(
    primary_name: str,
    zenith_deg: float,
    azimuth_deg: float,
    run_number: int,
    rn_format: str = "%06d",
) -> str:
    """Return canonical CORSIKA output filename."""
    za_tag = format_angle_tag(zenith_deg)
    az_tag = format_angle_tag(azimuth_deg)
    run_tag = format_run_tag(run_number, rn_format)
    return f"{primary_name}_za{za_tag}_az{az_tag}_{run_tag}.corsika.zst"


def build_simtel_stem(
    config: SimulationConfig,
    variant_name: str,
    run_number: int,
    primary_name: str | None = None,
    zenith_deg: float | None = None,
    azimuth_deg: float | None = None,
) -> str:
    """Return canonical output stem (without extension) for sim_telarray files."""
    site_preset = get_site_preset(config.array.site)
    resolved_array = config.resolve_array()
    run_tag = format_run_tag(run_number, config.runs.rn_format)

    if primary_name is None:
        primary_name = get_primary_preset(config.shower.primary).canonical_name
    if zenith_deg is None:
        zenith_deg = config.shower.zenith_deg
    if azimuth_deg is None:
        declination_deg, _, _ = compute_geomagnetic_parameters(
            site_preset.site_key, config.atmosphere.year, config.atmosphere.align_b_field
        )
        azimuth_deg, _ = compute_corsika_azimuth_deg(config.shower.pointing, declination_deg)

    za_tag = format_angle_tag(zenith_deg)
    az_tag = format_angle_tag(azimuth_deg)

    if config.campaign.filename_template:
        return config.campaign.filename_template.format(
            primary=primary_name,
            za=za_tag,
            az=az_tag,
            run=run_tag,
            run_number=run_number,
            site=site_preset.site_key,
            array=resolved_array.array_tag,
            variant=variant_name,
        )

    return (
        f"{primary_name}_za{za_tag}_az{az_tag}_{run_tag}_"
        f"{site_preset.site_key}_{resolved_array.array_tag}_{variant_name}"
    )


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    """Load campaign manifest JSON if present, else return an empty structure."""
    if manifest_path.is_file():
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    return {"submissions": []}


def save_manifest(manifest_path: Path, manifest: dict[str, Any]) -> None:
    """Persist campaign manifest JSON cleanly."""
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def record_submission(
    layout: CampaignLayout,
    config: SimulationConfig,
    submitted_jobs: list[dict[str, Any]],
    dry_run: bool,
) -> None:
    """Append a submission record to ``manifest.json``."""
    manifest = load_manifest(layout.manifest_path)
    manifest["campaign_name"] = layout.campaign_name
    manifest["mode"] = config.campaign.mode
    manifest["simulation_root"] = str(config.paths.simulation_root)
    manifest.setdefault("submissions", []).append(
        {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "dry_run": dry_run,
            "jobs": submitted_jobs,
        }
    )
    save_manifest(layout.manifest_path, manifest)
