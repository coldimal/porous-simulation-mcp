"""Periodic, frozen-fragment density subtraction without interpolation."""

import numpy as np

from porous.modules.catalog import workspace_file
from porous.modules.engines import require


def geometry(s):
    return dict(
        elements=[site.specie.symbol for site in s],
        fractional=s.frac_coords.tolist(),
        cell=s.lattice.matrix.tolist(),
    )


def mapping(c, h, g, host):
    require(
        len(set(host)) == len(host) and all(0 <= i < len(c["elements"]) for i in host),
        "Use unique zero-based complex host indices in fragment order.",
    )
    guest = [i for i in range(len(c["elements"])) if i not in set(host)]
    for ids, r in [(host, h), (guest, g)]:
        require(
            ids
            and [c["elements"][i] for i in ids] == r["elements"]
            and np.allclose(r["cell"], c["cell"], rtol=0, atol=1e-5),
            "Cell or fragment atom map mismatch.",
        )
        delta = np.array(c["fractional"])[ids] - r["fractional"]
        require(
            np.max(abs((delta - np.round(delta)) @ c["cell"])) < 1e-4,
            "Use frozen fragment coordinates.",
        )


def load(app, path):
    from pymatgen.io.vasp.outputs import Chgcar

    p = workspace_file(app, path, 512)
    require(p.suffix not in (".gz", ".xz", ".bz2"), "Provide uncompressed VASP files.")
    data = Chgcar.from_file(str(p))
    require(
        set(data.data) in ({"total"}, {"total", "diff"}), "Only scalar and collinear densities."
    )
    return data


def difference(app, a):
    require(a["static_confirmed"], "Confirm common static settings and frozen fragments.")
    c, h, g = [load(app, a[k]) for k in ("complex", "host", "gas")]
    mapping(*(geometry(d.structure) for d in (c, h, g)), a["host_indices"])
    require(
        all(d.dim == c.dim and d.data.keys() == c.data.keys() for d in (h, g)),
        "Grid or spin mismatch.",
    )
    counts = np.array([np.mean(d.data["total"]) for d in (c, h, g)])
    require(
        np.allclose(counts, a["electrons"], rtol=0, atol=0.001), "Check CHGCAR electron counts."
    )
    out = {}
    for channel in c.data:
        rho = (c.data[channel] - h.data[channel] - g.data[channel]) / c.structure.volume
        require(np.isfinite(rho).all(), "Nonfinite density.")
        import base64
        import zlib

        uri = app.save(
            dict(
                kind="density",
                shape=list(c.dim),
                cell=c.structure.lattice.matrix.tolist(),
                encoding="zlib+base64 little-endian float64 C order",
                unit="e/angstrom^3",
                data=base64.b64encode(zlib.compress(rho.astype("<f8").tobytes())).decode(),
            )
        )
        out[channel] = dict(grid_uri=uri, integral_e=float(rho.mean() * c.structure.volume))
    return dict(
        channels=out,
        convention="C - H* - G*. Positive total means electron accumulation.",
        inputs=a,
        expected_e=a["electrons"][0] - sum(a["electrons"][1:]),
    )
