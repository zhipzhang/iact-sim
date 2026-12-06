"""Unit tests for CORSIKA input card, sim_telarray command, and multipipe.cfg."""

from __future__ import annotations

from pathlib import Path

from iact_sim.config import load_config
from iact_sim.corsika import render_corsika_input_card
from iact_sim.layout import CampaignLayout
from iact_sim.simtel import (
    build_simtel_command,
    render_custom_array_cfg,
    render_multipipe_config,
)

SIMULATION_ROOT = Path("/disk/gamma/cta/work/zhipz/useful_software/simulation")


def test_corsika_input_card_structure(tmp_path: Path) -> None:
    toml_path = tmp_path / "muon.toml"
    toml_path.write_text(
        f"""
[campaign]
name = "muon_test"
output_root = "{tmp_path / 'out'}"
mode = "pipe_and_keep"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
include_lst = true
include_mst = false
include_magic = true

[shower]
primary = "muon"
pointing = "North"
zenith = 60.0
emin = 0.005
emax = 0.5
nshow = 100
nscat = 10
cscat = 500.0
fix_height = "30km"
store_emitter = true
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    layout = CampaignLayout.from_config(cfg)
    arr = cfg.resolve_array()
    card = render_corsika_input_card(cfg, arr, layout)

    # IACT ATMOFILE must appear before ATMOSPHERE 99 Y
    atmofile_idx = card.index("IACT ATMOFILE atmprof_ecmwf_north_winter_fixed.dat")
    atmosphere_idx = card.index("ATMOSPHERE 99 Y")
    assert atmofile_idx < atmosphere_idx

    assert "PRMPAR  6" in card
    assert "ERANGE  5  500" in card
    assert "FIXHEI  3.0000e+06  0" in card
    assert "IACT store-emitter 1" in card
    assert card.count("TELESCOPE ") == 6
    assert "TELFIL |" in card
    assert f"IACT TELOPT -c {layout.multipipe_cfg_path}" in card


def test_simtel_command_and_multipipe(tmp_path: Path) -> None:
    custom_dir = tmp_path / "my_cfg"
    custom_dir.mkdir()
    toml_path = tmp_path / "gamma.toml"
    toml_path.write_text(
        f"""
[campaign]
name = "gamma_test"
output_root = "{tmp_path / 'out'}"
mode = "pipe_and_keep"

[paths]
simulation_root = "{SIMULATION_ROOT}"
custom_cfg_dirs = ["{custom_dir}"]

[array]
site = "LaPalma"
include_lst = true
include_mst = false
include_magic = true

[shower]
primary = "gamma"
pointing = "North"
zenith = 70.0

[[simtel.variants]]
name = "dark"
nsb_autoscale = true
nsb_scaling = 1.5

[[simtel.variants]]
name = "halfmoon"
moonlight = "halfmoon"
offset_deg = 0.5
ring_offset = true
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    layout = CampaignLayout.from_config(cfg)
    arr = cfg.resolve_array()

    cmd_dark, log_dark = build_simtel_command(
        cfg, arr, cfg.simtel_variants[0], layout, runtime_env={"CORSIKA_RUN": "200"}
    )
    assert f"-I{custom_dir}" in cmd_dark
    assert "-DNUM_TELESCOPES=6" in cmd_dark
    assert "-DWITH_MAGIC" in cmd_dark
    assert "-DNSB_AUTOSCALE" in cmd_dark
    assert "iobuf_maximum=1000000000" in cmd_dark
    assert "maximum_telescopes=6" in cmd_dark
    assert "NSB_SCALING_FACTOR=1.5" in cmd_dark
    assert "power_law=2.50" in cmd_dark
    assert "run000200_LaPalma_4LST2MAGIC_dark.log.gz" in str(log_dark)

    cmd_moon, _ = build_simtel_command(
        cfg, arr, cfg.simtel_variants[1], layout, runtime_env={"CORSIKA_RUN": "200"}
    )
    assert "-DHALFMOON" in cmd_moon
    assert "-DNSB_AUTOSCALE" not in cmd_moon
    assert "random_viewing_ring=0.5,0.5" in cmd_moon

    mp_cfg = render_multipipe_config(cfg, layout, python_executable="/usr/bin/python3")
    assert "--variant dark" in mp_cfg
    assert "--variant halfmoon" in mp_cfg
    assert "--archive-corsika" in mp_cfg


def test_custom_subarray_cfg_rendering(tmp_path: Path) -> None:
    toml_path = tmp_path / "custom.toml"
    toml_path.write_text(
        f"""
[campaign]
name = "custom_subarray"
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
custom_telescope_ids = ["LSTN-01", "LSTN-02", "MAGIC-1", "MAGIC-2"]
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    arr = cfg.resolve_array()
    assert arr.requires_custom_simtel_cfg
    custom_cfg = render_custom_array_cfg(cfg, arr)
    assert "# include <CTA-PROD6-LST-prototype.cfg>" in custom_cfg
    assert "# include <CTA-PROD6-LST.cfg>" in custom_cfg
    assert "# include <MAGIC1.cfg>" in custom_cfg
    assert "# include <MAGIC2.cfg>" in custom_cfg


def test_corsika_phi_float32_rounding_absorbed(tmp_path: Path) -> None:
    toml_path = tmp_path / "phi.toml"
    toml_path.write_text(
        f"""
[campaign]
name = "phi_test"
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
include_lst = true
include_mst = false
include_magic = true
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    layout = CampaignLayout.from_config(cfg)
    arr = cfg.resolve_array()

    for raw_phi in ("0.000301297", "359.9997"):
        cmd, _ = build_simtel_command(
            cfg,
            arr,
            cfg.simtel_variants[0],
            layout,
            runtime_env={"CORSIKA_RUN": "1", "CORSIKA_THETA": "20.0", "CORSIKA_PHI": raw_phi},
        )
        assert "telescope_phi=0" in cmd
        assert any("gamma_za20_az0_run000001_LaPalma_4LST2MAGIC_dark.simtel.zst" in arg for arg in cmd)


def test_custom_lst1_mono_defines_lst1_mono(tmp_path: Path) -> None:
    toml_path = tmp_path / "lst1_custom.toml"
    toml_path.write_text(
        f"""
[campaign]
name = "lst1_custom"
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
custom_telescope_ids = ["LSTN-01"]
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    arr = cfg.resolve_array()
    custom_cfg = render_custom_array_cfg(cfg, arr)
    assert "#define LST1_MONO 1" in custom_cfg
