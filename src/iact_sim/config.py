"""TOML configuration schema, loader, and pre-flight validator."""

from __future__ import annotations

import glob
import os
import re
import tomllib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Literal

from .presets import (
    ResolvedArray,
    compute_corsika_azimuth_deg,
    compute_geomagnetic_parameters,
    get_primary_preset,
    get_site_preset,
    resolve_array_telescopes,
)

SimulationMode = Literal["pipe", "pipe_and_keep", "corsika_only", "simtel_only"]
MoonlightMode = Literal["dark", "halfmoon", "fullmoon"]

_SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")


class ConfigValidationError(ValueError):
    """Raised when TOML parsing or pre-flight validation fails."""


@dataclass
class CampaignConfig:
    """Top-level campaign identification and execution mode."""

    output_root: Path
    name: str | None = None
    mode: SimulationMode = "pipe"
    cleanup_work: bool = True
    filename_template: str | None = None


@dataclass
class PathsConfig:
    """Read-only simulation binaries and optional custom sim_telarray config dirs."""

    simulation_root: Path
    custom_cfg_dirs: list[Path] = field(default_factory=list)


@dataclass
class ArrayConfig:
    """Site and telescope array selection."""

    site: str = "LaPalma"
    layout: str = "baseline"
    include_lst: bool = True
    lst1_only: bool = False
    include_mst: bool = True
    include_sst: bool = True
    include_magic: bool = False
    mst_camera: str | None = None
    custom_telescope_ids: list[str] | None = None
    stereo_trigger: bool = True


@dataclass
class AtmosphereConfig:
    """Atmospheric density profile and geomagnetic field settings."""

    profile: str = "winter"
    custom_atmofile: str | None = None
    custom_atmosphere_number: int | None = None
    year: float = 2025.0
    align_b_field: bool = False


@dataclass
class ShowerConfig:
    """CORSIKA primary particle, geometry, energy, and scattering parameters."""

    primary: str = "gamma"
    pointing: str | float = "North"
    zenith_deg: float = 20.0
    emin_tev: float | None = None
    emax_tev: float | None = None
    eslope: float = -2.0
    viewcone_deg: float | None = None
    nshow: int | None = None
    nscat: int | None = None
    cscat_m: float | None = None
    cersiz: float = 5.0
    fix_height: str | float | None = None
    fix_depth_g_cm2: float | None = None
    store_emitter: bool | None = None
    store_particles: bool | None = None
    extra_cards: list[str] = field(default_factory=list)


@dataclass
class RunsConfig:
    """Run numbering specification for CORSIKA and batch submission."""

    start: int = 1
    count: int = 1
    run_numbers: list[int] | None = None
    rn_format: str = "%06d"

    def resolve_run_numbers(self) -> list[int]:
        """Return the ordered list of integer run numbers."""
        if self.run_numbers is not None:
            return list(self.run_numbers)
        return list(range(self.start, self.start + self.count))


@dataclass
class SimtelVariantConfig:
    """Single sim_telarray processing branch in multipipe_corsika."""

    name: str = "dark"
    moonlight: MoonlightMode = "dark"
    nsb_autoscale: bool = True
    nsb_scaling: float | None = None
    offset_deg: float = 0.0
    ring_offset: bool = False
    defines: list[str] = field(default_factory=list)
    config_overrides: dict[str, str | int | float] = field(default_factory=dict)
    power_law_index: float | None = None


@dataclass
class SimtelOnlyConfig:
    """Input selection when ``campaign.mode == 'simtel_only'``."""

    from_campaign: Path | None = None
    corsika_files: str | list[str] | None = None


@dataclass
class PjmConfig:
    """Fujitsu PJM job submission settings (via ``simplepjsub``)."""

    enabled: bool = True
    rscgrp: str = "gamma"
    vnode: int = 1
    vnode_core: int = 1
    elapse: str = "03:00:00"
    job_name_prefix: str | None = None
    conda_activate: Path | None = None
    conda_env: str | None = None
    extra_setup_cmds: list[str] = field(default_factory=list)
    extra_pjm_options: dict[str, str | int | bool] = field(default_factory=dict)


