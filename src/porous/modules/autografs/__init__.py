"""AuToGraFS 3.2 assembly, native slot edits and CIF deconstruction."""

import io
from contextlib import redirect_stdout
from dataclasses import asdict
from functools import lru_cache

from ase import Atoms
from pymatgen.core import Molecule

from porous.contracts import BOOLEAN, SID, arr, obj, text
from porous.core.artifacts import crystal, read
from porous.core.results import register
from porous.modules.design import backend, capability
from porous.modules.design.candidates import batch, publish
from porous.modules.design.library import INDEX, get, record
from porous.modules.engines import require


@lru_cache(maxsize=1)
def library():
    with redirect_stdout(io.StringIO()):
        return backend("autografs").Autografs()


def fragment_atoms(f):
    return Atoms([s.specie.symbol for s in f.atoms], positions=f.atoms.cart_coords)


def builtin(app, args):
    name = args["name"]
    a = fragment_atoms(library().sbu[name])
    role = {1: "cap", 2: "linker"}.get(list(a.numbers).count(0), "node")
    return record(
        app,
        a,
        role,
        {
            "kind": "autografs",
            "name": name,
            "version": capability("autografs")["version"],
            "license": "See installed AuToGraFS data terms",
        },
    )


def extract(app, args):
    backend("autografs")
    from autografs.deconstruct import deconstruct

    sid = args["structure_model_id"]
    d = deconstruct(crystal(app, sid), topologies=library().topologies)
    mapping = app.save(
        {
            "units": [asdict(u) for u in d.units],
            "cell": d.structure.lattice.matrix.tolist(),
            "sites": d.structure.frac_coords.tolist(),
            "elements": [x.specie.symbol for x in d.structure],
            "periodic_edges": [
                {"edge": list(k), "multiplicity": int(v)} for k, v in d.quotient_edges.items()
            ],
        }
    )
    kinds = {u.name: u.kind for u in d.units}
    blocks = []
    for name, f in d.fragments.items():
        source = {
            "kind": "cif",
            "name": name,
            "parent": sid,
            "version": capability("autografs")["version"],
            "license": "Inherit parent restrictions",
            "mapping_uri": mapping,
        }
        blocks.append(record(app, fragment_atoms(f), kinds[name], source, review=True))
    return {
        "blocks": blocks,
        "mapping_uri": mapping,
        "net_candidates": list(d.net_candidates),
        "guest_formulas": d.guest_formulas,
        "periodic_components": d.n_periodic_components,
        "rods_not_exported": len(d.rod_units),
        "warning": "Review inferred bonds and rebuild before reuse. Mapping indexes the guest-stripped cell.",
    }


def save(app, f, request):
    from autografs.editing import FunctionalGroups, functionalizable_sites
    from autografs.framework_io import framework_to_dict

    uri = app.save({"kind": "autografs", "framework": framework_to_dict(f)})
    result = publish(
        app,
        f.to_ase(),
        {"request": request, "native_uri": uri, "software": capability("autografs")},
    )
    return dict(
        result,
        native_uri=uri,
        terminal_h=sorted(functionalizable_sites(f)),
        groups=sorted(FunctionalGroups),
        slots={str(k): v for k, v in f.slots.items()},
    )


def build(app, args):
    a = library()
    from autografs.fragment import Fragment

    t = a.topologies[args["topology"]]
    slots = list(t.mappings)
    require(
        len(slots) == len(args["blocks"]),
        f"Supply one block per slot type, degrees {[len(k.atoms) for k in slots]}.",
    )
    mapping = {}
    for k, ref in zip(slots, args["blocks"]):
        if ref.startswith("pore://"):
            b, atoms = get(app, ref, args.get("confirmed"))
            require(len(b["anchors"]) == len(k.atoms), "Wrong connection count.")
            mapping[k] = Fragment(
                Molecule(atoms.get_chemical_symbols(), atoms.positions), name=b["block_id"][:12]
            )
        else:
            mapping[k] = a.sbu[ref]
    with redirect_stdout(io.StringIO()):
        f = a.build(t, mapping, verify_net=True)
    return save(app, f, args)


def edit(app, args):
    backend("autografs")
    from autografs.editing import functionalize, make_defects
    from autografs.framework_io import framework_from_dict

    data = read(app, args["native_uri"], "autografs")
    require(
        args["confirmed"] and args["basis"].strip(),
        "Confirm selected sites and chemistry.",
        "CONFIRMATION_REQUIRED",
    )
    f = framework_from_dict(data["framework"])
    if args["operation"] == "defect":
        require(
            "group" not in args and set(args["indices"]) <= set(f.slots),
            "Use native slots for uncapped defects.",
        )
        f = make_defects(f, slots=args["indices"], cap=None)
    else:
        require("group" in args, "Choose a native group name or single-anchor block URI.")
        group = args["group"]
        if group.startswith("pore://"):
            b, a = get(app, group)
            require(len(b["anchors"]) == 1, "Use a single-anchor group.")
            group = Molecule(a.get_chemical_symbols(), a.positions)
        f = functionalize(f, args["indices"], group)
    return save(app, f, args)


def inspect(app, args):
    a = library()
    topology = args["topology"]
    choices = a.list_building_units(sieve=topology)
    return {
        "slots": [
            {
                "degree": len(k.atoms),
                "indices": list(map(int, ids)),
                "choices": sorted(choices.get(k, [])),
            }
            for k, ids in a.topologies[topology].mappings.items()
        ]
    }


def install(app):
    topology = text("Installed topology name")
    register(
        app,
        "autografs_slots",
        "List ordered slot types and compatible building units.",
        {"topology": topology},
        ["topology"],
        inspect,
    )
    register(
        app,
        "autografs_import",
        "Import a named AuToGraFS unit.",
        {"name": text("SBU name")},
        ["name"],
        builtin,
    )
    register(
        app,
        "autografs_deconstruct",
        "Extract provisional blocks and periodic connections from a registered crystal.",
        {"structure_model_id": SID},
        ["structure_model_id"],
        extract,
    )
    spec = obj(
        {
            "topology": topology,
            "blocks": dict(
                arr(text("Unit name or block URI in slot order")), minItems=1, maxItems=32
            ),
            "confirmed": BOOLEAN,
        },
        ["topology", "blocks"],
    )
    register(
        app,
        "autografs_build",
        "Build explicit combinations in autografs_slots order. Retains native JSON.",
        {"combinations": dict(arr(spec), minItems=1, maxItems=8)},
        ["combinations"],
        lambda app, a: batch(app, a, build),
    )
    fields = {
        "native_uri": text("Native framework URI"),
        "operation": text("Edit", "defect", "functionalize"),
        "indices": dict(arr(INDEX), uniqueItems=True, minItems=1),
        "confirmed": BOOLEAN,
        "basis": text("Chemical justification"),
    }
    register(
        app,
        "autografs_edit",
        "Create uncapped defects by slot or functionalize terminal atom indices in native order.",
        dict(fields, group=text("Native group name or single-anchor block URI")),
        list(fields),
        edit,
    )
