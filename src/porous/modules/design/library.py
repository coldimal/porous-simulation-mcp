"""Versioned Cartesian building blocks with explicit connection points (X)."""

import json

import numpy as np
from ase import Atoms
from scipy.spatial.distance import pdist

from porous.contracts import arr, num, obj, text
from porous.core.artifacts import read
from porous.core.results import register
from porous.modules.engines import require
from porous.modules.util.common import token

INDEX = num("Zero-based site", 0, 99999, "integer")
VECTOR = dict(arr(num("Cartesian coordinate in angstrom", -10000, 10000)), minItems=3, maxItems=3)
ELEMENT = text("Element symbol or X connection point")
GEOMETRY = dict(
    arr(obj({"element": ELEMENT, "xyz": VECTOR}, ["element", "xyz"])), minItems=1, maxItems=512
)
ROLE = text("Chemical role", "node", "linker", "cap", "guest", "group")
URI = text("Stored building block URI")


def atoms(rows):
    a = Atoms([r["element"] for r in rows], positions=[r["xyz"] for r in rows])
    require(
        0 < len(a) <= 512 and np.isfinite(a.positions).all() and a.numbers.any(),
        "Invalid fragment.",
    )
    require(len(a) == 1 or pdist(a.positions).min() > 0.05, "Coincident sites in fragment.")
    return a


def geometry(a):
    return [
        {"element": e, "xyz": p.tolist()} for e, p in zip(a.get_chemical_symbols(), a.positions)
    ]


def record(app, a, role, origin, charge=None, bonds=None, review=False):
    rows = geometry(a)
    atoms(rows)
    anchors = np.flatnonzero(a.numbers == 0).tolist()
    if role == "guest":
        require(not anchors, "Guests cannot include dummy sites.")
    # Conservative identity: avoid merging conformers, protonation states or site maps.
    identity = {
        "role": role,
        "sites": geometry(
            Atoms(a.numbers, positions=(a.positions - a.positions[0]).round(7) + 0.0)
        ),
        "charge_e": charge,
        "bonds": bonds,
    }
    key = token(identity)
    block = {
        "kind": "mof_block",
        "block_id": key,
        "sites": rows,
        "anchors": anchors,
        "role": role,
        "charge_e": charge,
        "bonds": bonds,
        "origin": origin,
        "needs_review": review,
    }
    uri = app.save(block)
    item = {
        "block_id": key,
        "block_uri": uri,
        "role": role,
        "formula": a[a.numbers != 0].get_chemical_formula(),
        "connections": len(anchors),
        "origin": origin,
        "needs_review": review,
        "charge_e": charge,
    }
    app.put("bb_" + uri.rsplit("/", 1)[1], "mof_block", item)
    return item


def custom(app, args):
    a = atoms(args["sites"])
    bonds = args.get("bonds")
    if bonds is not None:
        seen = set()
        for x, y in bonds:
            pair = tuple(sorted((x, y)))
            require(
                x != y and max(x, y) < len(a) and pair not in seen, "Invalid or duplicate bond."
            )
            seen.add(pair)
        bonds = sorted(seen)
    origin = {k: args[k] for k in ("name", "source", "license", "version")}
    return record(app, a, args["role"], dict(origin, kind="custom"), args.get("charge_e"), bonds)


def search(app, args):
    groups = {}
    for (row,) in app.db.execute("SELECT data FROM objects WHERE kind='mof_block' ORDER BY id"):
        item = json.loads(row)
        if any(item[k] != args[k] for k in ("role", "connections", "formula") if k in args):
            continue
        if args.get("query", "").casefold() not in item["origin"]["name"].casefold():
            continue
        group = groups.setdefault(
            item["block_id"],
            {
                "block_id": item["block_id"],
                "formula": item["formula"],
                "role": item["role"],
                "connections": item["connections"],
                "versions": [],
            },
        )
        group["versions"].append(
            {
                "uri": item["block_uri"],
                "source": item["origin"],
                "needs_review": item["needs_review"],
            }
        )
    offset = args.get("offset", 0)
    return {
        "total": len(groups),
        "blocks": list(groups.values())[offset : offset + args.get("limit", 20)],
    }


def get(app, uri, confirmed=False):
    data = read(app, uri, "mof_block")
    require(
        confirmed or not data["needs_review"],
        "Confirm inferred connections before use.",
        "CONFIRMATION_REQUIRED",
    )
    return data, atoms(data["sites"])


def convert(app, args):
    b, a = get(app, args["block_uri"], True)
    target = args["target"]
    if target in ("mofflow2", "mofdiff"):
        return {
            "status": "unverified",
            "reason": "Cartesian coordinates do not establish checkpoint-specific identity.",
        }
    if target in ("pormake", "autografs"):
        require(len(b["anchors"]) >= 2, "Topology fragments require at least two X sites.")
        if target == "pormake":
            require(
                (b["role"] == "linker" and len(b["anchors"]) == 2) or b["role"] == "node",
                "Use two-ended edge linkers or node slots.",
            )
    lines = [str(len(a)), "name=block_" + b["block_id"][:12]]
    lines.extend(f"{atom.symbol} {atom.x:.12g} {atom.y:.12g} {atom.z:.12g}" for atom in a)
    return {
        "status": "needs_review" if b["needs_review"] else "geometry_only",
        "connections": b["anchors"],
        "xyz_uri": app.save({"xyz": "\n".join(lines) + "\n", "source": args["block_uri"]}),
        "warning": "Check slot geometry separately. XYZ omits charges and bonds.",
    }


def install(app):
    fields = {
        "name": text("Local identifier"),
        "source": text("Citation or internal source"),
        "version": text("Revision"),
        "license": text("Usage terms"),
        "role": ROLE,
        "sites": GEOMETRY,
    }
    register(
        app,
        "mof_import_block",
        "Register a Cartesian fragment. Use X for connection points. Leave unknown charges absent.",
        dict(
            fields,
            charge_e=num("Net charge in e", -100, 100),
            bonds=arr(dict(arr(INDEX), minItems=2, maxItems=2)),
        ),
        list(fields),
        custom,
    )
    register(
        app,
        "mof_find_blocks",
        "Search the local library and group exact duplicates with their sources.",
        {
            "query": text("Name substring"),
            "role": ROLE,
            "formula": text("Hill formula"),
            "connections": INDEX,
            "offset": INDEX,
            "limit": num("Page size", 1, 50, "integer"),
        },
        [],
        search,
    )
    register(
        app,
        "mof_convert_block",
        "Check geometry prerequisites and export XYZ. AI compatibility requires model verification.",
        {
            "block_uri": URI,
            "target": text("Backend", "mofun", "autografs", "pormake", "mofflow2", "mofdiff"),
        },
        ["block_uri", "target"],
        convert,
    )
