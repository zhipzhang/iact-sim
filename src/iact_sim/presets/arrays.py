"""Telescope coordinates, Prod6 layout presets, and sim_telarray array resolution."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

_TYPE_ORDER = {
    "LST": 0,
    "MST": 1,
    "SST": 2,
    "SCT": 3,
    "MAGIC": 4,
}


@dataclass(frozen=True)
class TelescopePosition:
    """Single telescope entry in CORSIKA coordinates (meters relative to OBSLEV)."""

    telescope_type: str  # "LST", "MST", "SST", "SCT", "MAGIC"
    label: str           # e.g. "LSTN-01", "MSTN-01", "MAGIC-1"
    x_m: float
    y_m: float
    z_m: float
    sphere_radius_m: float
    layout_tier: str     # "alpha", "beta", "baseline", "hyper", "magic"


# ---------------------------------------------------------------------------
# La Palma (CTAO-North) Prod6 coordinates (OBSLEV = 2156 m)
# ---------------------------------------------------------------------------

LAPALMA_LSTS: tuple[TelescopePosition, ...] = (
    TelescopePosition("LST", "LSTN-01", -70.91, -52.35, 45.00, 12.50, "alpha"),
    TelescopePosition("LST", "LSTN-02", -35.28, 65.92, 32.50, 12.50, "alpha"),
    TelescopePosition("LST", "LSTN-03", 75.31, 50.21, 28.20, 12.50, "alpha"),
    TelescopePosition("LST", "LSTN-04", 30.88, -63.78, 32.80, 12.50, "alpha"),
)

LAPALMA_MSTS: tuple[TelescopePosition, ...] = (
    # Alpha (9 MSTs)
    TelescopePosition("MST", "MSTN-01", -211.62, 5.43, 48.50, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-02", -153.29, 168.86, 28.70, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-03", 26.86, 208.54, 11.40, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-04", 175.66, 72.85, 9.50, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-05", 131.67, -194.84, 31.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-06", -83.94, -194.98, 45.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-07", -215.81, -167.68, 65.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-10", 20.20, -352.85, 62.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTN-15", 4.64, -0.71, 29.50, 9.15, "alpha"),
    # Additional Baseline (+6 MSTs -> 15 total)
    TelescopePosition("MST", "MSTN-08", -99.04, 331.49, 11.70, 9.15, "baseline"),
    TelescopePosition("MST", "MSTN-09", 221.68, -355.66, 49.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTN-11", -197.33, -335.44, 79.20, 9.15, "baseline"),
    TelescopePosition("MST", "MSTN-12", -303.85, 339.61, 24.30, 9.15, "baseline"),
    TelescopePosition("MST", "MSTN-13", -346.05, 129.97, 60.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTN-14", -375.99, -78.47, 83.60, 9.15, "baseline"),
    # Additional Hyper (+11 MSTs -> 26 total)
    TelescopePosition("MST", "MSTN-01C", -197.12, 55.09, 48.50, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-02A", -128.65, 241.46, 28.70, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-07C", -237.46, -137.00, 65.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-100", -149.97, 90.03, 32.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-101", -160.19, -230.13, 62.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-103", -310.11, 165.15, 50.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-104", -285.23, -14.96, 65.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-105", -330.23, -200.06, 41.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-113", -346.04, 10.06, 83.60, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-114", -303.83, 195.20, 42.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTN-115", -242.09, 370.21, 42.00, 9.15, "hyper"),
)

LAPALMA_MAGICS: tuple[TelescopePosition, ...] = (
    TelescopePosition("MAGIC", "MAGIC-1", -23.51, -192.01, 43.25, 10.00, "magic"),
    TelescopePosition("MAGIC", "MAGIC-2", -94.03, -144.07, 44.40, 10.00, "magic"),
)


# ---------------------------------------------------------------------------
# Paranal (CTAO-South) Prod6 coordinates (OBSLEV = 2147 m)
# ---------------------------------------------------------------------------

PARANAL_LSTS: tuple[TelescopePosition, ...] = (
    TelescopePosition("LST", "LSTS-01", -20.63, -64.84, 34.00, 12.50, "baseline"),
    TelescopePosition("LST", "LSTS-02", 80.04, -0.77, 29.00, 12.50, "baseline"),
    TelescopePosition("LST", "LSTS-03", -19.39, 65.22, 31.00, 12.50, "baseline"),
    TelescopePosition("LST", "LSTS-04", -105.06, 1.15, 33.00, 12.50, "baseline"),
)

PARANAL_MSTS: tuple[TelescopePosition, ...] = (
    # Alpha / Beta (14 MSTs)
    TelescopePosition("MST", "MSTS-01", 0.00, 0.00, 24.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-02", 1.45, 151.07, 25.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-03", -1.45, -151.07, 31.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-04", 150.79, 73.60, 21.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-05", 149.35, -76.48, 26.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-06", 152.38, 238.67, 24.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-07", 147.77, -241.55, 30.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-08", 313.15, -3.00, 19.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-09", -150.79, -73.59, 28.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-10", -149.35, 76.48, 28.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-11", -152.38, -238.67, 38.50, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-12", -147.77, 241.55, 27.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-13", -314.70, -159.07, 35.00, 9.15, "alpha"),
    TelescopePosition("MST", "MSTS-14", -311.59, 165.08, 30.50, 9.15, "alpha"),
    # Baseline (+11 MSTs -> 25 total)
    TelescopePosition("MST", "MSTS-115", -3.12, -325.15, 39.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-116", 3.12, 325.15, 24.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-117", 311.59, -165.08, 27.50, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-118", 314.70, 159.07, 19.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-119", 286.82, -453.01, 38.50, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-120", 295.46, 447.42, 25.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-121", -313.15, 3.00, 29.50, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-122", -286.82, 453.01, 17.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-123", -295.46, -447.42, 52.00, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-124", 582.28, -5.59, 13.50, 9.15, "baseline"),
    TelescopePosition("MST", "MSTS-125", -582.28, 5.59, 36.00, 9.15, "baseline"),
    # Hyper (+8 MSTs -> 33 total)
    TelescopePosition("MST", "MSTS-126", 409.35, 325.26, 52.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTS-127", 410.12, -324.12, 52.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTS-128", -411.11, 325.13, 52.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTS-129", -410.34, -324.25, 52.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTS-130", 147.18, -406.64, 30.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTS-131", 146.99, 407.82, 30.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTS-132", -147.99, -406.81, 30.00, 9.15, "hyper"),
    TelescopePosition("MST", "MSTS-133", -148.17, 407.65, 30.00, 9.15, "hyper"),
)

PARANAL_SSTS: tuple[TelescopePosition, ...] = (
    # Alpha (37 SSTs)
    TelescopePosition("SST", "SSTS-01", 199.09, -1.91, 16.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-02", -230.11, 2.21, 22.75, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-03", -252.24, -322.76, 40.75, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-04", -246.00, 327.55, 17.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-05", -254.66, -574.88, 54.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-06", -243.58, 579.66, 8.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-07", -227.76, -795.27, 68.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-08", -212.45, 799.49, 10.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-09", -4.79, -499.24, 39.75, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-10", 4.79, 499.24, 11.75, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-11", -7.19, -749.36, 62.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-12", 7.19, 749.35, 12.75, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-13", 246.00, -327.55, 27.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-14", 252.24, 322.76, 16.75, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-15", 243.58, -579.66, 41.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-16", 254.66, 574.88, 17.75, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-17", 212.45, -799.49, 56.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-18", 227.75, 795.26, 25.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-19", -500.49, -125.27, 31.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-20", -497.99, 134.85, 28.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-21", -504.03, -494.45, 59.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-22", -494.44, 504.03, 10.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-23", -473.94, -799.91, 76.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-24", -458.50, 808.85, 17.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-25", 497.99, -134.85, 12.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-26", 500.48, 125.27, 9.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-27", 494.45, -504.03, 30.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-28", 504.03, 494.45, 10.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-29", 458.50, -808.86, 54.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-30", 473.94, 799.91, 37.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-31", -791.38, 7.59, 30.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-32", -744.83, 374.36, 17.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-33", -751.88, -359.99, 54.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-34", -811.16, 656.15, 10.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-35", -823.61, -640.46, 74.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-36", 790.38, -7.58, 4.25, 3.00, "alpha"),
    TelescopePosition("SST", "SSTS-37", 744.83, -374.36, 15.25, 3.00, "alpha"),
    # Beta (+5 SSTs -> 42 total)
    TelescopePosition("SST", "SSTS-38", 751.88, 359.99, 6.25, 3.00, "beta"),
    TelescopePosition("SST", "SSTS-39", 810.17, -656.14, 41.25, 3.00, "beta"),
    TelescopePosition("SST", "SSTS-40", 822.61, 640.47, 18.75, 3.00, "beta"),
    TelescopePosition("SST", "SSTS-41", 9.12, 950.45, 28.25, 3.00, "beta"),
    TelescopePosition("SST", "SSTS-42", -9.12, -950.45, 75.25, 3.00, "beta"),
    # Baseline (+8 SSTs -> 50 total)
    TelescopePosition("SST", "SSTS-43", -957.36, -189.92, 39.25, 3.00, "baseline"),
    TelescopePosition("SST", "SSTS-44", -953.54, 208.26, 22.75, 3.00, "baseline"),
    TelescopePosition("SST", "SSTS-45", 953.54, -208.26, 7.75, 3.00, "baseline"),
    TelescopePosition("SST", "SSTS-46", 957.36, 189.93, 5.25, 3.00, "baseline"),
    TelescopePosition("SST", "SSTS-47", -1025.48, -510.45, 59.25, 3.00, "baseline"),
    TelescopePosition("SST", "SSTS-48", -1015.49, 530.04, 13.25, 3.00, "baseline"),
    TelescopePosition("SST", "SSTS-49", 1015.49, -530.04, 31.25, 3.00, "baseline"),
    TelescopePosition("SST", "SSTS-50", 1025.47, 510.45, 25.25, 3.00, "baseline"),
)


# ---------------------------------------------------------------------------
# Official Prod6 NUM_TELESCOPES lookup tables (from CTA-PROD6-*-Array.cfg)
# ---------------------------------------------------------------------------

# Maps (lst_count, mst_count, magic_count) -> official layout label
OFFICIAL_LAPALMA_COUNTS: dict[tuple[int, int, int], str] = {
    (1, 0, 0): "LST-1 (mono)",
    (1, 0, 2): "LST-1 (mono) + MAGIC",
    (4, 0, 0): "LST-only",
    (4, 0, 2): "LSTs + MAGIC",
    (0, 9, 0): "Alpha (MST-only)",
    (4, 9, 0): "Alpha",
    (4, 9, 2): "Alpha+",
    (0, 15, 0): "Baseline (MST-only)",
    (4, 15, 0): "Baseline",
    (4, 15, 2): "Baseline+",
    (4, 26, 0): "Hyper",
    (4, 26, 2): "Hyper+",
}

# Maps (lst_count, mst_count, sst_count, sct_count) -> official layout label
OFFICIAL_PARANAL_COUNTS: dict[tuple[int, int, int, int], str] = {
    (4, 0, 0, 0): "LST-only",
    (0, 14, 0, 0): "Alpha (MST-only)",
    (0, 25, 0, 0): "Baseline (MST-only)",
    (0, 0, 37, 0): "Alpha (SST-only)",
    (0, 14, 37, 0): "Alpha",
    (4, 14, 37, 0): "Alpha+",
    (4, 14, 42, 0): "Beta",
    (4, 25, 50, 0): "Baseline",
    (4, 33, 50, 0): "Hyper",
}


@dataclass(frozen=True)
class ResolvedArray:
    """Resolved telescope list and metadata for both CORSIKA and sim_telarray."""

    site_key: str
    telescopes: tuple[TelescopePosition, ...]
    lst_count: int
    mst_count: int
    sst_count: int
    sct_count: int
    magic_count: int
    telescope_count: int
    array_tag: str
    is_official_prod6_array: bool
    official_layout_name: str | None
    expected_trigger_file: str | None
    requires_custom_simtel_cfg: bool


def all_telescopes_for_site(site_key: str) -> dict[str, TelescopePosition]:
    """Return a lookup dictionary of all known Prod6 telescope labels for *site_key*."""
    if site_key == "LaPalma":
        pool: Sequence[TelescopePosition] = LAPALMA_LSTS + LAPALMA_MSTS + LAPALMA_MAGICS
    elif site_key == "Paranal":
        pool = PARANAL_LSTS + PARANAL_MSTS + PARANAL_SSTS
    else:
        raise ValueError(f"Unsupported site_key: {site_key!r}")
    return {tel.label: tel for tel in pool}


def _build_array_tag(
    lst_count: int,
    mst_count: int,
    sst_count: int,
    sct_count: int,
    magic_count: int,
    is_custom: bool,
) -> str:
    parts: list[str] = []
    if lst_count:
        parts.append(f"{lst_count}LST")
    if mst_count:
        parts.append(f"{mst_count}MST")
    if sst_count:
        parts.append(f"{sst_count}SST")
    if sct_count:
        parts.append(f"{sct_count}SCT")
    if magic_count:
        parts.append(f"{magic_count}MAGIC")
    tag = "".join(parts) or "Empty"
    return f"Custom{tag}" if is_custom else tag


def resolve_array_telescopes(
    site_key: str,
    layout: str = "baseline",
    include_lst: bool = True,
    lst1_only: bool = False,
    include_mst: bool = True,
    include_sst: bool = True,
    include_magic: bool = False,
    custom_telescope_ids: Sequence[str] | None = None,
) -> ResolvedArray:
    """Resolve selected telescopes in strict CORSIKA/sim_telarray type order."""
    layout_normalized = layout.strip().lower()
    selected: list[TelescopePosition] = []
    is_custom_selection = custom_telescope_ids is not None

    if custom_telescope_ids is not None:
        catalogue = all_telescopes_for_site(site_key)
        seen: set[str] = set()
        for tel_id in custom_telescope_ids:
            if tel_id not in catalogue:
                raise ValueError(
                    f"Unknown telescope label {tel_id!r} for site {site_key!r}. "
                    f"Available: {', '.join(catalogue)}"
                )
            if tel_id in seen:
                raise ValueError(f"Duplicate telescope label {tel_id!r} in custom_telescope_ids")
            seen.add(tel_id)
            selected.append(catalogue[tel_id])
    elif site_key == "LaPalma":
        allowed_tiers = {"alpha"}
        if layout_normalized in ("baseline", "hyper"):
            allowed_tiers.add("baseline")
        if layout_normalized == "hyper":
            allowed_tiers.add("hyper")

        if include_lst:
            selected.extend(LAPALMA_LSTS[:1] if lst1_only else LAPALMA_LSTS)
        if include_mst:
            selected.extend(t for t in LAPALMA_MSTS if t.layout_tier in allowed_tiers)
        if include_magic:
            selected.extend(LAPALMA_MAGICS)
    elif site_key == "Paranal":
        allowed_mst_tiers = {"alpha"}
        allowed_sst_tiers = {"alpha"}
        if layout_normalized in ("baseline", "hyper"):
            allowed_mst_tiers.add("baseline")
            allowed_sst_tiers.update(("beta", "baseline"))
        if layout_normalized == "hyper":
            allowed_mst_tiers.add("hyper")

        if include_lst:
            # In official Prod6 Alpha, 4 LSTs are only included in Alpha+ (otherwise 0 LSTs)
            selected.extend(PARANAL_LSTS)
        if include_mst:
            selected.extend(t for t in PARANAL_MSTS if t.layout_tier in allowed_mst_tiers)
        if include_sst:
            selected.extend(t for t in PARANAL_SSTS if t.layout_tier in allowed_sst_tiers)
    else:
        raise ValueError(f"Unsupported site_key: {site_key!r}")

    # Enforce strict type order expected by CTA-PROD6-*-Array.cfg:
    # LST -> MST -> SST -> SCT -> MAGIC
    ordered = tuple(sorted(selected, key=lambda tel: _TYPE_ORDER[tel.telescope_type]))

    lst_count = sum(1 for t in ordered if t.telescope_type == "LST")
    mst_count = sum(1 for t in ordered if t.telescope_type == "MST")
    sst_count = sum(1 for t in ordered if t.telescope_type == "SST")
    sct_count = sum(1 for t in ordered if t.telescope_type == "SCT")
    magic_count = sum(1 for t in ordered if t.telescope_type == "MAGIC")
    telescope_count = len(ordered)

    if site_key == "LaPalma":
        counts_key = (lst_count, mst_count, magic_count)
        official_name = OFFICIAL_LAPALMA_COUNTS.get(counts_key)
        expected_trigger = (
            f"array_trigger_prod6_lapalma_{lst_count}_{mst_count}_{magic_count}.dat"
            if official_name is not None
            else None
        )
    else:
        counts_key_south = (lst_count, mst_count, sst_count, sct_count)
        official_name = OFFICIAL_PARANAL_COUNTS.get(counts_key_south)
        expected_trigger = (
            f"array_trigger_prod6_paranal_{lst_count}_{mst_count}_{sst_count}_{sct_count}.dat"
            if official_name is not None
            else None
        )

    is_official = official_name is not None and not is_custom_selection
    requires_custom_cfg = not is_official

    return ResolvedArray(
        site_key=site_key,
        telescopes=ordered,
        lst_count=lst_count,
        mst_count=mst_count,
        sst_count=sst_count,
        sct_count=sct_count,
        magic_count=magic_count,
        telescope_count=telescope_count,
        array_tag=_build_array_tag(
            lst_count, mst_count, sst_count, sct_count, magic_count, is_custom=is_custom_selection
        ),
        is_official_prod6_array=is_official,
        official_layout_name=official_name,
        expected_trigger_file=expected_trigger,
        requires_custom_simtel_cfg=requires_custom_cfg,
    )
