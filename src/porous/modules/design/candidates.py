"""Preserve generated geometries and screen contacts and periodic connectivity."""

from base64 import b64encode

import numpy as np
from pymatgen.core import Structure
from pymatgen.io.cif import CifWriter

from porous.modules import structure_worker
from porous.modules.engines import require


def structure(a):
    require(
        0 < len(a) <= 20000 and np.all(a.numbers > 0) and np.isfinite(a.positions).all(),
        "Missing atoms, nonfinite coordinates or unfilled X sites.",
    )
    require(
        a.cell.rank == 3
        and a.get_volume() > len(a) * 0.8
        and np.linalg.svd(a.cell, compute_uv=False).min() > 1,
        "Invalid, excessively dense or degenerate cell.",
    )
    return Structure(a.cell.array, a.get_chemical_symbols(), a.positions, coords_are_cartesian=True)


def graph(a):
    _, edges, close = structure_worker.graph(structure(a))
    require(not close, "Overlapping periodic sites.", "VALIDATION_FAILED")
    return edges


def components(edges):
    for sites, rank in structure_worker.components(edges):
        yield set(sites), rank


def publish(app, a, record):
    a.pbc = True
    a.wrap()
    s = structure(a)
    report = structure_worker.inspect(s, "missing")
    ranks = report["component_dimensions"]
    errors = [i["code"] for i in report["issues"] if i["severity"] == "error"]
    if errors:
        status = "rejected_geometry"
    elif 0 in ranks or len(ranks) > 1 or max(ranks) < 3:
        status = "review_connectivity"
    else:
        status = "candidate"
    cif = str(CifWriter(s, significant_figures=10))
    result = app.run(
        "register_structure",
        {
            "source": {"kind": "content", "content_base64": b64encode(cif.encode()).decode()},
            "material_class_hint": "mof",
            "name": "candidate.cif",
        },
    )
    sid = result["structure_model"]["structure_model_id"]
    return {
        "structure_model_id": sid,
        "screening_rule": report["bond_rule"],
        "cif_uri": "pore://structures/" + sid + "/file",
        "provenance_uri": app.save(dict(record, output=sid)),
        "formula": s.composition.formula,
        "periodic_dimensions": ranks[:64],
        "component_count": len(ranks),
        "status": status,
        "geometry_issues": [issue["code"] for issue in report["issues"]],
        "inspection_uri": app.save(report),
        "warning": "Covalent-radius screening only. Check coordination, charge, defects, stability and force field before simulation.",
        "charge_status": "unknown",
    }


def batch(app, args, fn):
    results = []
    for i, job in enumerate(args["combinations"]):
        try:
            results.append(dict(index=i, **fn(app, job)))
        except Exception as exc:  # noqa: BLE001 - keep independent sample failures local
            results.append({"index": i, "status": "failed", "reason": str(exc)[:220]})
    return {
        "items": results,
        "requested": len(results),
        "returned": sum("structure_model_id" in r for r in results),
    }
