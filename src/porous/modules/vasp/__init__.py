"""VASP file tools. No execution or licensed potential lookup."""

from porous.contracts import BOOLEAN, SID, arr, num, obj, text
from porous.core.results import register

ROLES = ("C", "H", "G", "H_star", "G_star")


def vector(item):
    return dict(arr(item), minItems=3, maxItems=3)


def install(app):
    from ..analysis.charge_difference import difference
    from .adsorption_energy import analyze
    from .electronic import band, dos

    idx = dict(
        arr(num("Host atom index in complex", 0, 10**7, "integer")), uniqueItems=True, minItems=1
    )
    file = text("Uncompressed workspace file")
    common = dict(
        structure_model_id=SID,
        mesh=vector(num("Gamma mesh", 1, 500, "integer")),
        encut_ev=num("Reviewed cutoff eV", 1, 10000),
        ediff_ev=num("Electronic tolerance eV", 1e-14, 0.01),
        spin=dict(type="integer", enum=[1, 2]),
        sigma_ev=num("Gaussian smearing eV", 0.0001, 1),
        ivdw=dict(type="integer", enum=[0, 11, 12]),
        potentials=dict(
            type="object", additionalProperties=text("Local PAW label, never POTCAR data")
        ),
    )
    extras = dict(
        relaxation=dict(
            isif=dict(type="integer", enum=[2, 3]),
            nsw=num("Ionic steps", 1, 10000, "integer"),
            force_ev_A=num("Force threshold", 1e-8, 1),
        ),
        static={},
        dos=dict(nedos=num("DOS points", 10, 100000, "integer")),
        band=dict(
            path=dict(arr(vector(num("Reciprocal coordinate", -10, 10))), minItems=2, maxItems=200),
            points=num("Points per segment", 2, 1000, "integer"),
        ),
        charge_density=dict(grid=vector(num("Common FFT grid", 1, 4096, "integer"))),
    )
    inspect = dict(file=file, format=text("Output format", "outcar", "xml"))
    readers = dict(
        relaxation=inspect,
        static=inspect,
        dos=dict(file=file, static_confirmed=BOOLEAN),
        band=dict(
            file=file,
            sampling=text("Sampling", "path", "mesh"),
            static_confirmed=BOOLEAN,
            fermi_ev=num("SCF Fermi energy eV", -1e5, 1e5),
            sampling_source=text("KPOINTS provenance"),
        ),
        charge_density=dict(
            complex=file,
            host=file,
            gas=file,
            host_indices=idx,
            electrons=vector(num("NELECT for C H* G*", 0, 1e8)),
            static_confirmed=BOOLEAN,
        ),
    )
    for task in extras:

        def handle(app, a, k=task):
            from porous.modules.util.common import check

            from .inputs import prepare
            from .outputs import inspect

            params = {key: value for key, value in a.items() if key != "action"}
            if a["action"] == "prepare":
                fields = {**common, **extras[k]}
                check(obj(dict(fields, magmom=arr(num("Site moment", -50, 50))), fields), params)
                return prepare(app, params, k)
            fields = readers[k]
            optional = (
                dict(role=text("Energy role", *ROLES), neutral_confirmed=BOOLEAN)
                if k == "static"
                else (
                    dict(full_occupation=dict(type="integer", enum=[1, 2])) if k == "band" else {}
                )
            )
            check(obj(dict(fields, **optional), fields), params)
            if k in ("static", "relaxation"):
                return inspect(app, params, k)
            return dict(dos=dos, band=band, charge_density=difference)[k](app, params)

        fields = dict(
            common,
            **extras[task],
            **readers[task],
            magmom=arr(num("Site moment", -50, 50)),
            action=text("Mode", "prepare", "read"),
        )
        if task == "static":
            fields.update(role=text("Energy role", *ROLES), neutral_confirmed=BOOLEAN)
        if task == "band":
            fields["full_occupation"] = dict(
                type="integer",
                enum=[1, 2],
                description="Set 1 for historical normalized non-spin EIGENVAL, otherwise 2 for non-spin and 1 per spin",
            )
        desc = (
            "Prepare external "
            + task
            + " inputs or read local output. No submission. Prepare requires "
            + ", ".join([*common, *extras[task]])
            + ". Read requires "
            + ", ".join(readers[task])
            + "."
        )
        register(app, "vasp_" + task, desc, fields, ["action"], handle)
    fields = dict(
        energies=obj({r: text("Verified static energy URI") for r in ROLES}, ["C"]),
        guests=num("Number of guests represented by G", 1, 100000, "integer"),
        field=text("Common energy definition", "toten_ev", "sigma0_ev"),
        host_indices=idx,
        vacuum_reason=text("Justify an independent vacuum box for relaxed G"),
    )
    register(
        app,
        "vasp_adsorption_energy",
        "Compare C-H-G and C-H_star-G_star per guest. Frozen references require host_indices.",
        fields,
        ["energies", "guests", "field"],
        analyze,
    )
