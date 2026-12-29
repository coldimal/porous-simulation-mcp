"""Fixed-pressure block means and local linear expansion along cell edges."""

import numpy as np

from porous.contracts import arr, text
from porous.core.artifacts import read
from porous.modules.engines import require


def install(add):
    fields = dict(
        thermo_uris=dict(
            arr(text("NPT thermo URI in path order")), minItems=1, maxItems=100, uniqueItems=True
        ),
        path=text("Temperature schedule", "heating", "cooling", "independent"),
    )
    for name in ("thermal_stability", "thermal_expansion"):
        add(
            name,
            "Review nonreactive NPT response. At least five blocks per point.",
            fields,
            lambda app, a, k=name: analyze(app, a, k),
        )


def analyze(app, a, name):
    points = []
    key = None
    for uri in a["thermo_uris"]:
        d = read(app, uri, "thermo")
        p = d["args"]
        current = (p["model_uri"], p.get("pressure_atm"))
        require(
            p.get("ensemble") == "npt" and (key is None or current == key),
            "Need one NPT model and pressure.",
        )
        key = current
        rows = np.asarray(d["rows"])[1:]
        row = dict(temperature_k=p["temperature_k"], source=uri)
        points.append(row)
        if len(rows) < 50 or p["equilibration"] == 0:
            row.update(unavailable="Insufficient production or equilibration")
            continue
        blocks = np.array(
            [block[:, [1, 4, 5, 6, 7, 8]].mean(axis=0) for block in np.array_split(rows, 5)]
        )
        if abs(blocks[:, 0].mean() / p["temperature_k"] - 1) > 0.05:
            row["unavailable"] = (
                "Mean temperature outside 5% screening tolerance. Extend equilibration."
            )
        row.update(
            mean=blocks.mean(axis=0).tolist(),
            block_sem=(blocks.std(axis=0, ddof=1) / np.sqrt(5)).tolist(),
            volume_range_A3=[float(min(rows[:, 5])), float(max(rows[:, 5]))],
        )
    result = dict(
        points=points,
        columns="K atm A3 lx_A ly_A lz_A",
        path=a["path"],
        warning="Screen cell response only. Check autocorrelation. No chemical decomposition inference.",
    )
    if name == "thermal_expansion":
        ok = [r for r in points if "mean" in r and "unavailable" not in r]
        x = np.array([p["temperature_k"] for p in ok])
        if len(set(x)) < 3:
            return dict(result, unavailable="Need at least three distinct usable temperatures.")
        require(
            a["path"] == "independent"
            or np.all(np.diff(x) * (1 if a["path"] == "heating" else -1) > 0),
            "Schedule mismatch.",
        )
        y = np.array([p["mean"][2:] for p in ok])
        coeff, cov = np.polyfit(x, y, 1, cov=True)
        result.update(
            alpha_per_K=(coeff[0] / y.mean(axis=0)).tolist(),
            regression_se=(np.sqrt(cov[0, 0]) / y.mean(axis=0)).tolist(),
            basis="V, lx, ly, lz normalized by fitted value at mean T. Restricted box lengths.",
        )
    return result
