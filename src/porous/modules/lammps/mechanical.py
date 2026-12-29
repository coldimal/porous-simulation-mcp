"""Finite differences of externally collected stresses in engineering Voigt notation."""

import numpy as np

from porous.contracts import arr, num, text
from porous.modules.engines import require

from . import vector

ORDER = "xx yy zz yz xz xy"


def install(add):
    fields = dict(
        source=text("Model, axes, boundary and stress provenance"),
        method=text("Stress protocol", "static", "thermal_mean"),
        strains=dict(
            arr(num("Positive engineering strain", 1e-6, 0.05)),
            minItems=2,
            uniqueItems=True,
            maxItems=10,
        ),
    )
    add(
        "mechanical",
        "Generate paired deformation gradients for clamped lateral strains.",
        fields,
        generate,
    )
    add(
        "elastic",
        "Fit stress response in GPa. Supply +/- rows in mechanical order.",
        dict(fields, stress_gpa=arr(vector(num("Tensile-positive GPa", -1e5, 1e5), 6))),
        fit,
    )


def generate(app, a):
    rows = []
    for e in sorted(a["strains"]):
        for i, j in [(0, 0), (1, 1), (2, 2), (1, 2), (0, 2), (0, 1)]:
            for sign in (1, -1):
                f = np.eye(3)
                f[i, j] += sign * e
                rows.append(f.tolist())
    return dict(
        gradients=rows,
        order=ORDER,
        signs="+ then -",
        strains=sorted(a["strains"]),
        stress="Multiply LAMMPS real pressure tensor in atm by -0.000101325 for tensile GPa.",
        boundary="Fixed transverse strain. Engineering simple shear. 3D volume normalization.",
    )


def fit(app, a):
    require(
        len(a["stress_gpa"]) == 12 * len(a["strains"]),
        "Need both signs on every axis at every increment.",
    )
    stress = np.array(a["stress_gpa"]).reshape(-1, 6, 2, 6)
    tensors = (stress[:, :, 0] - stress[:, :, 1]).transpose(0, 2, 1) / (
        2 * np.array(sorted(a["strains"]))[:, None, None]
    )
    c = tensors.mean(axis=0)
    out = dict(
        source=a["source"],
        method=a["method"],
        order=ORDER,
        tensors_GPa=tensors.tolist(),
        symmetry_error_GPa=float(np.max(abs(c - c.T))),
        spread_GPa=float(np.ptp(tensors, axis=0).max()),
    )
    if max(out["spread_GPa"], out["symmetry_error_GPa"]) > 0.05 * np.max(abs(c)):
        return dict(
            out, unavailable="Stress noise, nonlinearity or asymmetry above 5% screening limit."
        )
    c = (c + c.T) / 2
    out["C_GPa"] = c.tolist()
    if min(np.linalg.eigvalsh(c)) <= 0:
        return dict(out, unavailable="Non-positive stiffness.")
    compliance = np.linalg.inv(c)
    return dict(
        out,
        young_GPa=(1 / compliance.diagonal()[:3]).tolist(),
        bulk_voigt_GPa=float(c[:3, :3].sum() / 9),
    )
