"""Unit tests for naming conventions, campaign layout, and PJM dry-run submission."""

from __future__ import annotations

import json
from pathlib import Path

from iact_sim.config import load_config
from iact_sim.layout import CampaignLayout, build_corsika_filename, build_simtel_stem
from iact_sim.runner import prepare_campaign
from iact_sim.scheduler import submit_campaign_pjm

SIMULATION_ROOT = Path("/disk/gamma/cta/work/zhipz/useful_software/simulation")


def test_naming_conventions(tmp_path: Path) -> None:
    toml_path = tmp_path / "cfg.toml"
    toml_path.write_text(
        f"""
[campaign]
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
include_lst = true
include_mst = false
include_magic = true

[shower]
primary = "gamma"
pointing = "North"
zenith = 70.0
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    assert cfg.resolve_campaign_name() == "LaPalma_4LST2MAGIC_gamma_za70_az0"
    assert (
        build_corsika_filename("gamma", 70.0, 0.0, 200)
        == "gamma_za70_az0_run000200.corsika.zst"
    )
    assert (
        build_simtel_stem(cfg, "dark", 200)
        == "gamma_za70_az0_run000200_LaPalma_4LST2MAGIC_dark"
    )


def test_pjm_dry_run_and_skip_existing(tmp_path: Path) -> None:
    toml_path = tmp_path / "batch.toml"
    toml_path.write_text(
        f"""
[campaign]
name = "pjm_dry_test"
output_root = "{tmp_path / 'out'}"
mode = "pipe"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[array]
site = "LaPalma"
include_lst = true
include_mst = false
include_magic = true

[runs]
start = 10
count = 3

[pjm]
rscgrp = "gamma"
vnode = 1
vnode_core = 1
elapse = "02:00:00"
conda_activate = "/disk/gamma/cta/work/zhipz/miniforge3/bin/activate"
conda_env = "base"
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    layout = prepare_campaign(cfg, source_toml_path=toml_path)
    jobs = submit_campaign_pjm(cfg, layout, dry_run=True)
    assert len(jobs) == 3
    script_text = Path(jobs[0]["script_path"]).read_text(encoding="utf-8")
    assert "#PJM -L" in script_text
    assert "rscgrp=gamma" in script_text
    assert "source /disk/gamma/cta/work/zhipz/miniforge3/bin/activate base" in script_text
    assert "iactsim run" in script_text

    # Mark run 10 as completed with a non-empty output file and verify --skip-existing skips it
    stem = build_simtel_stem(cfg, "dark", 10)
    out_file = layout.simtel_variant_dirs("dark").data_dir / f"{stem}.simtel.zst"
    out_file.write_bytes(b"simtel-ok")
    status_file = layout.status_file_for_run(10, cfg.runs.rn_format)
    status_file.write_text(json.dumps({"status": "ok"}), encoding="utf-8")

    remaining = submit_campaign_pjm(cfg, layout, dry_run=True, skip_existing=True)
    assert [j["run_number"] for j in remaining] == [11, 12]


def test_pjm_limit_validation_and_partial_manifest_on_failure(
    tmp_path: Path, monkeypatch
) -> None:
    import pytest
    from simplepjsub import PJM
    from iact_sim.layout import load_manifest

    toml_path = tmp_path / "batch_fail.toml"
    toml_path.write_text(
        f"""
[campaign]
name = "pjm_partial_test"
output_root = "{tmp_path / 'out'}"

[paths]
simulation_root = "{SIMULATION_ROOT}"

[runs]
start = 1
count = 3
""",
        encoding="utf-8",
    )
    cfg = load_config(toml_path)
    layout = prepare_campaign(cfg, source_toml_path=toml_path)

    with pytest.raises(ValueError, match="limit must be >= 1"):
        submit_campaign_pjm(cfg, layout, dry_run=True, limit=-1)

    calls = 0

    def fake_pjsub(self, *args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("simulated pjsub outage")
        return 1000 + calls

    monkeypatch.setattr(PJM, "pjsub", fake_pjsub)
    with pytest.raises(RuntimeError, match="simulated pjsub outage"):
        submit_campaign_pjm(cfg, layout, dry_run=False)

    manifest = load_manifest(layout.manifest_path)
    assert len(manifest["submissions"]) == 1
    assert manifest["submissions"][0]["jobs"][0]["job_id"] == 1001
