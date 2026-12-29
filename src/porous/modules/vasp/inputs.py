"""Produce PBE input artifacts only. POTCAR is never read or distributed."""

from pymatgen.io.vasp.inputs import Incar, Kpoints, Poscar

from porous.core.artifacts import crystal
from porous.modules.engines import require


def prepare(app, a, task):
    s = crystal(app, a["structure_model_id"])
    order = sorted(range(len(s)), key=lambda i: s[i].specie.Z)
    from pymatgen.core import Structure

    s = Structure.from_sites([s[i] for i in order])
    pos = Poscar(s)
    require(
        set(pos.site_symbols) == a["potentials"].keys(),
        "Provide a local PAW identifier per element.",
    )
    incar = dict(
        GGA="PE",
        ENCUT=a["encut_ev"],
        EDIFF=a["ediff_ev"],
        ISPIN=a["spin"],
        ISMEAR=0,
        SIGMA=a["sigma_ev"],
        IVDW=a["ivdw"],
        PREC="Accurate",
        LASPH=True,
        NSW=0,
        IBRION=-1,
        LCHARG=True,
    )
    if a["spin"] == 2:
        require(len(a.get("magmom", [])) == len(s), "One starting moment per registered site.")
        incar["MAGMOM"] = [a["magmom"][i] for i in order]
    else:
        require("magmom" not in a, "MAGMOM requires spin 2.")
    if task == "relaxation":
        incar.update(NSW=a["nsw"], ISIF=a["isif"], EDIFFG=-a["force_ev_A"], IBRION=2)
    elif task == "dos":
        incar.update(LORBIT=11, NEDOS=a["nedos"])
    elif task == "charge_density":
        incar.update(LAECHG=True)
        incar.update(dict(zip(("NGXF", "NGYF", "NGZF"), a["grid"])))
    mesh = str(Kpoints.gamma_automatic(tuple(a["mesh"])))
    deps = []
    if task == "band":
        require(len(a["path"]) % 2 == 0, "Specify pairs of reciprocal endpoints.")
        incar.update(ICHARG=11, LCHARG=False)
        deps.append("Converged SCF CHGCAR for identical structure, mesh reference and settings.")
        mesh = "Band path\n" + str(a["points"]) + "\nLine-mode\nReciprocal\n"
        for i, point in enumerate(a["path"]):
            mesh += " ".join(map(str, point)) + ("\n\n" if i % 2 else "\n")
    manifest = [dict(element=k, identifier=a["potentials"][k]) for k in pos.site_symbols]
    files = dict(INCAR=str(Incar(incar)), POSCAR=pos.get_str(), KPOINTS=mesh)
    return dict(
        input_uri=app.save(
            dict(
                kind="vasp_input",
                files=files,
                manifest=manifest,
                original_indices=order,
                settings=a,
                task=task,
            )
        ),
        status="external_only",
        potcar_manifest=manifest,
        dependencies=deps,
        limits="Neutral collinear PBE. Review PAW, dispersion, spin, cutoff and k-point convergence.",
    )
