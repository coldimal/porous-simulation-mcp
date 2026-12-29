"""Read immutable resource references and registered periodic structures."""

from porous.modules.engines import require
from porous.modules.util.common import digest, dump


def read(app, uri, kind):
    require(uri.startswith("pore://results/"), "Use a stored result URI.")
    obj = app.resource(uri)
    require(
        digest(dump(obj).encode()) == uri.split("/")[-1]
        and isinstance(obj, dict)
        and obj.get("kind") == kind,
        "Wrong artifact type or changed content.",
        "VALIDATION_FAILED",
    )
    return obj


def crystal(app, sid):
    from pymatgen.core import Structure

    app.get(sid, "structure_model")
    path = app.base / sid / "model.cif"
    require(not path.is_symlink() and not path.parent.is_symlink(), "Invalid structure path.")
    s = Structure.from_file(str(path), primitive=False)
    require(s.is_ordered and len(s) > 0, "Resolve disorder and partial occupancies first.")
    return s
