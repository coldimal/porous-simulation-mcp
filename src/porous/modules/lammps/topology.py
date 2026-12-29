"""Check periodic box widths, charge and connectivity before storing a model."""

import numpy as np

from porous.modules.engines import require


def check(cell, atoms, masses, cutoff, rigid, bonds):
    from ase.geometry import find_mic

    require(len(atoms) <= 100000 and np.linalg.det(cell) > 0, "Invalid simulation cell.")
    require(
        min(1 / np.linalg.norm(np.linalg.inv(cell), axis=0)) >= 2 * cutoff,
        "Replicate cell to at least twice the cutoff in each perpendicular width.",
    )
    require(abs(sum(row[2] for row in atoms)) < 1.0e-5, "Non-neutral simulation box.")
    require(
        all(row[1] in masses and row[0] >= 0 for row in atoms), "Invalid atom type or molecule."
    )
    guests = [r[0] for r in atoms if r[0] > 0]
    require(len(guests) == len(set(guests)), "Only single-site guest molecules are supported.")
    if not rigid:
        require(
            bonds
            and {i for row in bonds for i in row[1:]}
            == {i for i, r in enumerate(atoms, 1) if not r[0]},
            "Every flexible framework atom must be bonded. No host-guest bonds.",
        )
    from ase.neighborlist import primitive_neighbor_list

    xyz = np.array([row[3:6] for row in atoms])
    require(
        not len(primitive_neighbor_list("i", [True] * 3, cell, xyz, 0.3)),
        "Overlapping periodic sites.",
    )
    for _, i, j in bonds:
        require(i != j and find_mic(xyz[i - 1] - xyz[j - 1], cell)[1] < 5, "Invalid periodic bond.")


def store(app, a, data, host, cell, species, mapping, styles, charges):
    model = dict(
        kind="lammps_model",
        structure_model_id=a["structure_model_id"],
        source=a["source"],
        data=data,
        host_atoms=host,
        cell=np.asarray(cell).tolist(),
        species=species,
        mapping=mapping,
        styles=styles,
        coulomb=charges,
        rigid=a["rigid"],
        cutoff=a["cutoff"],
        units="real",
        cells=a.get("cells", [1, 1, 1]),
    )
    return dict(
        model_uri=app.save(model),
        host_atoms=host,
        guest_count=len(species),
        rigid=a["rigid"],
        source=a["source"],
        units="real",
        mixing="Lorentz-Berthelot",
        status="review_required",
        limits="Check force field applicability and equilibration.",
    )
