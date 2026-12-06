"""Unit tests for TOML loading, inheritance, and pre-flight validation."""

from __future__ import annotations

from pathlib import Path

import pytest

from iact_sim.config import (
    ConfigValidationError,
    load_config,
    parse_fix_height_to_cm,
    validate_config,
)

SIMULATION_ROOT = Path("/disk/gamma/cta/work/zhipz/useful_software/simulation")


def _write_toml(tmp_path: Path, name: str, body: str) -> Path:
    path = tmp_path / name
    path.write_text(body, encoding="utf-8")
    return path


def test_parse_fix_height_units() -> None:
    assert parse_fix_height_to_cm("30km") == pytest.approx(3.0e6)
    assert parse_fix_height_to_cm("30000m") == pytest.approx(3.0e6)
    assert parse_fix_height_to_cm("3.0e6cm") == pytest.approx(3.0e6)
    assert parse_fix_height_to_cm(30) == pytest.approx(3.0e6)


def test_unknown_toml_key_rejected(tmp_path: Path) -> None:
    cfg_path = _write_toml(
        tmp_path,
        "bad_key.toml",
        f"""
[campaign]
output_root = "{tmp_path / 'out'}"
unknown_field = 123
""",
    )
    with pytest.raises(ConfigValidationError, match="unknown_field"):
        load_config(cfg_path)


def test_validation_catches_physics_and_trigger_errors(tmp_path: Path) -> None:
    # 1. Paranal + MAGIC + intermediate atmosphere + emin > emax + fix_height & fix_depth
    cfg_path = _write_toml(
        tmp_path,
        "invalid.toml",
        f"""
[campaign]
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "Paranal"
include_magic = true

[atmosphere]
profile = "intermediate"

[shower]
emin = 10.0
emax = 1.0
fix_height = "30km"
fix_depth = 500.0
""",
    )
    cfg = load_config(cfg_path)
    with pytest.raises(ConfigValidationError) as exc_info:
        validate_config(cfg)
    msg = str(exc_info.value)
    assert "MAGIC telescopes are only available at LaPalma" in msg
    assert "intermediate" in msg
    assert "cannot exceed" in msg
    assert "fix_height or shower.fix_depth" in msg


def test_validation_catches_missing_alpha_plus_trigger_file(tmp_path: Path) -> None:
    cfg_path = _write_toml(
        tmp_path,
        "alpha_plus.toml",
        f"""
[campaign]
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
layout = "alpha"
include_lst = true
include_mst = true
include_magic = true
""",
    )
    cfg = load_config(cfg_path)
    with pytest.raises(ConfigValidationError, match="array_trigger_prod6_lapalma_4_9_2.dat"):
        validate_config(cfg)


def test_simtel_only_from_campaign_inheritance(tmp_path: Path) -> None:
    parent_dir = tmp_path / "parent_campaign"
    corsika_dir = parent_dir / "corsika"
    corsika_dir.mkdir(parents=True)
    dummy_corsika = corsika_dir / "muon_za60_az0_run000001.corsika.zst"
    dummy_corsika.write_bytes(b"placeholder")

    _write_toml(
        parent_dir,
        "config.toml",
        f"""
[campaign]
name = "parent_campaign"
output_root = "{tmp_path}"
mode = "corsika_only"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
include_lst = true
include_mst = false
include_magic = true
""",
    )

    reproc_toml = _write_toml(
        tmp_path,
        "reproc.toml",
        f"""
[campaign]
name = "reproc"
output_root = "{tmp_path}"
mode = "simtel_only"

[simtel_only]
from_campaign = "{parent_dir}"

[[simtel.variants]]
name = "halfmoon"
moonlight = "halfmoon"
""",
    )
    cfg = load_config(reproc_toml)
    warnings = validate_config(cfg)
    assert cfg.array.include_magic is True
    assert cfg.resolve_array().telescope_count == 6
    assert any("MAGIC1.cfg/MAGIC2.cfg" in w for w in warnings)


def test_type_range_and_path_escape_validation(tmp_path: Path) -> None:
    # String boolean rejected
    bad_bool = _write_toml(
        tmp_path,
        "bad_bool.toml",
        f"""
[campaign]
output_root = "{tmp_path / 'out'}"
cleanup_work = "false"
""",
    )
    with pytest.raises(ConfigValidationError, match="must be a boolean"):
        load_config(bad_bool)

    # Path escape & negative values rejected
    escape_cfg = load_config(
        _write_toml(
            tmp_path,
            "escape.toml",
            f"""
[campaign]
name = ".."
output_root = "{tmp_path / 'out'}"
filename_template = "/tmp/outside"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[shower]
fix_height = "-1km"
viewcone = -1.0

[[simtel.variants]]
name = ".."
nsb_scaling = -2.0

[pjm]
vnode_core = 0
""",
        )
    )
    with pytest.raises(ConfigValidationError) as exc_info:
        validate_config(escape_cfg)
    msg = str(exc_info.value)
    assert "campaign.name" in msg
    assert "filename_template" in msg
    assert "fix_height" in msg
    assert "viewcone" in msg
    assert "Variant name" in msg
    assert "nsb_scaling" in msg
    assert "vnode_core" in msg


def test_custom_cfg_dir_provides_trigger_file(tmp_path: Path) -> None:
    custom_dir = tmp_path / "custom_cfg"
    custom_dir.mkdir()
    (custom_dir / "array_trigger_prod6_lapalma_4_9_2.dat").write_text("% stub\n", encoding="utf-8")

    cfg = load_config(
        _write_toml(
            tmp_path,
            "alpha_plus_custom.toml",
            f"""
[campaign]
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"
custom_cfg_dirs = ["{custom_dir}"]

[array]
site = "LaPalma"
layout = "alpha"
include_lst = true
include_mst = true
include_magic = true
""",
        )
    )
    validate_config(cfg)
