"""Collinear static DOS and occupation-based band edge diagnostics."""

import numpy as np

from porous.modules.catalog import workspace_file
from porous.modules.engines import require
from porous.modules.util.common import digest


def dos(app, a):
    require(a["static_confirmed"], "Reject DOS averaged over ionic steps.")
    path = workspace_file(app, a["file"], 512)
    lines = path.read_text().splitlines()
    ions = int(lines[0].split()[0])
    n = int(lines[5].split()[2])
    ef = float(lines[5].split()[3])

    def block(start):
        data = np.array([list(map(float, l.split())) for l in lines[start : start + n]])
        require(
            len(data) == n and np.isfinite(data).all() and np.all(np.diff(data[:, 0]) > 0),
            "Invalid DOS energy grid.",
        )
        return data

    total = block(6)
    require(total.shape[1] in (3, 5), "Unsupported DOSCAR layout.")
    channels = 2 if total.shape[1] == 5 else 1
    projected = []
    if len(lines) > n + 6:
        for i in range(ions):
            data = block(7 + n + i * (n + 1))
            require(
                np.allclose(data[:, 0], total[:, 0]) and (data.shape[1] - 1) % channels == 0,
                "Projection grid or channel mismatch.",
            )
            projected.append(data[:, 1:].reshape(n, -1, channels).tolist())
    return dict(
        fermi_eV=ef,
        spin_channels=channels,
        ions=ions,
        nedos=n,
        projected_sites=len(projected),
        unit="states/eV",
        source_sha256=digest(path.read_bytes()),
        data_uri=app.save(
            dict(
                energy_minus_fermi_ev=(total[:, 0] - ef).tolist(),
                dos=total[:, 1 : 1 + channels].tolist(),
                integrated=total[:, 1 + channels :].tolist(),
                projected=projected,
                axes="ion,energy,orbital,spin. Confirm orbital labels from LORBIT.",
            )
        ),
    )


def band(app, a):
    from pymatgen.io.vasp.outputs import Eigenval

    require(
        a["static_confirmed"], "Use static collinear EIGENVAL with validated occupation convention."
    )
    path = workspace_file(app, a["file"], 128)
    require(path.suffix not in (".gz", ".xz", ".bz2"), "Provide uncompressed EIGENVAL.")
    e = Eigenval(str(path))
    full = a.get("full_occupation", 2 if len(e.eigenvalues) == 1 else 1)
    require(full == 1 or len(e.eigenvalues) == 1, "Spin-resolved bands have unit occupation.")
    channels = {}
    occupied = []
    empty = []
    partial = False
    values = {}
    for spin, arr in e.eigenvalues.items():
        bands = arr[:, :, 0] - a["fermi_ev"]
        occ = arr[:, :, 1]
        require(
            np.isfinite(arr).all() and np.min(occ) >= -0.001 and np.max(occ) <= full + 0.001,
            "Unexpected occupation.",
        )
        partial |= bool(np.any((occ > 0.001) & (occ < full - 0.001)))
        v = bands[occ >= full - 0.001]
        c = bands[occ <= 0.001]
        require(v.size and c.size, "Insufficient occupied or unoccupied bands.")
        occupied.append(float(v.max()))
        empty.append(float(c.min()))
        channels[str(spin)] = dict(vbm_ev=occupied[-1], cbm_ev=empty[-1])
        values[str(spin)] = bands.tolist()
    gap = min(empty) - max(occupied)
    return dict(
        full_occupation=full,
        scope=a["sampling"] + " only",
        sampling_source=a["sampling_source"],
        fermi_ev=a["fermi_ev"],
        edges_relative_to_fermi=channels,
        partial_occupation=partial,
        gap_ev=None if partial else max(0.0, gap),
        overlap=gap <= 0,
        caution="Partial occupation may reflect smearing. A path cannot establish the global gap.",
        band_uri=app.save(dict(kpoints=e.kpoints, energies_minus_fermi_ev=values)),
    )
