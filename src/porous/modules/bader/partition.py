"""Hash reviewed input files, recheck private copies and build an all-electron reference."""

import shutil

import numpy as np

from porous.core.artifacts import crystal
from porous.core.jobs import plan_job
from porous.modules.catalog import workspace_file
from porous.modules.engines import require
from porous.modules.util.common import digest

from .analysis import parse, verify


def prepare(app, a):
    from ..analysis.charge_difference import load

    require(
        a["static_confirmed"]
        and set(a) & {"aeccar0", "aeccar2", "reference"} in ({"reference"}, {"aeccar0", "aeccar2"}),
        "Supply one static reference or both AECCAR files.",
    )
    s = crystal(app, a["structure_model_id"])
    paths = {}
    for key in ("chgcar", "reference", "aeccar0", "aeccar2"):
        if key not in a:
            continue
        path = workspace_file(app, a[key], 512)
        sha = digest(path.read_bytes())
        d = load(app, a[key])
        require(
            np.allclose(s.lattice.matrix, d.structure.lattice.matrix, rtol=0, atol=1e-5),
            "Density lattice mismatch.",
        )
        verify(s, d.structure.cart_coords)
        require(
            [x.specie.symbol for x in s] == [x.specie.symbol for x in d.structure],
            "Density atom order mismatch.",
        )
        if key == "chgcar":
            dim = d.dim
            require(abs(np.mean(d.data["total"]) - a["electrons"]) < 0.001, "NELECT mismatch.")
        require(dim == d.dim and np.isfinite(d.data["total"]).all(), "Reference grid mismatch.")
        paths[key] = [a[key], sha]
    return plan_job(
        app,
        "bader_partition",
        dict(a, timeout_s=90),
        dict(paths=paths, args=a),
        ["Valence integration with supplied frozen reference. Check grid convergence."],
    )


def materialize(app, folder, bundle):
    from pymatgen.io.vasp.outputs import Chgcar

    for key, (name, sha) in bundle["paths"].items():
        path = workspace_file(app, name, 512)
        dest = folder / key.upper()
        shutil.copyfile(path, dest)
        require(digest(dest.read_bytes()) == sha, "Density changed after confirmation.")
    if "reference" not in bundle["paths"]:
        d1, d2 = [Chgcar.from_file(str(folder / f"AECCAR{i}")) for i in (0, 2)]
        Chgcar(d1.poscar, {"total": d1.data["total"] + d2.data["total"]}).write_file(
            str(folder / "REFERENCE")
        )
    return ["CHGCAR", "-ref", "REFERENCE"]


def collect(app, folder, bundle):
    raw = (folder / "ACF.dat").read_text()
    r = parse(raw)
    verify(crystal(app, bundle["args"]["structure_model_id"]), r["positions_A"])
    require(abs(r["total_e"] - bundle["args"]["electrons"]) < 0.01, "Check electron conservation.")
    return dict(r, acf_uri=app.save(dict(kind="acf", text=raw)))
