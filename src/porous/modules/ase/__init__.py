"""Periodic extxyz and mass-checked LAMMPS geometry conversion."""

import io
import re

import numpy as np
from ase.io import read
from pymatgen.core import Structure


def parse_periodic(path, fmt):
    if fmt == "lammps_data":
        data = path.read_text()
        if "Masses" not in data or not re.search(r"Atoms\s*#\s*(atomic|charge|full)\b", data):
            raise ValueError("LAMMPS data requires Masses and explicit Atoms style (metal units)")
        a = read(io.StringIO(data), format="lammps-data", units="metal")
        from ase.data import atomic_masses

        if np.max(abs(a.get_masses() - atomic_masses[a.numbers])) > 0.15:
            raise ValueError("Masses do not uniquely specify standard atom types")
    else:
        a = read(io.StringIO(path.read_text()), format="extxyz")
        if not a.pbc.all() or a.cell.rank != 3:
            raise ValueError(
                "XYZ needs explicit periodic Lattice and pbc. Supply extended XYZ or CIF."
            )
    return Structure(
        a.cell.array, a.get_chemical_symbols(), a.get_scaled_positions()
    ), "reported" if a.has("initial_charges") else "missing"
