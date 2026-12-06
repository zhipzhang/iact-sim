"""Primary particle presets matching CTA Prod6 CORSIKA and sim_telarray conventions."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PrimaryPreset:
    """CORSIKA & sim_telarray defaults for a primary particle species."""

    canonical_name: str
    corsika_particle_id: int
    is_diffuse_by_default: bool
    default_simtel_power_law_index: float
    default_emin_tev: float
    default_emax_tev: float
    default_nshow: int
    default_viewcone_deg: float
    default_cscat_m: float
    default_nscat: int


PRIMARY_PRESETS: dict[str, PrimaryPreset] = {
    "gamma": PrimaryPreset(
        canonical_name="gamma",
        corsika_particle_id=1,
        is_diffuse_by_default=False,
        default_simtel_power_law_index=2.50,
        default_emin_tev=0.003,
        default_emax_tev=330.0,
        default_nshow=10000,
        default_viewcone_deg=0.0,
        default_cscat_m=1400.0,
        default_nscat=10,
    ),
    "gamma-diffuse": PrimaryPreset(
        canonical_name="gamma-diffuse",
        corsika_particle_id=1,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.50,
        default_emin_tev=0.003,
        default_emax_tev=330.0,
        default_nshow=10000,
        default_viewcone_deg=10.0,
        default_cscat_m=1900.0,
        default_nscat=20,
    ),
    "electron": PrimaryPreset(
        canonical_name="electron",
        corsika_particle_id=3,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=3.30,
        default_emin_tev=0.003,
        default_emax_tev=330.0,
        default_nshow=10000,
        default_viewcone_deg=10.0,
        default_cscat_m=1900.0,
        default_nscat=20,
    ),
    "proton": PrimaryPreset(
        canonical_name="proton",
        corsika_particle_id=14,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.68,
        default_emin_tev=0.008,
        default_emax_tev=600.0,
        default_nshow=25000,
        default_viewcone_deg=10.0,
        default_cscat_m=1900.0,
        default_nscat=20,
    ),
    "helium": PrimaryPreset(
        canonical_name="helium",
        corsika_particle_id=402,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.68,
        default_emin_tev=0.010,
        default_emax_tev=1200.0,
        default_nshow=15000,
        default_viewcone_deg=10.0,
        default_cscat_m=1900.0,
        default_nscat=20,
    ),
    "nitrogen": PrimaryPreset(
        canonical_name="nitrogen",
        corsika_particle_id=1407,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.68,
        default_emin_tev=0.040,
        default_emax_tev=4000.0,
        default_nshow=3000,
        default_viewcone_deg=10.0,
        default_cscat_m=1900.0,
        default_nscat=20,
    ),
    "silicon": PrimaryPreset(
        canonical_name="silicon",
        corsika_particle_id=2814,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.68,
        default_emin_tev=0.050,
        default_emax_tev=5000.0,
        default_nshow=2500,
        default_viewcone_deg=10.0,
        default_cscat_m=1900.0,
        default_nscat=20,
    ),
    "iron": PrimaryPreset(
        canonical_name="iron",
        corsika_particle_id=5626,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.68,
        default_emin_tev=0.060,
        default_emax_tev=6000.0,
        default_nshow=2000,
        default_viewcone_deg=10.0,
        default_cscat_m=1900.0,
        default_nscat=20,
    ),
    "muon": PrimaryPreset(
        canonical_name="muon",
        corsika_particle_id=6,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.68,
        default_emin_tev=0.005,
        default_emax_tev=1.0,
        default_nshow=5000,
        default_viewcone_deg=10.0,
        default_cscat_m=300.0,
        default_nscat=10,
    ),
    "muon+": PrimaryPreset(
        canonical_name="muon+",
        corsika_particle_id=5,
        is_diffuse_by_default=True,
        default_simtel_power_law_index=2.68,
        default_emin_tev=0.005,
        default_emax_tev=1.0,
        default_nshow=5000,
        default_viewcone_deg=10.0,
        default_cscat_m=300.0,
        default_nscat=10,
    ),
}

_PRIMARY_ALIASES: dict[str, str] = {
    "gamma": "gamma",
    "g": "gamma",
    "gamma-diffuse": "gamma-diffuse",
    "gamma_diffuse": "gamma-diffuse",
    "diffuse": "gamma-diffuse",
    "electron": "electron",
    "e": "electron",
    "proton": "proton",
    "p": "proton",
    "helium": "helium",
    "he": "helium",
    "nitrogen": "nitrogen",
    "n": "nitrogen",
    "silicon": "silicon",
    "si": "silicon",
    "iron": "iron",
    "fe": "iron",
    "muon": "muon",
    "mu": "muon",
    "muon-": "muon",
    "mu-": "muon",
    "muon+": "muon+",
    "mu+": "muon+",
}


def get_primary_preset(primary_name: str) -> PrimaryPreset:
    """Resolve a primary particle name or alias to its :class:`PrimaryPreset`."""
    canonical = _PRIMARY_ALIASES.get(primary_name.strip().lower())
    if canonical is None:
        supported = ", ".join(sorted(PRIMARY_PRESETS))
        raise ValueError(f"Unknown primary particle {primary_name!r}; expected one of: {supported}")
    return PRIMARY_PRESETS[canonical]
