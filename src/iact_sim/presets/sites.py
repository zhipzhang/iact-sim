"""Site physics presets (elevation, geomagnetic field, atmospheric profiles, sim_telarray cfg)."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class GeomagneticReference:
    """IGRF geomagnetic reference parameters for a site at two epochs."""

    year_start: float
    declination_start_deg: float
    field_horizontal_start_ut: float
    field_vertical_start_ut: float
    year_end: float
    declination_end_deg: float
    field_horizontal_end_ut: float
    field_vertical_end_ut: float


@dataclass(frozen=True)
class AtmosphericProfileSpec:
    """Atmospheric density profile specification for CORSIKA."""

    mode: str  # "atmofile" or "number"
    value: str | int
    description: str


@dataclass(frozen=True)
class SitePreset:
    """Static physical and sim_telarray configuration metadata for a CTAO site."""

    site_key: str
    site_macro: str
    cta_macro: str
    observation_level_m: float
    default_mst_camera: str
    simtel_main_cfg: str
    simtel_include_subdirs: tuple[str, ...]
    geomagnetic_ref: GeomagneticReference
    atmospheric_profiles: dict[str, AtmosphericProfileSpec]


SITE_PRESETS: dict[str, SitePreset] = {
    "LaPalma": SitePreset(
        site_key="LaPalma",
        site_macro="SITE_LAPALMA",
        cta_macro="CTA_NORTH",
        observation_level_m=2156.0,
        default_mst_camera="nectarcam",
        simtel_main_cfg="cfg/CTA/CTA-PROD6-LaPalma.cfg",
        simtel_include_subdirs=("cfg/CTA", "cfg/MAGIC", "cfg/common", "cfg"),
        geomagnetic_ref=GeomagneticReference(
            year_start=2020.0,
            declination_start_deg=-5.3195,
            field_horizontal_start_ut=30.708,
            field_vertical_start_ut=23.571,
            year_end=2025.0,
            declination_end_deg=-4.3167,
            field_horizontal_end_ut=30.909,
            field_vertical_end_ut=23.409,
        ),
        atmospheric_profiles={
            "winter": AtmosphericProfileSpec(
                mode="atmofile",
                value="atmprof_ecmwf_north_winter_fixed.dat",
                description="ECMWF La Palma winter atmospheric density profile",
            ),
            "summer": AtmosphericProfileSpec(
                mode="atmofile",
                value="atmprof_ecmwf_north_summer_fixed.dat",
                description="ECMWF La Palma summer atmospheric density profile",
            ),
            "intermediate": AtmosphericProfileSpec(
                mode="atmofile",
                value="atmprof_ecmwf_north_intermediate_fixed.dat",
                description="ECMWF La Palma intermediate-season atmospheric density profile",
            ),
            "old": AtmosphericProfileSpec(
                mode="number",
                value=36,
                description="Prod-3b La Palma atmospheric profile (ATMOSPHERE 36)",
            ),
        },
    ),
    "Paranal": SitePreset(
        site_key="Paranal",
        site_macro="SITE_PARANAL",
        cta_macro="CTA_SOUTH",
        observation_level_m=2147.0,
        default_mst_camera="flashcam",
        simtel_main_cfg="cfg/CTA/CTA-PROD6-Paranal.cfg",
        simtel_include_subdirs=("cfg/CTA", "cfg/common", "cfg"),
        geomagnetic_ref=GeomagneticReference(
            year_start=2020.0,
            declination_start_deg=-3.433,
            field_horizontal_start_ut=20.925,
            field_vertical_start_ut=-9.119,
            year_end=2025.0,
            declination_end_deg=-4.533,
            field_horizontal_end_ut=20.552,
            field_vertical_end_ut=-9.367,
        ),
        atmospheric_profiles={
            "winter": AtmosphericProfileSpec(
                mode="atmofile",
                value="atmprof_ecmwf_south_winter_fixed.dat",
                description="ECMWF Paranal winter atmospheric density profile",
            ),
            "summer": AtmosphericProfileSpec(
                mode="atmofile",
                value="atmprof_ecmwf_south_summer_fixed.dat",
                description="ECMWF Paranal summer atmospheric density profile",
            ),
            "old": AtmosphericProfileSpec(
                mode="number",
                value=26,
                description="Prod-3b Paranal atmospheric profile (ATMOSPHERE 26)",
            ),
        },
    ),
}

_SITE_ALIASES = {
    "lapalma": "LaPalma",
    "la palma": "LaPalma",
    "cta-north": "LaPalma",
    "paranal": "Paranal",
    "cta-south": "Paranal",
}


def get_site_preset(site_name: str) -> SitePreset:
    """Resolve a site name (case-insensitive) to its :class:`SitePreset`."""
    canonical = _SITE_ALIASES.get(site_name.strip().lower())
    if canonical is None or canonical not in SITE_PRESETS:
        supported = ", ".join(sorted(SITE_PRESETS))
        raise ValueError(f"Unknown site {site_name!r}; expected one of: {supported}")
    return SITE_PRESETS[canonical]


def compute_geomagnetic_parameters(
    site_key: str,
    year: float = 2025.0,
    align_b_field: bool = False,
) -> tuple[float, float, float]:
    """Return ``(geomagnetic_declination_deg, field_horizontal_ut, field_vertical_ut)``.

    Linearly interpolates IGRF 2020 and 2025 reference values for *year*
    (fixing the upstream ``BFDECL2025 - BFDECL2025`` typo in Prod6 `.inc` files).
    When *align_b_field* is True, declination is set to ``0.0``.
    """
    site = get_site_preset(site_key)
    ref = site.geomagnetic_ref
    fraction = (float(year) - ref.year_start) / (ref.year_end - ref.year_start)

    field_horizontal_ut = ref.field_horizontal_start_ut + fraction * (
        ref.field_horizontal_end_ut - ref.field_horizontal_start_ut
    )
    field_vertical_ut = ref.field_vertical_start_ut + fraction * (
        ref.field_vertical_end_ut - ref.field_vertical_start_ut
    )
    if align_b_field:
        declination_deg = 0.0
    else:
        declination_deg = ref.declination_start_deg + fraction * (
            ref.declination_end_deg - ref.declination_start_deg
        )
    return round(declination_deg, 4), round(field_horizontal_ut, 3), round(field_vertical_ut, 3)


_CARDINAL_ASTRONOMICAL_AZIMUTH = {
    "north": 0.0,
    "n": 0.0,
    "east": 90.0,
    "e": 90.0,
    "south": 180.0,
    "s": 180.0,
    "west": 270.0,
    "w": 270.0,
}


def compute_corsika_azimuth_deg(
    pointing: str | float | int,
    geomagnetic_declination_deg: float,
) -> tuple[float, float]:
    """Convert astronomical arrival direction to ``(astronomical_azimuth_deg, corsika_phip_deg)``.

    Astronomical azimuth is measured clockwise from geographic North (0=North,
    90=East, 180=South, 270=West) indicating where showers arrive *from*.
    CORSIKA ``PHIP`` is the particle propagation direction relative to geomagnetic
    North: ``PHIP = declination_deg + 180 - astronomical_azimuth_deg``.
    """
    if isinstance(pointing, str):
        stripped = pointing.strip()
        lowered = stripped.lower()
        if lowered in _CARDINAL_ASTRONOMICAL_AZIMUTH:
            astronomical_azimuth_deg = _CARDINAL_ASTRONOMICAL_AZIMUTH[lowered]
        else:
            try:
                astronomical_azimuth_deg = float(stripped)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid pointing {pointing!r}; expected North, South, East, West, or numeric degrees"
                ) from exc
    else:
        astronomical_azimuth_deg = float(pointing)

    if isinstance(pointing, str) and pointing.strip().lower() in ("west", "w"):
        corsika_phip_deg = geomagnetic_declination_deg + 270.0
    else:
        corsika_phip_deg = geomagnetic_declination_deg + 180.0 - astronomical_azimuth_deg

    return round(astronomical_azimuth_deg, 4), round(corsika_phip_deg, 4)
