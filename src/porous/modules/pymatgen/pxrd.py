"""Simulate powder diffraction for a specified wavelength and angular range and retain peak provenance.

Supply a wavelength in angstroms and an increasing two-theta range in degrees.
"""

from porous.modules import engines as eng
from porous.modules.engines import require
from porous.modules.util.common import LIMIT, size


def simulate(app, a, wd, path, m, sid):
    require(
        "wavelength_angstrom" in a
        and "two_theta_range" in a
        and a["two_theta_range"][0] < a["two_theta_range"][1],
        "Provide wavelength and increasing two_theta_range",
    )
    opts = {k: a[k] for k in ("wavelength_angstrom", "two_theta_range")}
    peaks = eng.worker(wd, "pxrd", path, format="cif", **opts)["result"]
    prov = app.provenance(
        m,
        "pymatgen",
        eng.ver("pymatgen"),
        dict(**opts, normalization="strongest peak = 100"),
    )
    app.calculation(m, "pxrd_simulation", prov, wd)
    result = dict(
        peaks=peaks,
        provenance=prov,
        conditions=opts,
        resource_uri=app.save(
            dict(
                peaks=peaks,
                conditions=opts,
                calculation_id=wd.name,
                structure_model_id=sid,
                provenance=prov,
            )
        ),
    )
    if size(result) > LIMIT:
        result.update(truncated=True, total_count=len(peaks), returned_count=10, peaks=peaks[:10])
    return result
