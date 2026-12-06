"""Built-in Prod6 site, array, and primary particle presets."""

from .arrays import (
    OFFICIAL_LAPALMA_COUNTS,
    OFFICIAL_PARANAL_COUNTS,
    ResolvedArray,
    TelescopePosition,
    resolve_array_telescopes,
)
from .primaries import PRIMARY_PRESETS, PrimaryPreset, get_primary_preset
from .sites import (
    SITE_PRESETS,
    AtmosphericProfileSpec,
    SitePreset,
    compute_corsika_azimuth_deg,
    compute_geomagnetic_parameters,
    get_site_preset,
)

__all__ = [
    "AtmosphericProfileSpec",
    "OFFICIAL_LAPALMA_COUNTS",
    "OFFICIAL_PARANAL_COUNTS",
    "PRIMARY_PRESETS",
    "PrimaryPreset",
    "ResolvedArray",
    "SITE_PRESETS",
    "SitePreset",
    "TelescopePosition",
    "compute_corsika_azimuth_deg",
    "compute_geomagnetic_parameters",
    "get_primary_preset",
    "get_site_preset",
    "resolve_array_telescopes",
]
