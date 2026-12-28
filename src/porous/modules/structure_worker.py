"""Local process adapter. ASE and pymatgen stay outside the stdio server."""

import io
import json
import re
import sys
import warnings
from pathlib import Path

import numpy as np
from ase import Atoms
from ase.data import covalent_radii
from ase.io import read
from ase.neighborlist import neighbor_list
from pymatgen.core import Structure
from pymatgen.io.cif import CifParser, CifWriter
from scipy.optimize import linear_sum_assignment


def parse(path, fmt):
    if fmt == "cif":
        p = CifParser(str(path), occupancy_tolerance=1.001)
        blocks = p.as_dict()
        if len(blocks) != 1:
            raise ValueError("Provide one structure per CIF")
        block = next(iter(blocks.values()))
        s = p.parse_structures(primitive=False, on_error="raise")[0]
        charges = block.get("_atom_site_charge", [])
        if (
            charges
            and all(str(v) not in (".", "?", "") for v in charges)
            and len(charges) == len(block.get("_atom_site_fract_x", []))
        ):
            state = "reported"
        else:
            state = "partial" if charges else "missing"
        return s, state
    if fmt == "poscar":
        from pymatgen.io.vasp.inputs import Poscar

        return Poscar.from_str(path.read_text()).structure, "missing"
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


def describe(s, state):
    if len(s) > 20000 or abs(s.volume) < 1e-5:
        raise ValueError("Invalid cell or structure size")
    cell = dict(
        zip(
            ("a_angstrom", "b_angstrom", "c_angstrom", "alpha_deg", "beta_deg", "gamma_deg"),
            s.lattice.parameters,
        )
    )
    return dict(
        cell=cell,
        composition=s.composition.get_el_amt_dict(),
        density_g_cm3=float(s.density),
        atom_count=len(s),
        charge_state="none" if state == "missing" else "unknown",
    )


def graph(s):
    z = np.array([max(site.species, key=site.species.get).Z for site in s])
    a = Atoms(numbers=z, cell=s.lattice.matrix, scaled_positions=s.frac_coords, pbc=True)
    search = 1.22 * covalent_radii[z]
    i, j, shift, dist = neighbor_list("ijSd", a, search)
    adj = [[] for _ in s]
    close = []
    for u, v, k, d in zip(i, j, shift, dist):
        if d < 0.58 * (covalent_radii[z[u]] + covalent_radii[z[v]]) and u <= v:
            close.append([int(u), int(v), round(float(d), 5)])
        adj[u].append((int(v), k))
    return z, adj, close


def components(adj, cut=None):
    seen = set()
    parts = []
    for u in range(len(adj)):
        if u in seen:
            continue
        offsets = {u: np.zeros(3, dtype=int)}
        stack = [u]
        cycles = []
        while stack:
            a = stack.pop()
            for b, k in adj[a]:
                if cut and cut(a, b):
                    continue
                delta = offsets[a] + k
                if b in offsets:
                    if np.any(delta != offsets[b]):
                        cycles.append(delta - offsets[b])
                else:
                    offsets[b] = delta
                    stack.append(b)
        seen.update(offsets)
        parts.append((offsets, int(np.linalg.matrix_rank(cycles)) if cycles else 0))
    return parts


def inspect(s, state):
    z, adj, close = graph(s)
    parts = components(adj)
    guests = [sorted(g) for g, d in parts if d == 0]
    dim = max(d for g, d in parts)
    issues = []

    def add(key, level, hint, sites=None):
        affected = (
            ["electrostatic_calculations"]
            if key.startswith("CHARGE_")
            else (
                ["pore_geometry", "pore_surface_volume", "pore_size_distribution"]
                if key == "FINITE_COMPONENT"
                else ["identification", "geometry", "pxrd"]
            )
        )
        issues.append(
            dict(code=key, severity=level, hint=hint, sites=sites or [], affects=affected)
        )

    if close:
        add("SHORT_CONTACT", "error", "Check site overlap before analysis", close)
    if not s.is_ordered:
        add(
            "DISORDER",
            "error",
            "Explicitly choose occupancies before computing",
            [i for i, t in enumerate(s) if not t.is_ordered],
        )
    if guests:
        add(
            "FINITE_COMPONENT",
            "warning",
            "May be guests or counterions. Verify before removal.",
            guests,
        )
    if dim == 0:
        add("NO_PERIODIC_FRAMEWORK", "error", "Verify cell, bonds and atom types.")
    if state != "reported":
        add(
            "CHARGE_" + state.upper(),
            "info",
            "No complete explicit charge list. Do not infer charges.",
        )
    return dict(
        formula=s.composition.formula,
        **describe(s, state),
        charge_coverage=state,
        connectivity_dimension=dim,
        component_dimensions=[d for _, d in parts],
        finite_components=guests,
        issues=issues,
        bond_rule="1.22 times sum of ASE covalent radii; diagnostic only",
    )


