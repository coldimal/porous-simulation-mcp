"""Two distinct zero-temperature energy differences. No heat inference."""

from collections import Counter

import numpy as np

from porous.core.artifacts import read
from porous.modules.engines import require


def analyze(app, a):
    records = {k: read(app, v, "vasp_static") for k, v in a["energies"].items()}
    c = records["C"]
    field = a["field"]

    def energy(key):
        r = records[key]
        require(
            r["converged"] and r["method"] == c["method"] and r["role"] == key,
            "Unconverged, mismatched method or role: " + key,
        )
        if key != "G" or not a.get("vacuum_reason"):
            require(
                r["mesh"] == c["mesh"] and np.allclose(r["cell"], c["cell"], atol=1e-5, rtol=0),
                "Check cell and k mesh. Document an independent gas vacuum box.",
            )
        for element, pot in r["potentials"].items():
            require(c["potentials"].get(element) == pot, "Incompatible PAW reference.")
        return r[field]

    out = dict(
        unit="eV/guest",
        field=field,
        references=a["energies"],
        guests=a["guests"],
        sign="Negative is favorable. Electronic energy only, not adsorption heat.",
    )
    for name, h, g in [("relaxed", "H", "G"), ("interaction", "H_star", "G_star")]:
        if h not in records or g not in records:
            out[name] = dict(missing=[k for k in (h, g) if k not in records])
            continue
        host, gas = records[h], records[g]
        require(
            Counter(host["elements"] + gas["elements"]) == Counter(c["elements"]),
            "Fragment atom counts must sum to complex. Supply all guests together.",
        )
        require(
            all(n % a["guests"] == 0 for n in Counter(gas["elements"]).values()),
            "Guest composition does not match the declared number of identical guests.",
        )
        if h == "H_star":
            from ..analysis.charge_difference import mapping

            mapping(c, host, gas, a["host_indices"])
        out[name] = (energy("C") - energy(h) - energy(g)) / a["guests"]
    if len(records) == 5:
        require(
            all(
                Counter(records[k]["elements"]) == Counter(records[k + "_star"]["elements"])
                for k in ("H", "G")
            ),
            "Relaxed and frozen fragments differ.",
        )
        out["deformation"] = out["relaxed"] - out["interaction"]
    return out