@dataclass
class SimulationConfig:
    """Complete validated simulation configuration."""

    campaign: CampaignConfig
    paths: PathsConfig
    array: ArrayConfig = field(default_factory=ArrayConfig)
    atmosphere: AtmosphereConfig = field(default_factory=AtmosphereConfig)
    shower: ShowerConfig = field(default_factory=ShowerConfig)
    runs: RunsConfig = field(default_factory=RunsConfig)
    simtel_variants: list[SimtelVariantConfig] = field(
        default_factory=lambda: [SimtelVariantConfig(name="dark")]
    )
    simtel_only: SimtelOnlyConfig = field(default_factory=SimtelOnlyConfig)
    pjm: PjmConfig = field(default_factory=PjmConfig)
    source_toml_path: Path | None = None

    def resolve_array(self) -> ResolvedArray:
        """Resolve the configured telescope array."""
        site_preset = get_site_preset(self.array.site)
        return resolve_array_telescopes(
            site_key=site_preset.site_key,
            layout=self.array.layout,
            include_lst=self.array.include_lst,
            lst1_only=self.array.lst1_only,
            include_mst=self.array.include_mst,
            include_sst=self.array.include_sst,
            include_magic=self.array.include_magic,
            custom_telescope_ids=self.array.custom_telescope_ids,
        )

    def resolve_campaign_name(self) -> str:
        """Return explicit campaign name or auto-generate a descriptive one."""
        if self.campaign.name:
            return self.campaign.name
        resolved_array = self.resolve_array()
        site_preset = get_site_preset(self.array.site)
        if self.campaign.mode == "simtel_only":
            return f"{site_preset.site_key}_{resolved_array.array_tag}_simtel_reprocess"
        primary_preset = get_primary_preset(self.shower.primary)
        declination_deg, _, _ = compute_geomagnetic_parameters(
            site_preset.site_key, self.atmosphere.year, self.atmosphere.align_b_field
        )
        azimuth_deg, _ = compute_corsika_azimuth_deg(self.shower.pointing, declination_deg)
        za_tag = format_angle_tag(self.shower.zenith_deg)
        az_tag = format_angle_tag(azimuth_deg)
        return (
            f"{site_preset.site_key}_{resolved_array.array_tag}_"
            f"{primary_preset.canonical_name}_za{za_tag}_az{az_tag}"
        )

    def to_serializable_dict(self) -> dict[str, Any]:
        """Serialize configuration to JSON-friendly dictionary."""
        raw = asdict(self)
        return _stringify_paths(raw)