def curate(s, ops):
    for op in ops:
        ids = op.get("indices", [])
        if len(set(ids)) != len(ids) or any(i >= len(s) for i in ids):
            raise ValueError("Invalid or repeated site index")
        if op["operation"] == "remove_solvent":
            guests = inspect(s, "unknown")["finite_components"]
            subset = [g for g in guests if set(g) <= set(ids)]
            if not ids or set(ids) != {i for g in subset for i in g} or len(ids) == len(s):
                raise ValueError("Provide complete disconnected components, preserving a framework")
            s.remove_sites(ids)
        elif op["operation"] == "resolve_disorder":
            if not ids:
                raise ValueError("Select disordered sites and a species")
            for i in ids:
                if s[i].is_ordered or op.get("species") not in [e.symbol for e in s[i].species]:
                    raise ValueError("Choose an existing occupant of a disordered site")
                s.replace(i, op["species"])
        else:
            if "fractional" not in op:
                raise ValueError("An explicit fractional H position is required")
            s.append("H", op["fractional"], validate_proximity=True)
        if graph(s)[-1]:
            raise ValueError(
                "Operation leaves short contacts; provide a physically consistent repair"
            )
    return s


def honeycomb(z, adj, part):
    # Cleave boronate B-O bonds; parallel B-O contacts count once per periodic fragment.
    pieces = components(adj, lambda u, v: {z[u], z[v]} == {5, 8})
    group = {a: t for t, (g, d) in enumerate(pieces) for a in g}
    vertices = {group[a] for a in part}
    if any(pieces[t][1] for t in vertices):
        return None
    nbr = {u: set() for u in vertices}
    for a in part:
        u = group[a]
        for b, k in adj[a]:
            v = group[b]
            if u != v:
                nbr[u].add((v, tuple(k + pieces[u][0][a] - pieces[v][0][b])))
    nodes = sorted(u for u in vertices if len(nbr[u]) == 3)
    links = [u for u in vertices if len(nbr[u]) == 2]
    if len(nodes) != 2 or len(links) != 3 or len(vertices) != 5:
        return None
    translations = []
    for link in links:
        edges = dict(nbr[link])
        if set(edges) != set(nodes):
            return None
        translations.append(np.subtract(edges[nodes[0]], edges[nodes[1]]))
    cross = np.cross(translations[1] - translations[0], translations[2] - translations[0])
    if np.abs(cross).tolist() != [0, 0, 1]:
        return None
    return dict(
        topology_rcsr="hcb",
        nodes=2,
        ditopic_linkers=3,
        translations=np.array(translations).tolist(),
    )


def cof(s):
    z, adj, _ = graph(s)
    lattice = s.lattice.matrix
    normal = np.cross(lattice[0], lattice[1])
    normal /= np.linalg.norm(normal)
    layers = []
    for g, rank in components(adj):
        if not rank:
            continue
        if rank != 2:
            raise ValueError("Stacking requires 2D periodic layers")
        ids = sorted(g)
        height = (s.frac_coords[ids] + np.array([g[j] for j in ids]))[:, 2]
        if np.ptp(height) > 0.20:
            raise ValueError("Cannot resolve layers parallel to ab")
        layers.append((height.mean() % 1, ids, honeycomb(z, adj, g)))
    if not layers:
        raise ValueError("No periodic layers")
    layers.sort()
    evidence = {
        "topology_evidence": [l[2] for l in layers],
        "stacking": "undetermined",
        "layers": len(layers),
    }
    if all(l[2] for l in layers):
        evidence["topology_rcsr"] = "hcb"
    if len(layers) < 2 or len(s) > 2500:
        evidence["reason"] = "Need two explicit comparable layers within the matching limit"
        return evidence
    pairs = []
    for k, (h, index, _) in enumerate(layers):
        h2, index2, _ = layers[(k + 1) % len(layers)]
        if sorted(z[index]) != sorted(z[index2]):
            evidence["reason"] = "Layer compositions differ"
            return evidence
        dz = (h2 - h) % 1
        dist = dz * np.dot(normal, lattice[2])
        x = s.frac_coords[index, :2]
        y = s.frac_coords[index2, :2]
        c_shift = dz * (lattice[2] - np.dot(normal, lattice[2]) * normal)

        def wrap(d):
            return (d - np.rint(d)) @ lattice[:2]

        d = wrap(y[None, :, :] - x[:, None, :]) + c_shift
        cost = np.linalg.norm(d, axis=-1)
        cost[z[index, None] != z[index2][None, :]] = 1e6
        a, b = linear_sum_assignment(cost)
        offsets = d[a, b]
        avg = offsets.mean(axis=0)
        pairs.append(
            dict(
                spacing_angstrom=float(dist),
                shift_angstrom=avg.tolist(),
                max_mismatch_angstrom=float(np.max(np.linalg.norm(offsets, axis=1))),
            )
        )
    evidence.update(pairs=pairs, tolerance_angstrom=0.08)
    if all(q["max_mismatch_angstrom"] <= 0.08 and q["spacing_angstrom"] > 0.5 for q in pairs):
        evidence["stacking"] = "AA"
    else:
        evidence["reason"] = "No verified registry within AA matching tolerance"
    return evidence


