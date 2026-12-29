"""Opt-in contracts for local real-unit LAMMPS simulations."""

from porous.contracts import BOOLEAN, SID, arr, num, obj, text
from porous.core.results import register

from .forcefield import TYPE


def integer(label, high, low=1):
    return num(label, low, high, "integer")


def vector(item, length=3):
    return dict(arr(item), minItems=length, maxItems=length)


def install(app):
    from . import diffusion, dynamics, mechanical, thermal
    from .import_model import import_model
    from .prepare import prepare

    def add(name, desc, fields, callback, optional=(), job=False):
        register(
            app,
            "lammps_" + name,
            desc,
            fields,
            [k for k in fields if k not in optional],
            callback,
            job,
        )

    common = dict(
        structure_model_id=SID,
        cells=vector(integer("supercell repeats", 100)),
        rigid=BOOLEAN,
        source=text("Force field citation, domain and type assignment"),
        cutoff=num("LJ and short-range Coulomb cutoff in angstrom", 1, 50),
    )
    seed = integer("Independent random seed", 899999999)
    guest = obj(
        dict(
            type=text("Neutral guest type"),
            molecules=integer("Per box", 5000),
            seed=seed,
            fractional_positions=arr(vector(num("fraction", -100, 100))),
            mean_absolute_per_box=num("RASPA absolute count for the same guest and box", 0, 5000),
            rounding_confirmed=BOOLEAN,
        ),
        ["type", "molecules", "seed"],
    )
    add(
        "prepare",
        "Build a rigid periodic host from registered sites and reviewed LJ types. Optional single-site guests.",
        dict(
            common,
            types=dict(
                type="object", additionalProperties=TYPE, minProperties=1, maxProperties=512
            ),
            site_types=arr(text("Per original cell, registered site order")),
            guest=guest,
        ),
        prepare,
        ("site_types", "guest"),
    )
    styles = obj(
        {
            k: text("Bonded style", v)
            for k, v in dict(
                bond="harmonic", angle="harmonic", dihedral="opls", improper="harmonic"
            ).items()
        }
    )
    add(
        "import_model",
        "Read numeric full-style data with embedded coefficients. Host molecule 0 first. No scripts.",
        dict(
            common,
            file=text("Workspace data file"),
            styles=styles,
            units=text("Units", "real"),
            special_bonds=text("1-2, 1-3, 1-4 LJ and Coulomb scaling", "0 0 0.5"),
            mixing=text("sigma arithmetic, epsilon geometric", "LB"),
        ),
        import_model,
    )
    base = dict(
        model_uri=text("Reviewed LAMMPS model URI"),
        reviewed=BOOLEAN,
        steps=integer("Maximum iterations or production steps", 1000000),
        timeout_s=integer("Wall seconds", 90),
    )
    pressure = num("Target atm", -1e5, 1e5)
    for task in ("minimize", "relaxation", "dynamics"):
        fields = dict(base)
        if task == "dynamics":
            fields.update(
                temperature_k=num("K", 0.1, 5000),
                ensemble=text("Production", "nve", "nvt", "npt"),
                pressure_atm=pressure,
                step_fs=num("fs", 0.001, 5),
                seed=seed,
                equilibration=integer("Steps", 1000000, 0),
                sample_every=integer("Stride", 100000),
            )
        else:
            fields.update(force_tolerance=num("kcal/mol/angstrom", 1e-12, 1))
            if task == "relaxation":
                fields.update(
                    cell=text("Cell constraint", "fixed", "iso", "aniso", "tri"),
                    pressure_atm=pressure,
                )
        add(
            task,
            "Prepare "
            + task
            + " for review. Confirm via submit_job. Inspect convergence separately.",
            fields,
            lambda app, a, k=task: dynamics.prepare(app, a, k),
            ("pressure_atm",),
            True,
        )
    diffusion.install(add)
    thermal.install(add)
    mechanical.install(add)
