"""Numeric full-style LAMMPS data with explicit bonded styles. Never run input scripts."""

import math
import re

import numpy as np
from ase.cell import Cell
from ase.data import atomic_masses, atomic_numbers
from ase.geometry import find_mic

from porous.core.artifacts import crystal
from porous.modules.catalog import workspace_file
from porous.modules.engines import require

from . import topology

TERMS = {
    "Bond": ("harmonic", 2),
    "Angle": ("harmonic", 2),
    "Dihedral": ("opls", 4),
    "Improper": ("harmonic", 2),
}


def parse(raw):
    sizes = {"Masses": 1, "Pair Coeffs": 2, "Atoms": 6}
    for i, (key, (_, n)) in enumerate(TERMS.items()):
        sizes[key + " Coeffs"] = n
        sizes[key + "s"] = min(5, i + 3)
    section = None
    fields, tables = {}, {}
    for line in raw.splitlines()[1:]:
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        if line in sizes:
            require(line not in tables, "Repeated table.")
            section = line
            tables[section] = {}
            continue
        if section is None:
            match = re.fullmatch(
                r"([0-9]+)\s+((?:atom|bond|angle|dihedral|improper)(?:s| types))", line
            )
            if match:
                require(match[2] not in fields, "Duplicate count.")
                fields[match[2]] = int(match[1])
                continue
            parts = line.split()
            key = parts[-1]
            require(key in ("xhi", "yhi", "zhi", "yz"), "Unsupported data header: " + line[:50])
            suffix = "xy xz yz" if key == "yz" else key[0] + "lo " + key
            require(
                key not in fields and " ".join(parts[3 if key == "yz" else 2 :]) == suffix,
                "Unexpected box header.",
            )
            fields[key] = list(map(float, parts[: 3 if key == "yz" else 2]))
            continue
        idx, *values = line.split()
        require(
            len(values) == sizes[section] and int(idx) not in tables[section],
            "Bad " + section + " row.",
        )
        ints = (
            2
            if section == "Atoms"
            else len(values)
            if section.endswith("s") and section != "Masses" and not section.endswith("Coeffs")
            else 0
        )
        row = [int(v) if i < ints else float(v) for i, v in enumerate(values)]
        require(all(math.isfinite(v) for v in row), "Non-finite input.")
        tables[section][int(idx)] = row
    for key, table in tables.items():
        require(sorted(table) == list(range(1, len(table) + 1)), "Contiguous IDs required: " + key)
    return fields, tables


def import_model(app, a):
    raw = workspace_file(app, a["file"]).read_text()
    h, t = parse(raw)
    s = crystal(app, a["structure_model_id"])
    require(len(s) * np.prod(a["cells"]) <= 100000, "Supercell too large.")
    s.make_supercell(a["cells"])
    host = len(s)
    lo, hi = np.array([h[k + "hi"] for k in "xyz"]).T
    cell = np.diag(hi - lo)
    cell[1, 0], cell[2, 0], cell[2, 1] = h.get("yz", [0, 0, 0])
    require(
        np.allclose(cell, Cell(s.lattice.matrix).standard_form()[0], atol=1e-4),
        "Box must match the registered restricted triclinic cell.",
    )
    masses = {i: r[0] for i, r in t["Masses"].items()}
    require(
        len(masses) == h["atom types"]
        and masses.keys() == t["Pair Coeffs"].keys()
        and all(m > 0 for m in masses.values())
        and all(e >= 0 and sig > 0 for e, sig in t["Pair Coeffs"].values()),
        "Incomplete LJ coefficients or masses.",
    )
    require(h["atoms"] == len(t["Atoms"]) <= 100000, "Invalid atom count.")
    atoms = [t["Atoms"][i + 1] for i in range(h["atoms"])]
    require(
        len(atoms) == len(t["Atoms"])
        and sum(r[0] == 0 for r in atoms) == host
        and all(not r[0] for r in atoms[:host]),
        "Host first with molecule ID 0.",
    )
    delta = np.array([r[3:] for r in atoms[:host]]) - lo - s.frac_coords @ cell
    require(
        max(find_mic(delta, cell)[1]) < 0.01
        and all(
            abs(masses[r[1]] - atomic_masses[atomic_numbers[site.specie.symbol]]) < 0.2
            for r, site in zip(atoms, s)
        ),
        "Host order, positions or masses differ from registered model.",
    )
    for key, (style, n) in TERMS.items():
        rows = t.get(key + "s", {})
        coeffs = t.get(key + " Coeffs", {})
        if key == "Bond":
            require(
                all(k > 0 and d > 0 for k, d in coeffs.values()),
                "Invalid harmonic bond parameters.",
            )
        if key in ("Angle", "Improper"):
            require(
                all(k >= 0 and 0 <= angle <= 180 for k, angle in coeffs.values()),
                "Invalid angle parameters.",
            )
        require(
            len(rows) == h.get(key.lower() + "s", 0)
            and len(coeffs) == h.get(key.lower() + " types", 0)
            and bool(rows) == bool(coeffs)
            and (not rows or a["styles"].get(key.lower()) == style)
            and all(r[0] in coeffs and all(1 <= i <= host for i in r[1:]) for r in rows.values()),
            "Missing or incompatible " + key + " topology.",
        )
    topology.check(cell, atoms, masses, a["cutoff"], a["rigid"], list(t.get("Bonds", {}).values()))
    require(all(key.title() + "s" in t for key in a["styles"]), "Unused bonded style.")
    # Rebuild tables using only parsed numbers. Drop comments and the original title.
    header = ["Imported model", ""] + [f"{v} {k}" for k, v in h.items() if isinstance(v, int)]
    header += [f"{lo[i]} {hi[i]} {c}lo {c}hi" for i, c in enumerate("xyz")]
    header += [f"{cell[1, 0]} {cell[2, 0]} {cell[2, 1]} xy xz yz"]
    for key, rows in t.items():
        header += ["", key, ""] + [str(i) + " " + " ".join(map(str, r)) for i, r in rows.items()]
    return topology.store(
        app,
        a,
        "\n".join(header) + "\n",
        host,
        cell,
        [str(r[1]) for r in atoms[host:]],
        "registered site order",
        a["styles"],
        any(r[2] for r in atoms),
    )