def convert(q, path, s, state):
    """Export one periodic structure and verify it with the registration reader."""
    from ase.io import write
    from scipy.spatial import cKDTree

    source, dest, target = q["format"], q["output_format"], Path(q["target"])
    if not s.is_ordered:
        raise ValueError("Resolve disorder and partial occupancies before conversion.")
    losses = []
    if source == dest:
        target.write_bytes(path.read_bytes())
    else:
        raw = path.read_text(encoding="utf-8-sig")
        if state != "missing" or any(site.species_string != site.specie.symbol for site in s):
            losses.append("charges or oxidation states")
        if source == "lammps_data":
            if re.search(r"(?im)^\s*(Bonds|Angles|Dihedrals|Impropers|Velocities|\w+ Coeffs)\b|Atoms\s*#\s*full", raw):
                losses.append("LAMMPS topology, molecule IDs, velocities or coefficients")
        if source == "poscar" and (re.search(r"(?im)^\s*selective", raw)
                                   or "velocities" in s.site_properties):
            losses.append("constraints or velocities")
        if source == "xyz":
            frames = read(io.StringIO(raw), format="extxyz", index=":")
            if len(frames) != 1:
                raise ValueError("Provide exactly one periodic XYZ frame.")
            if set(frames[0].arrays) - {"numbers", "positions"} or frames[0].calc or frames[0].constraints:
                losses.append("extended XYZ properties")
        if source == "cif" and re.search(r"(?im)^\s*_(geom_bond|atom_site_forcefield|atom_type_oxidation)", raw):
            losses.append("CIF bonding or site metadata")
        if losses and not q["allow_lossy"]:
            raise ValueError("Explicit allow_lossy required to discard " + ", ".join(losses))
        losses.append("Geometry only. Recheck site labels, symmetry, atom types and file metadata.")
        atoms = Atoms([site.specie.symbol for site in s], scaled_positions=s.frac_coords,
                      cell=s.lattice.matrix, pbc=True)
        if dest == "cif":
            clean = Structure(s.lattice, atoms.get_chemical_symbols(), s.frac_coords)
            target.write_text(str(CifWriter(clean, significant_figures=12)))
        elif dest == "poscar":
            write(str(target), atoms, format="vasp", direct=True, sort=True, vasp5=True)
        elif dest == "xyz":
            write(str(target), atoms, format="extxyz")
        else:
            write(str(target), atoms, format="lammps-data", atom_style="atomic", masses=True, units="metal")

    check, _ = parse(target, dest)
    if s.composition.element_composition != check.composition.element_composition:
        raise ValueError("Composition changed on read-back.")
    if not np.allclose(s.lattice.metric_tensor, check.lattice.metric_tensor, rtol=1e-8, atol=1e-6):
        raise ValueError("Cell metric changed on read-back.")
    # Match by element on a fractional torus. POSCAR groups atoms by species.
    worst = 0.0
    for element in s.composition.element_composition.elements:
        before = np.array([x.frac_coords for x in s if x.specie.symbol == element.symbol])
        after = np.array([x.frac_coords for x in check if x.specie.symbol == element.symbol])
        _, ids = cKDTree((after + 0.5) % 1, boxsize=1).query((before + 0.5) % 1)
        if len(set(ids)) != len(after):
            raise ValueError("Cannot verify a one-to-one site mapping.")
        delta = before - after[ids]
        worst = max(worst, float(np.max(np.linalg.norm((delta - np.rint(delta)) @ s.lattice.matrix, axis=1))))
    if worst > 1e-5:
        raise ValueError("Periodic site displacement exceeds 1e-5 angstrom.")
    return dict(source_format=source, target_format=dest, atom_count=len(s),
                max_displacement_angstrom=worst, cell_metric_verified=True, losses=losses)


def run(q):
    path = Path(q["input"])
    s, state = parse(path, q["format"])
    kind = q["action"]
    if kind == "convert":
        return convert(q, path, s, state)
    if kind == "curate":
        s = curate(s, q["operations"])
        state = "missing"
    if kind in ("register", "curate"):
        Path(q["target"]).write_text(str(CifWriter(s, significant_figures=10)))
        return dict(model=describe(s, state), coverage=state)
    if kind == "inspect":
        return inspect(s, q["coverage"])
    if kind == "cof":
        return cof(s)
    if kind == "pxrd":
        from pymatgen.analysis.diffraction.xrd import XRDCalculator

        p = XRDCalculator(wavelength=q["wavelength_angstrom"]).get_pattern(
            s, two_theta_range=tuple(q["two_theta_range"])
        )
        return [
            dict(two_theta_deg=float(x), relative_intensity=float(y), d_angstrom=float(d))
            for x, y, d in zip(p.x, p.y, p.d_hkls)
        ]
    raise ValueError(kind)


if __name__ == "__main__":
    try:
        with warnings.catch_warnings(record=True) as w:
            data = run(json.load(sys.stdin))
        print(
            json.dumps(
                dict(result=data, warnings=[str(i.message)[:300] for i in w[:8]]), allow_nan=False
            )
        )
    except Exception as e:
        print(json.dumps(dict(error=f"{type(e).__name__}: {e}"[:400])))
