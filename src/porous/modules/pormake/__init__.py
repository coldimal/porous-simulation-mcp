"""PORMAKE 0.2.3 topology assembly without writing into its package database."""

import io
from contextlib import chdir, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from porous.contracts import BOOLEAN, arr, obj, text
from porous.core.results import register
from porous.modules.design import backend, capability
from porous.modules.design.candidates import batch, publish
from porous.modules.design.library import get, record
from porous.modules.engines import require


def load(app):
    # PORMAKE 0.2.3 opens runtime.log in truncate mode during import.
    # Isolate its logger from the server launch directory.
    with TemporaryDirectory(dir=app.base) as tmp, chdir(tmp):
        pm = backend("pormake")
        from pormake.log import file_log_handler, logger

        if file_log_handler in logger.handlers:
            logger.removeHandler(file_log_handler)
            file_log_handler.close()
        return pm


def builtin(app, args):
    db = load(app).Database()
    name = args["name"]
    require(name in db.bb_list, "Unknown PORMAKE building block.")
    bb = db.get_bb(name)
    return record(
        app,
        bb.atoms,
        "node" if name.startswith("N") else "linker",
        {
            "kind": "pormake",
            "name": name,
            "version": capability("pormake")["version"],
            "license": "See installed PORMAKE data terms",
        },
    )


def build(app, args):
    pm = load(app)
    db = pm.Database()
    name = args["topology"]
    require(name in db.topo_list, "Unknown topology.")
    with TemporaryDirectory(dir=app.base) as tmp, redirect_stdout(io.StringIO()):

        def block(ref, role):
            if not ref.startswith("pore://"):
                require(ref in db.bb_list, "Unknown PORMAKE block.")
                return db.get_bb(ref)
            b, a = get(app, ref, args.get("confirmed"))
            require(
                b["role"] == role and len(b["anchors"]) >= 2,
                "Wrong topology role or missing anchors.",
            )
            path = Path(tmp) / (b["block_id"] + ".xyz")
            path.write_text(
                str(len(a))
                + "\n"
                + " ".join(map(str, b["anchors"]))
                + "\n"
                + "".join(f"{s.symbol} {s.x} {s.y} {s.z}\n" for s in a)
            )
            return pm.BuildingBlock(path)

        t = pm.Topology(db.topo_dir / (name + ".cgd"))
        types = sorted(map(int, t.unique_node_types))
        require(len(types) == len(args["nodes"]), f"Expected node types {types}.")
        nodes = {k: block(v, "node") for k, v in zip(types, args["nodes"])}
        edges = {}
        if "linker" in args:
            edge = block(args["linker"], "linker")
            require(len(edge.connection_point_indices) == 2, "Edge must be two-connected.")
            edges = {tuple(k): edge for k in t.unique_edge_types}
        f = pm.Builder().build_by_type(t, nodes, edges)
    return publish(app, f.atoms, {"request": args, "software": capability("pormake")})


def install(app):
    register(
        app,
        "pormake_import",
        "Import a named installed PORMAKE node or edge.",
        {"name": text("N or E identifier")},
        ["name"],
        builtin,
    )
    ref = text("Installed building block ID or stored URI")
    spec = obj(
        {
            "topology": text("Installed net"),
            "nodes": dict(arr(ref), minItems=1, maxItems=32),
            "linker": ref,
            "confirmed": BOOLEAN,
        },
        ["topology", "nodes"],
    )
    register(
        app,
        "pormake_build",
        "Build explicit combinations. List nodes by ascending type, optional shared edge linker.",
        {"combinations": dict(arr(spec), minItems=1, maxItems=8)},
        ["combinations"],
        lambda app, a: batch(app, a, build),
    )
