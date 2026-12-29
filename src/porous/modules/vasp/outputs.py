"""Inspect electronic and ionic convergence independently. No POTCAR lookup."""

import re

from porous.modules.catalog import workspace_file
from porous.modules.engines import require
from porous.modules.util.common import digest

from ..analysis.charge_difference import geometry


def inspect(app, a, task):
    from pymatgen.io.vasp.outputs import Vasprun

    path = workspace_file(app, a["file"], 512)
    relax = task == "relaxation"
    require(path.suffix not in (".gz", ".xz", ".bz2"), "Provide uncompressed output.")
    if a["format"] == "outcar":
        raw = path.read_text()
        nsw = int(re.findall(r"\bNSW\s*=\s*(\d+)", raw)[-1])
        require((nsw > 0) == relax, "Wrong task for NSW.")
        last = re.split(r"Iteration\s+\d+\(", raw)[-1]
        done = "General timing and accounting" in last
        return dict(
            electronic=done and "aborting loop because EDIFF is reached" in last,
            ionic=done and "reached required accuracy" in last if relax else None,
            toten_ev=float(re.findall(r"free\s+energy\s+TOTEN\s*=\s*([-+.0-9Ee]+)", raw)[-1]),
            sigma0_ev=float(re.findall(r"energy\(sigma->0\)\s*=\s*([-+.0-9Ee]+)", raw)[-1]),
            complete=done,
            source_sha256=digest(path.read_bytes()),
            limits="Convergence and energy inspection only. Use vasprun.xml for automatic comparisons.",
        )
    v = Vasprun(str(path), parse_potcar_file=False, parse_dos=False, parse_eigen=False)
    p = v.parameters
    require(
        (p["NSW"] > 0) == relax and p["IBRION"] != 0, "Task mismatch or molecular dynamics output."
    )
    last = v.ionic_steps[-1]
    r = dict(
        electronic=bool(v.converged_electronic),
        ionic=bool(v.converged_ionic) if relax else None,
        toten_ev=float(last["e_fr_energy"]),
        sigma0_ev=float(v.final_energy),
        source_sha256=digest(path.read_bytes()),
        geometry=geometry(v.final_structure),
    )
    if not relax and a.get("role"):
        require(
            not any(p.get(k) for k in ("LSORBIT", "LNONCOLLINEAR", "LHFCALC", "LDAU"))
            and p.get("ICHARG", 0) < 10
            and a.get("neutral_confirmed"),
            "Only neutral self-consistent collinear calculations. Verify NELECT.",
        )
        require(
            len(v.potcar_symbols) == len(set(r["geometry"]["elements"])),
            "One PAW dataset per element required.",
        )
        potentials = {x.split()[1].split("_")[0]: x for x in v.potcar_symbols}
        require(set(potentials) == set(r["geometry"]["elements"]), "Missing PAW labels.")
        method = {
            k: p.get(k, v.incar.get(k))
            for k in "GGA METAGGA IVDW LUSE_VDW ENCUT ISPIN ISMEAR SIGMA LASPH PREC LREAL EDIFF".split()
        }
        record = dict(
            kind="vasp_static",
            converged=r["electronic"],
            role=a["role"],
            method=method,
            potentials=potentials,
            mesh=dict(grid=v.kpoints.kpts, style=str(v.kpoints.style), shift=v.kpoints.kpts_shift),
            **r,
            **r["geometry"],
        )
        r["energy_uri"] = app.save(record)
    return r
