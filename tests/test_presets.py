"""Unit tests for site, array, and primary particle presets."""

from __future__ import annotations

import pytest

from iact_sim.presets import (
    compute_corsika_azimuth_deg,
    compute_geomagnetic_parameters,
    get_primary_preset,
    get_site_preset,
    resolve_array_telescopes,
)


def test_geomagnetic_interpolation_and_align() -> None:
    decl_2020, h_2020, z_2020 = compute_geomagnetic_parameters("LaPalma", year=2020.0)
    assert decl_2020 == pytest.approx(-5.3195)
    assert h_2020 == pytest.approx(30.708)
    assert z_2020 == pytest.approx(23.571)

    decl_2025, h_2025, z_2025 = compute_geomagnetic_parameters("LaPalma", year=2025.0)
    assert decl_2025 == pytest.approx(-4.3167)
    assert h_2025 == pytest.approx(30.909)
    assert z_2025 == pytest.approx(23.409)

    # Verify linear interpolation fix (midpoint between 2020 and 2025)
    decl_mid, _, _ = compute_geomagnetic_parameters("LaPalma", year=2022.5)
    assert decl_mid == pytest.approx((-5.3195 + -4.3167) / 2.0, abs=1e-4)

    decl_aligned, _, _ = compute_geomagnetic_parameters("LaPalma", year=2025.0, align_b_field=True)
    assert decl_aligned == 0.0


def test_corsika_azimuth_conversion() -> None:
    decl = -4.3167
    azm_n, phip_n = compute_corsika_azimuth_deg("North", decl)
    assert azm_n == 0.0
    assert phip_n == pytest.approx(175.6833)

    azm_s, phip_s = compute_corsika_azimuth_deg("South", decl)
    assert azm_s == 180.0
    assert phip_s == pytest.approx(-4.3167)

    azm_e, phip_e = compute_corsika_azimuth_deg("East", decl)
    assert azm_e == 90.0
    assert phip_e == pytest.approx(85.6833)

    azm_w, phip_w = compute_corsika_azimuth_deg("West", decl)
    assert azm_w == 270.0
    assert phip_w == pytest.approx(265.6833)

    azm_num, phip_num = compute_corsika_azimuth_deg(45.0, decl)
    assert azm_num == 45.0
    assert phip_num == pytest.approx(decl + 135.0)


def test_lapalma_array_resolution_and_ordering() -> None:
    lst_only = resolve_array_telescopes(
        "LaPalma", layout="baseline", include_lst=True, include_mst=False, include_magic=False
    )
    assert lst_only.telescope_count == 4
    assert lst_only.array_tag == "4LST"
    assert lst_only.is_official_prod6_array
    assert lst_only.expected_trigger_file == "array_trigger_prod6_lapalma_4_0_0.dat"

    lst_magic = resolve_array_telescopes(
        "LaPalma", layout="baseline", include_lst=True, include_mst=False, include_magic=True
    )
    assert lst_magic.telescope_count == 6
    assert lst_magic.lst_count == 4
    assert lst_magic.magic_count == 2
    assert lst_magic.array_tag == "4LST2MAGIC"
    assert lst_magic.is_official_prod6_array
    assert lst_magic.expected_trigger_file == "array_trigger_prod6_lapalma_4_0_2.dat"
    assert [t.telescope_type for t in lst_magic.telescopes] == [
        "LST", "LST", "LST", "LST", "MAGIC", "MAGIC"
    ]

    # Custom subarray: out-of-order input must be sorted LST -> MAGIC
    custom = resolve_array_telescopes(
        "LaPalma",
        custom_telescope_ids=["MAGIC-1", "LSTN-02", "MAGIC-2", "LSTN-01"],
    )
    assert custom.telescope_count == 4
    assert custom.requires_custom_simtel_cfg
    assert [t.label for t in custom.telescopes] == ["LSTN-02", "LSTN-01", "MAGIC-1", "MAGIC-2"]


def test_paranal_and_primaries() -> None:
    paranal = resolve_array_telescopes("Paranal", layout="baseline")
    assert paranal.telescope_count == 79
    assert (paranal.lst_count, paranal.mst_count, paranal.sst_count) == (4, 25, 50)
    assert paranal.expected_trigger_file == "array_trigger_prod6_paranal_4_25_50_0.dat"

    assert get_site_preset("cta-north").site_key == "LaPalma"
    assert get_primary_preset("mu-").corsika_particle_id == 6
    assert get_primary_preset("gamma").default_simtel_power_law_index == pytest.approx(2.50)