def _stringify_paths(obj: Any) -> Any:
    if isinstance(obj, Path):
        return str(obj)
    if isinstance(obj, dict):
        return {str(k): _stringify_paths(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_stringify_paths(v) for v in obj]
    return obj


def format_angle_tag(angle_deg: float) -> str:
    """Format an angle cleanly for filenames (e.g. ``70.0`` -> ``'70'``, ``22.5`` -> ``'22.5'``)."""
    rounded = round(float(angle_deg), 2)
    if abs(rounded - round(rounded)) < 1e-6:
        return str(int(round(rounded)))
    return f"{rounded:g}"


def parse_fix_height_to_cm(value: str | float | int) -> float:
    """Parse ``fix_height`` (e.g. ``'30km'``, ``'30000m'``, ``'3e6cm'``, or numeric cm) to cm.

    For bare numbers without units, follows CORSIKA / prod6_run convention:
    ``< 100`` -> km, ``< 50000`` -> m, otherwise cm.
    """
    if isinstance(value, bool):
        raise ValueError(f"fix_height must be a string or number, got bool {value!r}")
    if isinstance(value, (int, float)):
        numeric = float(value)
        if numeric <= 0:
            raise ValueError(f"fix_height must be positive, got {value!r}")
        if numeric < 100.0:
            return numeric * 100_000.0
        if numeric < 50_000.0:
            return numeric * 100.0
        return numeric

    text = str(value).strip()
    lowered = text.lower()
    if lowered.endswith("km"):
        result = float(lowered[:-2].strip()) * 100_000.0
    elif lowered.endswith("cm"):
        result = float(lowered[:-2].strip())
    elif lowered.endswith("m"):
        result = float(lowered[:-1].strip()) * 100.0
    else:
        return parse_fix_height_to_cm(float(text))
    if result <= 0:
        raise ValueError(f"fix_height must be positive, got {value!r}")
    return result


def _require_bool(value: Any, field_name: str) -> bool:
    if not isinstance(value, bool):
        raise ConfigValidationError(
            f"Field {field_name} must be a boolean (true/false), got {type(value).__name__}: {value!r}"
        )
    return value


def _check_unknown_keys(section_name: str, data: dict[str, Any], allowed: set[str]) -> None:
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise ConfigValidationError(
            f"Unknown key(s) in [{section_name}]: {', '.join(unknown)}. "
            f"Allowed keys: {', '.join(sorted(allowed))}"
        )


def _resolve_path(raw: str | Path, base_dir: Path) -> Path:
    expanded = Path(os.path.expandvars(str(raw))).expanduser()
    if not expanded.is_absolute():
        expanded = (base_dir / expanded).resolve()
    return expanded


def _default_simulation_root(base_dir: Path) -> Path:
    env_root = os.environ.get("IACT_SIMULATION_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve()
    sibling_sim = (base_dir / "../simulation").resolve()
    if sibling_sim.is_dir():
        return sibling_sim
    cwd_sibling = (Path.cwd() / "../simulation").resolve()
    return cwd_sibling


def load_config(toml_path: str | Path) -> SimulationConfig:
    """Load a TOML configuration file into a :class:`SimulationConfig`."""
    path = Path(toml_path).expanduser().resolve()
    if not path.is_file():
        raise ConfigValidationError(f"Configuration file not found: {path}")

    try:
        with path.open("rb") as handle:
            raw = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise ConfigValidationError(f"Invalid TOML syntax in {path}: {exc}") from exc

    base_dir = path.parent
    _check_unknown_keys(
        "root",
        raw,
        {
            "campaign",
            "paths",
            "array",
            "atmosphere",
            "shower",
            "runs",
            "simtel",
            "simtel_only",
            "pjm",
        },
    )

    # Parse [simtel_only] early so we can inherit [paths] and [array] from from_campaign if set
    simtel_only_raw = raw.get("simtel_only", {})
    _check_unknown_keys("simtel_only", simtel_only_raw, {"from_campaign", "corsika_files"})
    from_campaign_path = (
        _resolve_path(simtel_only_raw["from_campaign"], base_dir)
        if "from_campaign" in simtel_only_raw and simtel_only_raw["from_campaign"] is not None
        else None
    )
    corsika_files_raw = simtel_only_raw.get("corsika_files")
    if isinstance(corsika_files_raw, list):
        corsika_files_val: str | list[str] | None = [
            str(_resolve_path(item, base_dir)) for item in corsika_files_raw
        ]
    elif isinstance(corsika_files_raw, str):
        # Preserve glob characters while resolving relative bases
        expanded_glob = os.path.expandvars(corsika_files_raw)
        if not os.path.isabs(expanded_glob):
            expanded_glob = str((base_dir / expanded_glob))
        corsika_files_val = expanded_glob
    else:
        corsika_files_val = None
    simtel_only_cfg = SimtelOnlyConfig(
        from_campaign=from_campaign_path,
        corsika_files=corsika_files_val,
    )

    inherited_raw: dict[str, Any] = {}
    inherited_base_dir = base_dir
    if from_campaign_path is not None:
        parent_toml = from_campaign_path / "config.toml"
        if not parent_toml.is_file():
            raise ConfigValidationError(
                f"simtel_only.from_campaign missing parent snapshot: {parent_toml}"
            )
        try:
            with parent_toml.open("rb") as handle:
                inherited_raw = tomllib.load(handle)
        except tomllib.TOMLDecodeError as exc:
            raise ConfigValidationError(
                f"Invalid TOML syntax in parent snapshot {parent_toml}: {exc}"
            ) from exc
        inherited_base_dir = parent_toml.parent

    # [campaign]
    camp_raw = raw.get("campaign", {})
    _check_unknown_keys(
        "campaign",
        camp_raw,
        {"name", "output_root", "mode", "cleanup_work", "filename_template"},
    )
    if "output_root" not in camp_raw:
        raise ConfigValidationError("Missing required field: [campaign].output_root")
    campaign_cfg = CampaignConfig(
        name=camp_raw.get("name"),
        output_root=_resolve_path(camp_raw["output_root"], base_dir),
        mode=camp_raw.get("mode", "pipe"),
        cleanup_work=_require_bool(camp_raw.get("cleanup_work", True), "campaign.cleanup_work"),
        filename_template=camp_raw.get("filename_template"),
    )

    # [paths]
    if "paths" in raw:
        paths_raw = raw["paths"]
        paths_base = base_dir
    elif "paths" in inherited_raw:
        paths_raw = inherited_raw["paths"]
        paths_base = inherited_base_dir
    else:
        paths_raw = {}
        paths_base = base_dir
    _check_unknown_keys("paths", paths_raw, {"simulation_root", "custom_cfg_dirs"})
    sim_root = (
        _resolve_path(paths_raw["simulation_root"], paths_base)
        if "simulation_root" in paths_raw
        else _default_simulation_root(base_dir)
    )
    custom_cfg_dirs = [
        _resolve_path(d, paths_base) for d in paths_raw.get("custom_cfg_dirs", [])
    ]
    paths_cfg = PathsConfig(simulation_root=sim_root, custom_cfg_dirs=custom_cfg_dirs)

    # [array]
    if "array" in raw:
        array_raw = raw["array"]
    elif "array" in inherited_raw:
        array_raw = inherited_raw["array"]
    else:
        array_raw = {}
    _check_unknown_keys(
        "array",
        array_raw,
        {
            "site",
            "layout",
            "include_lst",
            "lst1_only",
            "include_mst",
            "include_sst",
            "include_magic",
            "mst_camera",
            "custom_telescope_ids",
            "stereo_trigger",
        },
    )
    array_cfg = ArrayConfig(
        site=array_raw.get("site", "LaPalma"),
        layout=array_raw.get("layout", "baseline"),
        include_lst=_require_bool(array_raw.get("include_lst", True), "array.include_lst"),
        lst1_only=_require_bool(array_raw.get("lst1_only", False), "array.lst1_only"),
        include_mst=_require_bool(array_raw.get("include_mst", True), "array.include_mst"),
        include_sst=_require_bool(array_raw.get("include_sst", True), "array.include_sst"),
        include_magic=_require_bool(array_raw.get("include_magic", False), "array.include_magic"),
        mst_camera=array_raw.get("mst_camera"),
        custom_telescope_ids=array_raw.get("custom_telescope_ids"),
        stereo_trigger=_require_bool(
            array_raw.get("stereo_trigger", True), "array.stereo_trigger"
        ),
    )

    # [atmosphere]
    atmo_raw = raw.get("atmosphere", {})
    _check_unknown_keys(
        "atmosphere",
        atmo_raw,
        {
            "profile",
            "custom_atmofile",
            "custom_atmosphere_number",
            "year",
            "align_b_field",
        },
    )
    atmo_cfg = AtmosphereConfig(
        profile=atmo_raw.get("profile", "winter"),
        custom_atmofile=atmo_raw.get("custom_atmofile"),
        custom_atmosphere_number=atmo_raw.get("custom_atmosphere_number"),
        year=float(atmo_raw.get("year", 2025.0)),
        align_b_field=_require_bool(
            atmo_raw.get("align_b_field", False), "atmosphere.align_b_field"
        ),
    )

    # [shower]
    shower_raw = raw.get("shower", {})
    _check_unknown_keys(
        "shower",
        shower_raw,
        {
            "primary",
            "pointing",
            "zenith",
            "zenith_deg",
            "emin",
            "emin_tev",
            "emax",
            "emax_tev",
            "eslope",
            "viewcone",
            "viewcone_deg",
            "nshow",
            "nscat",
            "cscat",
            "cscat_m",
            "cersiz",
            "fix_height",
            "fix_depth",
            "fix_depth_g_cm2",
            "store_emitter",
            "store_particles",
            "extra_cards",
        },
    )
    shower_cfg = ShowerConfig(
        primary=shower_raw.get("primary", "gamma"),
        pointing=shower_raw.get("pointing", "North"),
        zenith_deg=float(shower_raw.get("zenith_deg", shower_raw.get("zenith", 20.0))),
        emin_tev=shower_raw.get("emin_tev", shower_raw.get("emin")),
        emax_tev=shower_raw.get("emax_tev", shower_raw.get("emax")),
        eslope=float(shower_raw.get("eslope", -2.0)),
        viewcone_deg=shower_raw.get("viewcone_deg", shower_raw.get("viewcone")),
        nshow=shower_raw.get("nshow"),
        nscat=shower_raw.get("nscat"),
        cscat_m=shower_raw.get("cscat_m", shower_raw.get("cscat")),
        cersiz=float(shower_raw.get("cersiz", 5.0)),
        fix_height=shower_raw.get("fix_height"),
        fix_depth_g_cm2=shower_raw.get(
            "fix_depth_g_cm2", shower_raw.get("fix_depth")
        ),
        store_emitter=shower_raw.get("store_emitter"),
        store_particles=shower_raw.get("store_particles"),
        extra_cards=list(shower_raw.get("extra_cards", [])),
    )

    # [runs]
    runs_raw = raw.get("runs", {})
    _check_unknown_keys("runs", runs_raw, {"start", "count", "list", "run_numbers", "rn_format"})
    run_list = runs_raw.get("run_numbers", runs_raw.get("list"))
    if run_list is not None and ("start" in runs_raw or "count" in runs_raw):
        raise ConfigValidationError(
            "In [runs], specify either 'start'/'count' or 'list'/'run_numbers', not both."
        )
    runs_cfg = RunsConfig(
        start=int(runs_raw.get("start", 1)),
        count=int(runs_raw.get("count", 1)),
        run_numbers=[int(x) for x in run_list] if run_list is not None else None,
        rn_format=str(runs_raw.get("rn_format", "%06d")),
    )

    # [simtel] / [[simtel.variants]]
    simtel_raw = raw.get("simtel", {})
    _check_unknown_keys("simtel", simtel_raw, {"variants"})
    variants_raw = simtel_raw.get("variants")
    if variants_raw is None:
        variants = [SimtelVariantConfig(name="dark")]
    else:
        variants = []
        for idx, item in enumerate(variants_raw):
            _check_unknown_keys(
                f"simtel.variants[{idx}]",
                item,
                {
                    "name",
                    "moonlight",
                    "nsb_autoscale",
                    "nsb_scaling",
                    "offset_deg",
                    "ring_offset",
                    "defines",
                    "config_overrides",
                    "power_law_index",
                },
            )
            variants.append(
                SimtelVariantConfig(
                    name=str(item.get("name", f"variant{idx + 1}")),
                    moonlight=item.get("moonlight", "dark"),
                    nsb_autoscale=_require_bool(
                        item.get("nsb_autoscale", True),
                        f"simtel.variants[{idx}].nsb_autoscale",
                    ),
                    nsb_scaling=(
                        float(item["nsb_scaling"])
                        if item.get("nsb_scaling") is not None
                        else None
                    ),
                    offset_deg=float(item.get("offset_deg", 0.0)),
                    ring_offset=_require_bool(
                        item.get("ring_offset", False),
                        f"simtel.variants[{idx}].ring_offset",
                    ),
                    defines=[str(d) for d in item.get("defines", [])],
                    config_overrides=dict(item.get("config_overrides", {})),
                    power_law_index=(
                        float(item["power_law_index"])
                        if item.get("power_law_index") is not None
                        else None
                    ),
                )
            )

    # [pjm]
    pjm_raw = raw.get("pjm", {})
    _check_unknown_keys(
        "pjm",
        pjm_raw,
        {
            "enabled",
            "rscgrp",
            "vnode",
            "vnode_core",
            "elapse",
            "job_name_prefix",
            "conda_activate",
            "conda_env",
            "extra_setup_cmds",
            "extra_pjm_options",
        },
    )
    pjm_cfg = PjmConfig(
        enabled=_require_bool(pjm_raw.get("enabled", True), "pjm.enabled"),
        rscgrp=str(pjm_raw.get("rscgrp", "gamma")),
        vnode=int(pjm_raw.get("vnode", 1)),
        vnode_core=int(pjm_raw.get("vnode_core", 1)),
        elapse=str(pjm_raw.get("elapse", "03:00:00")),
        job_name_prefix=pjm_raw.get("job_name_prefix"),
        conda_activate=(
            _resolve_path(pjm_raw["conda_activate"], base_dir)
            if pjm_raw.get("conda_activate") is not None
            else None
        ),
        conda_env=pjm_raw.get("conda_env"),
        extra_setup_cmds=[str(c) for c in pjm_raw.get("extra_setup_cmds", [])],
        extra_pjm_options=dict(pjm_raw.get("extra_pjm_options", {})),
    )

    return SimulationConfig(
        campaign=campaign_cfg,
        paths=paths_cfg,
        array=array_cfg,
        atmosphere=atmo_cfg,
        shower=shower_cfg,
        runs=runs_cfg,
        simtel_variants=variants,
        simtel_only=simtel_only_cfg,
        pjm=pjm_cfg,
        source_toml_path=path,
    )


def resolve_simtel_only_files(config: SimulationConfig) -> list[Path]:
    """Resolve sorted list of input CORSIKA files for ``mode == 'simtel_only'``."""
    spec = config.simtel_only
    if spec.corsika_files is not None:
        if isinstance(spec.corsika_files, list):
            return sorted(Path(p) for p in spec.corsika_files)
        raw_pattern = spec.corsika_files
        candidate = Path(raw_pattern)
        if candidate.is_dir():
            return sorted(candidate.glob("*.corsika*"))
        return sorted(Path(p) for p in glob.glob(raw_pattern))

    if spec.from_campaign is not None:
        corsika_dir = spec.from_campaign / "corsika"
        if corsika_dir.is_dir():
            return sorted(corsika_dir.glob("*.corsika*"))
    return []


def validate_config(config: SimulationConfig) -> list[str]:
    """Validate *config* before execution or submission.

    Returns a list of non-fatal warnings. Raises :class:`ConfigValidationError`
    if any fatal misconfiguration is found.
    """
    errors: list[str] = []
    warnings: list[str] = []

    if config.campaign.mode not in ("pipe", "pipe_and_keep", "corsika_only", "simtel_only"):
        errors.append(f"Invalid campaign.mode: {config.campaign.mode!r}")

    if config.campaign.name is not None:
        if config.campaign.name in (".", "..") or not _SAFE_NAME_RE.match(config.campaign.name):
            errors.append(
                f"campaign.name {config.campaign.name!r} must be a single safe path segment matching {_SAFE_NAME_RE.pattern}"
            )

    if config.campaign.filename_template is not None:
        tmpl = config.campaign.filename_template
        if Path(tmpl).is_absolute() or "/" in tmpl or "\\" in tmpl or ".." in tmpl:
            errors.append(
                f"campaign.filename_template {tmpl!r} must be a relative filename stem without path separators"
            )
        else:
            try:
                tmpl.format(
                    primary="gamma",
                    za="20",
                    az="0",
                    run="run000001",
                    run_number=1,
                    site="LaPalma",
                    array="4LST2MAGIC",
                    variant="dark",
                )
            except (KeyError, ValueError, IndexError) as exc:
                errors.append(f"Invalid campaign.filename_template {tmpl!r}: {exc}")

    try:
        _ = config.runs.rn_format % 1
    except (TypeError, ValueError) as exc:
        errors.append(f"Invalid runs.rn_format {config.runs.rn_format!r}: {exc}")

    # Simulation root binaries and cfg/
    sim_root = config.paths.simulation_root
    if not sim_root.is_dir():
        errors.append(f"paths.simulation_root does not exist: {sim_root}")
    else:
        required_bins = [
            sim_root / "sim_telarray/bin/multipipe_corsika",
            sim_root / "sim_telarray/bin/sim_telarray",
        ]
        if config.campaign.mode != "simtel_only":
            required_bins.extend(
                [
                    sim_root / "corsika-run/corsika",
                    sim_root / "sim_telarray/bin/corsika_autoinputs",
                ]
            )
        for bin_path in required_bins:
            if not (bin_path.is_file() and os.access(bin_path, os.X_OK)):
                errors.append(f"Missing or non-executable binary: {bin_path}")
        if not (sim_root / "sim_telarray/cfg").is_dir():
            errors.append(f"Missing sim_telarray cfg directory: {sim_root / 'sim_telarray/cfg'}")

    for cfg_dir in config.paths.custom_cfg_dirs:
        if not cfg_dir.is_dir():
            errors.append(f"paths.custom_cfg_dirs entry does not exist: {cfg_dir}")

    # Site and array checks
    try:
        site_preset = get_site_preset(config.array.site)
    except ValueError as exc:
        errors.append(str(exc))
        site_preset = None

    if config.array.layout.strip().lower() not in ("alpha", "baseline", "hyper"):
        errors.append(
            f"Invalid array.layout {config.array.layout!r}; expected 'alpha', 'baseline', or 'hyper'"
        )

    if site_preset is not None:
        if site_preset.site_key == "Paranal" and config.array.include_magic:
            errors.append("MAGIC telescopes are only available at LaPalma, not Paranal.")
        if site_preset.site_key == "Paranal" and config.array.lst1_only:
            errors.append("array.lst1_only is only supported at LaPalma.")
        if site_preset.site_key == "LaPalma" and config.array.include_sst and config.array.custom_telescope_ids is None:
            # include_sst defaults to True in ArrayConfig; only reject if user isn't on LaPalma?
            # Keep default True harmless on LaPalma since LaPalma has no SSTs.
            pass
        if config.array.mst_camera is not None:
            cam = config.array.mst_camera.strip().lower()
            if cam not in ("nectarcam", "flashcam"):
                errors.append(f"Invalid array.mst_camera {config.array.mst_camera!r}")

        try:
            resolved_array = config.resolve_array()
            if resolved_array.telescope_count == 0:
                errors.append("Array selection resolved to 0 telescopes.")
            elif (
                config.campaign.mode != "corsika_only"
                and resolved_array.is_official_prod6_array
                and config.array.stereo_trigger
                and resolved_array.expected_trigger_file
            ):
                trig_candidates = [
                    cfg_dir / resolved_array.expected_trigger_file
                    for cfg_dir in config.paths.custom_cfg_dirs
                ]
                trig_candidates.append(
                    sim_root / "sim_telarray/cfg/CTA" / resolved_array.expected_trigger_file
                )
                if sim_root.is_dir() and not any(p.is_file() for p in trig_candidates):
                    errors.append(
                        f"Official Prod6 layout {resolved_array.official_layout_name!r} requires "
                        f"{resolved_array.expected_trigger_file}, which was not found in "
                        f"custom_cfg_dirs or {sim_root / 'sim_telarray/cfg/CTA'}. "
                        f"Use a supported layout (e.g. baseline/hyper/lst_only) or set array.stereo_trigger = false."
                    )
            if resolved_array.requires_custom_simtel_cfg and config.campaign.mode != "corsika_only":
                warnings.append(
                    f"Array {resolved_array.array_tag} ({resolved_array.telescope_count} telescopes) "
                    f"is not in the official Prod6 lookup table; a custom sim_telarray .cfg will be generated."
                )
        except ValueError as exc:
            errors.append(str(exc))

    # Atmosphere & shower checks (skip shower-only constraints in simtel_only mode)
    if config.campaign.mode != "simtel_only":
        if site_preset is not None:
            if (
                config.atmosphere.custom_atmofile is None
                and config.atmosphere.custom_atmosphere_number is None
                and config.atmosphere.profile not in site_preset.atmospheric_profiles
            ):
                avail = ", ".join(sorted(site_preset.atmospheric_profiles))
                errors.append(
                    f"Atmosphere profile {config.atmosphere.profile!r} is not available for "
                    f"{site_preset.site_key} (available: {avail})."
                )
        if config.atmosphere.custom_atmofile and config.atmosphere.custom_atmosphere_number is not None:
            errors.append("Specify only one of atmosphere.custom_atmofile or custom_atmosphere_number.")

        try:
            primary_preset = get_primary_preset(config.shower.primary)
        except ValueError as exc:
            errors.append(str(exc))
            primary_preset = None

        if not (0.0 <= config.shower.zenith_deg < 90.0):
            errors.append(f"shower.zenith_deg must be in [0, 90), got {config.shower.zenith_deg}")

        emin = config.shower.emin_tev if config.shower.emin_tev is not None else (
            primary_preset.default_emin_tev if primary_preset else None
        )
        emax = config.shower.emax_tev if config.shower.emax_tev is not None else (
            primary_preset.default_emax_tev if primary_preset else None
        )
        if emin is not None and emin <= 0:
            errors.append(f"shower.emin must be > 0 TeV, got {emin}")
        if emin is not None and emax is not None and emin > emax:
            errors.append(f"shower.emin ({emin} TeV) cannot exceed shower.emax ({emax} TeV)")

        if config.shower.nshow is not None and config.shower.nshow < 1:
            errors.append(f"shower.nshow must be >= 1, got {config.shower.nshow}")
        if config.shower.nscat is not None and config.shower.nscat < 1:
            errors.append(f"shower.nscat must be >= 1, got {config.shower.nscat}")
        if config.shower.cscat_m is not None and config.shower.cscat_m <= 0:
            errors.append(f"shower.cscat must be > 0 m, got {config.shower.cscat_m}")
        if config.shower.viewcone_deg is not None and config.shower.viewcone_deg < 0:
            errors.append(f"shower.viewcone must be >= 0 deg, got {config.shower.viewcone_deg}")
        if config.shower.cersiz <= 0:
            errors.append(f"shower.cersiz must be > 0, got {config.shower.cersiz}")

        if config.shower.fix_height is not None and config.shower.fix_depth_g_cm2 is not None:
            errors.append("Specify at most one of shower.fix_height or shower.fix_depth.")
        if config.shower.fix_depth_g_cm2 is not None and config.shower.fix_depth_g_cm2 < 0:
            errors.append(
                f"shower.fix_depth must be >= 0 g/cm^2, got {config.shower.fix_depth_g_cm2}"
            )
        if config.shower.fix_height is not None:
            try:
                parse_fix_height_to_cm(config.shower.fix_height)
            except ValueError as exc:
                errors.append(f"Invalid shower.fix_height: {exc}")

        if site_preset is not None:
            try:
                decl, _, _ = compute_geomagnetic_parameters(
                    site_preset.site_key, config.atmosphere.year, config.atmosphere.align_b_field
                )
                compute_corsika_azimuth_deg(config.shower.pointing, decl)
            except ValueError as exc:
                errors.append(str(exc))

        run_numbers = config.runs.resolve_run_numbers()
        if not run_numbers:
            errors.append("runs resolved to an empty run list.")
        if len(set(run_numbers)) != len(run_numbers):
            errors.append("runs.list contains duplicate run numbers.")
        if any(r <= 0 for r in run_numbers):
            errors.append("All run numbers must be positive integers.")

    if config.pjm.vnode < 1:
        errors.append(f"pjm.vnode must be >= 1, got {config.pjm.vnode}")
    if config.pjm.vnode_core < 1:
        errors.append(f"pjm.vnode_core must be >= 1, got {config.pjm.vnode_core}")

    # simtel variants
    if config.campaign.mode != "corsika_only":
        if not config.simtel_variants:
            errors.append("At least one [[simtel.variants]] entry is required.")
        seen_names: set[str] = set()
        for var in config.simtel_variants:
            if var.name in (".", "..") or not _SAFE_NAME_RE.match(var.name):
                errors.append(
                    f"Variant name {var.name!r} must be a single safe path segment matching {_SAFE_NAME_RE.pattern}"
                )
            if var.name in seen_names:
                errors.append(f"Duplicate simtel variant name: {var.name!r}")
            seen_names.add(var.name)
            if var.moonlight not in ("dark", "halfmoon", "fullmoon"):
                errors.append(f"Invalid moonlight mode {var.moonlight!r} in variant {var.name!r}")
            if var.nsb_scaling is not None and var.nsb_scaling <= 0:
                errors.append(f"Variant {var.name!r}: nsb_scaling must be > 0, got {var.nsb_scaling}")
            if var.offset_deg < 0:
                errors.append(f"Variant {var.name!r}: offset_deg must be >= 0, got {var.offset_deg}")
            elif config.campaign.mode != "simtel_only" and not var.ring_offset:
                eff_theta = config.shower.zenith_deg + var.offset_deg
                if not (0.0 <= eff_theta < 90.0):
                    errors.append(
                        f"Variant {var.name!r}: zenith_deg + offset_deg ({eff_theta}) must be in [0, 90)"
                    )
            if var.moonlight != "dark" and var.nsb_scaling is not None:
                warnings.append(
                    f"Variant {var.name!r}: nsb_scaling is ignored under {var.moonlight} mode in Prod6."
                )
            if var.moonlight == "halfmoon" and config.array.include_magic:
                warnings.append(
                    f"Variant {var.name!r}: MAGIC1.cfg/MAGIC2.cfg do not raise discriminator_threshold "
                    "under -DHALFMOON; override it via config_overrides if needed."
                )
            if var.moonlight == "fullmoon" and config.array.include_lst:
                warnings.append(
                    f"Variant {var.name!r}: Prod6 -DFULLMOON disables LST triggers."
                )

    if config.campaign.mode == "simtel_only":
        files = resolve_simtel_only_files(config)
        if not files:
            errors.append(
                "mode='simtel_only' found 0 CORSIKA files. Check [simtel_only].from_campaign or corsika_files."
            )
        else:
            missing = [f for f in files if not f.is_file()]
            if missing:
                errors.append(f"Missing CORSIKA input file(s): {missing[0]}")

    if errors:
        bullet_list = "\n  - ".join(errors)
        raise ConfigValidationError(f"Configuration validation failed:\n  - {bullet_list}")

    return warnings
