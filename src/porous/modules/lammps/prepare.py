"""Generate a restricted triclinic data file from a registered periodic crystal."""

import numpy as np
from ase.cell import Cell

from porous.core.artifacts import crystal
from porous.modules.engines import require

from . import topology
from .forcefield import parameters
from .packing import pack


def prepare(app, a):
    s = crystal(app, a["structure_model_id"])
    require(a["rigid"], "Use a validated bonded data file for flexible hosts.")
    require(len(s) * np.prod(a["cells"]) <= 100000, "Supercell too large.")
    keys = parameters(s, a)
    s.add_site_property("type_key", keys)
    s.add_site_property("origin_index", list(range(len(s))))
    s.make_supercell(a["cells"])
    keys = s.site_properties["type_key"]
    guest = pack(s, a, keys)
    cell, _ = Cell(s.lattice.matrix).standard_form()
    cell = np.asarray(cell)
    types = a["types"]
    ids = {name: i for i, name in enumerate(types, 1)}
    masses = {ids[name]: t["mass"] for name, t in types.items()}
    names = keys + [a["guest"]["type"]] * len(guest) if guest else keys
    coords = np.asarray(list(s.frac_coords) + guest) % 1 @ cell
    atoms = [
        [max(0, i - len(s) + 1), ids[k], types[k]["charge"], *x.tolist()]
        for i, (k, x) in enumerate(zip(names, coords))
    ]
    topology.check(cell, atoms, masses, a["cutoff"], True, [])
    rows = ["Periodic host", "", f"{len(atoms)} atoms", f"{len(ids)} atom types", ""]
    rows += [f"0 {cell[i, i]} {c}lo {c}hi" for i, c in enumerate("xyz")]
    rows += [f"{cell[1, 0]} {cell[2, 0]} {cell[2, 1]} xy xz yz", "", "Masses", ""]
    rows += [f"{i} {mass}" for i, mass in masses.items()]
    rows += ["", "Pair Coeffs", ""] + [
        f"{ids[k]} {v['epsilon']} {v['sigma']}" for k, v in types.items()
    ]
    rows += ["", "Atoms # full", ""] + [
        str(i) + " " + " ".join(map(str, row)) for i, row in enumerate(atoms, 1)
    ]
    mapping = [
        dict(id=i + 1, site=site.properties["origin_index"], label=site.label, type=keys[i])
        for i, site in enumerate(s)
    ]
    return topology.store(
        app,
        a,
        "\n".join(rows) + "\n",
        len(s),
        cell,
        names[len(s) :],
        mapping,
        {},
        any(r[2] for r in atoms),
    )
