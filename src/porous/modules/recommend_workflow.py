"""Read-only entry point. No calls to preparation, validation or job dispatch."""

from porous.contracts import BOOLEAN, SID, arr, num, text


def fields(params):
    def strings(desc):
        return dict(arr(dict(text(desc), maxLength=48)), maxItems=8, minItems=1)

    return dict(
        goal=text(
            "Research objective. Unspecified adsorption preference -> separation. Mixed equilibrium -> equilibrium_selectivity. Working capacity -> working_capacity with capacity endpoints. Infinite dilution -> affinity. Static pore aperture, largest cavity and channels -> pore_geometry. Area and volume plus histogram -> pore_profile.",
            "separation",
            "adsorption",
            "working_capacity",
            "equilibrium_selectivity",
            "affinity",
            "heat",
            "self_diffusion",
            "pore_geometry",
            "surface_volume",
            "pore_distribution",
            "pore_profile",
            "diffraction",
            "framework_charges",
            "helium_void",
            "process",
        ),
        structure_model_id=dict(SID, maxLength=80),
        gases=strings("Guest name, e.g. CO2 or CH4"),
        fractions=dict(
            arr(num("Gas mole fraction in gases order", 1e-12, 1)), maxItems=8, minItems=1
        ),
        direction=dict(strings("Selectivity numerator then denominator"), minItems=2, maxItems=2),
        temperature_k=num("K", 1e-6, 10000),
        model=text(
            "Only set for an explicitly requested force field. Omit for a material name alone",
            "IRMOF-1",
            "Cu-BTC",
        ),
        method=dict(text("Explicit method constraint e.g. eqeq, mixture"), maxLength=48),
        site_gaps=dict(
            BOOLEAN, description="Only if atom site information is explicitly incomplete."
        ),
        uncertain_defects=dict(
            BOOLEAN,
            description="Only if framework defects or compensation are explicitly uncertain. Independent of site_gaps.",
        ),
        neutral_framework_confirmed=dict(
            BOOLEAN, description="Explicit neutral framework confirmation."
        ),
        probe_radius_angstrom=num("Spherical radius in Å", 1e-6, 100),
        bin_width_angstrom=num("Histogram width in Å", 1e-6, 100),
        wavelength_angstrom=num("Wavelength Å", 0.01, 100),
        two_theta_range=dict(arr(num("Degrees", 0, 180)), minItems=2, maxItems=2),
        delta_k=num("Symmetric temperature offset K", 0.001, 1000),
        step_ps=num("MD timestep in ps", 1e-9, 1),
        equilibration=num("MD equilibration steps", 1, 10000000, "integer"),
        sample_every=num("MSD sampling stride", 1, 100000, "integer"),
        replicas=num("MD replicas", 1, 10, "integer"),
        molecules=num("Fixed molecules per box", 1, 100000, "integer"),
        fit_ps=dict(arr(num("Fit window ps", 0, 1e9)), minItems=2, maxItems=2),
        known_result_id=dict(
            text("Previous He cache reference, subject to compatibility"), maxLength=80
        ),
        **{
            k: params[k]
            for k in (
                "pressures",
                "capacity",
                "mode",
                "loading_kind",
                "engine",
                "charge_scheme",
                "cutoff_angstrom",
                "seed",
                "cycles",
                "initialization_cycles",
                "timeout_s",
                "helium",
            )
        },
    )


def recommend(app, args):
    from porous.workflows.recommendation import route

    return route(app, args)
