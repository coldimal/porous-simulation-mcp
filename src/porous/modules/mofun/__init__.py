"""Periodic fragment searches and explicit, non-destructive MOF edits."""

from ase import Atoms
from pymatgen.core import Element

from porous.contracts import BOOLEAN, SID, arr, num, text
from porous.core.artifacts import crystal
from porous.core.results import register
from porous.modules.design import backend, capability
from porous.modules.design.candidates import components, graph, publish
from porous.modules.design.library import GEOMETRY, INDEX, atoms
from porous.modules.engines import require

OPS = (
    "functionalize",
    "replace_linker",
    "replace_metal",
    "mixed_linkers",
    "defect",
    "compensate",
    "guest",
)
INDICES = dict(arr(INDEX), minItems=1, maxItems=4096, uniqueItems=True)


def structure(app, args):
    s = crystal(app, args["structure_model_id"])
    a = Atoms(
        [site.specie.symbol for site in s], positions=s.cart_coords, cell=s.lattice.matrix, pbc=True
    )
    return a


def match(app, args):
    m = backend("mofun")
    a = structure(app, args)
    pattern = atoms(args["pattern"])
    require(pattern.numbers.all() and len(pattern) < 100, "Use real atoms and at most 99 sites.")
    if len(pattern) == 1:
        hits = [[i] for i, s in enumerate(a.symbols) if s == pattern[0].symbol]
    else:
        hits = m.find_pattern_in_structure(
            m.Atoms.from_ase_atoms(a),
            m.Atoms.from_ase_atoms(pattern),
            atol=args.get("tolerance", 0.05),
        )
    unique = {
        tuple(sorted(map(int, row))): list(map(int, row))
        for row in hits
        if len(set(row)) == len(row)
    }
    values = list(unique.values())
    return {
        "count": len(values),
        "matches": values[:64],
        "all_uri": app.save({"matches": values}),
        "convention": "Zero-based model.cif sites. Review equivalent and overlapping matches.",
    }


def edit(app, args):
    a = structure(app, args)
    op = args["operation"]
    ids = args.get("indices", [])
    require(all(i < len(a) for i in ids), "Invalid site index.")
    additions = atoms(args["insert"]) if "insert" in args else Atoms()
    require(additions.numbers.all(), "Replace X anchors with explicit atom positions.")
    metal = args.get("metal")
    require((op == "replace_metal") == bool(metal), "metal applies only to replace_metal.")
    require(op == "mixed_linkers" or "eligible_groups" not in args, "Unexpected mixing parameter.")
    require(op == "mixed_linkers" or "fraction" not in args, "Unexpected mixing fraction.")
    edges = graph(a)
    selected = set(ids)
    cuts = [
        {"removed": u, "kept": v, "image": s.tolist()}
        for u in ids
        for v, s in edges[u]
        if v not in selected
    ]
    if op == "replace_metal":
        require(
            ids
            and not additions
            and Element(metal).is_metal
            and all(Element(a[i].symbol).is_metal and a[i].symbol != metal for i in ids),
            "Select metal sites and a different metal.",
        )
    elif op == "defect":
        require(
            ids and cuts and not additions, "Remove a bonded node or linker without implicit caps."
        )
    elif op == "compensate":
        require(
            not ids and additions and args.get("basis"),
            "Specify cap geometry and compensation chemistry.",
        )
    elif op == "guest":
        require(ids or additions, "Add, delete or replace a guest.")
        for sites, rank in components(edges):
            if sites & selected:
                require(
                    rank == 0 and sites <= selected,
                    "Only whole disconnected guests may be removed.",
                )
    else:
        require(
            ids and additions and cuts, "Select attached sites and supply replacement geometry."
        )
        if op == "mixed_linkers":
            groups = args.get("eligible_groups", [])
            flat = [i for group in groups for i in group]
            require(
                groups and len(set(flat)) == len(flat) and max(flat) < len(a),
                "Invalid or overlapping linker groups.",
            )
            chosen = [g for g in groups if set(g) <= selected]
            require(
                selected == {i for g in chosen for i in g} and 0 < len(chosen) < len(groups),
                "Select whole eligible linkers and retain at least one original linker.",
            )
            actual = len(chosen) / len(groups)
            require(
                abs(actual - args.get("fraction", -1)) < 1e-8,
                f"Selected fraction is {actual}. Change selection, fraction or supercell.",
            )
    preview = {
        "operation": op,
        "selected": ids,
        "broken_contacts": cuts[:128],
        "total_contacts": len(cuts),
        "inserted": len(additions),
        "warning": "Review coordination, oxidation state and charge balance.",
    }
    if not args.get("confirmed"):
        return dict(status="needs_confirmation", **preview)
    require(args.get("basis", "").strip(), "Document the chemical rationale.")
    if metal:
        for i in ids:
            a[i].symbol = metal
        mapping = list(range(len(a)))
    else:
        mapping = [i for i in range(len(a)) if i not in selected]
        a = a[mapping]
        kept = len(a)
        a += additions
        new = graph(a)
        contacts = [(i, v) for i in range(kept, len(a)) for v, _ in new[i] if v < kept]
        if op == "guest":
            require(not contacts, "Guest appears coordinated to the host.")
        elif additions:
            require(contacts, "Replacement is detached from the host.")
            if op in ("replace_linker", "mixed_linkers", "functionalize"):
                require(
                    {mapping[v] for i, v in contacts} == {c["kept"] for c in cuts},
                    "Replacement changes host attachment sites. Rebuild or review geometry.",
                )
    return publish(
        app,
        a,
        {
            "request": args,
            "retained_input_indices": mapping,
            "original_boundary": cuts,
            "software": capability("mofun"),
        },
    )


def install(app):
    register(
        app,
        "mofun_match",
        "Find periodic fragment matches before editing. Returns zero-based site indices.",
        {
            "structure_model_id": SID,
            "pattern": GEOMETRY,
            "tolerance": num("Tolerance in angstrom", 0.001, 0.3),
        },
        ["structure_model_id", "pattern"],
        match,
    )
    register(
        app,
        "mofun_edit",
        "Preview or apply a site edit. insert uses absolute Cartesian angstroms in the parent cell. Confirm with basis after review.",
        {
            "structure_model_id": SID,
            "operation": text("Edit", *OPS),
            "indices": INDICES,
            "insert": GEOMETRY,
            "eligible_groups": dict(arr(INDICES), maxItems=512),
            "fraction": num("Exact fraction", 0, 1),
            "metal": text("New metal symbol"),
            "basis": text("Chemical rationale and sample conditions"),
            "confirmed": BOOLEAN,
        },
        ["structure_model_id", "operation"],
        edit,
    )
