"""Pure analysis of supplied measurements. No filesystem access or job dispatch."""

import itertools
import math

from porous.contracts import OBJECT, arr, num, obj, wrap

from ..raspa3 import diffusion, henry, mixture
from ..engines import require

TOOLS = {}


def register(name, description, fields, optional=()):
    TOOLS[name] = {
        "name": name,
        "description": description,
        "inputSchema": obj(fields, [k for k in fields if k not in optional]),
        "outputSchema": wrap({"analysis": OBJECT}, ["analysis"]),
        "annotations": {
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
    }


def vector(description, low, high, n=2, kind="number", largest=None):
    return dict(
        arr(num("Element", low, high, kind), description),
        minItems=n,
        maxItems=largest or n,
    )


register(
    "cell_metrics",
    "Cell volume, perpendicular heights, optional minimum repeats for a spherical cutoff and Bragg position (no intensity or extinction test).",
    {
        "lengths": vector("a,b,c in angstrom", 1e-5, 1e5, 3),
        "angles": vector("alpha,beta,gamma in degrees", 1e-5, 179.99999, 3),
        "hkl": vector("Miller indices", -1000, 1000, 3, "integer"),
        "wavelength": num("Wavelength in angstrom, requires hkl", 1e-6, 1e3),
        "cutoff": num("Interaction radius in angstrom", 1e-6, 1e4),
    },
    ("hkl", "wavelength", "cutoff"),
)


def pair(description):
    return dict(
        arr(
            {"type": "string", "minLength": 1, "maxLength": 40, "pattern": r"^\S+$"},
            description,
        ),
        minItems=2,
        maxItems=2,
        uniqueItems=True,
    )


register(
    "binary_selectivity",
    "Calculate binary equilibrium selectivity. Keep all arrays in input species order. Specify requested numerator and denominator separately, including for reversed ratios.",
    {
        "species": pair("Two distinct gas names in input data order"),
        "direction": pair(
            "Requested ratio [numerator gas, denominator gas] using those names"
        ),
        "fractions": vector("Gas mole fractions", 1e-12, 1),
        "loadings": vector("Absolute in mmol/g", 0, 1e8),
        "halfwidths": vector("Absolute loading interval half widths in mmol/g", 0, 1e8),
    },
    ("halfwidths",),
)
register(
    "heat_from_henry",
    "Estimate zero-coverage heat from a pressure-based Henry coefficient pair. Use cold then hot order. Report the signed value unchanged, including negative values.",
    {
        "temperatures": vector("K", 1e-6, 1e5),
        "coefficients": vector("Kp, same units", 0, 1e30),
        "halfwidths": vector("Independent 95% half widths, same units", 0, 1e30),
    },
)
register(
    "msd_fit",
    "Fit 3D self-diffusion from total MSD with a free intercept and diffusive-regime checks. Supply the selected fit interval only.",
    {
        "times": vector("Lag times in ps", 1e-12, 1e12, 1, largest=512),
        "msd": vector("Total MSD in square angstrom", 0, 1e20, 1, largest=512),
        "counts": vector("Time origin counts per lag", 1, 10**12, 1, "integer", 512),
    },
)


def cell_metrics(lengths, angles, hkl=None, wavelength=None, cutoff=None):
    import numpy as np

    ca, cb, cg = (math.cos(math.radians(v)) for v in angles)
    metric = np.array([[1, cg, cb], [cg, 1, ca], [cb, ca, 1]])
    require(np.linalg.eigvalsh(metric)[0] > 1e-10, "Invalid or degenerate cell angles")
    metric *= np.outer(lengths, lengths)
    reciprocal = np.linalg.inv(metric)
    heights = 1 / np.sqrt(np.diag(reciprocal))
    result = {
        "volume_A3": math.sqrt(np.linalg.det(metric)),
        "heights_A": heights.tolist(),
    }
    if cutoff is not None:
        result["repeats"] = [
            max(1, math.ceil(2 * cutoff / float(h) - 1e-10)) for h in heights
        ]
    require(wavelength is None or hkl is not None, "Provide indices with wavelength")
    if hkl is not None:
        require(any(hkl), "Zero Miller vector")
        d = 1 / math.sqrt(hkl @ reciprocal @ hkl)
        result["d_A"] = d
        if wavelength is not None:
            if wavelength > 2 * d:
                result.update(unavailable="No real first-order Bragg angle")
            else:
                result["two_theta_deg"] = math.degrees(
                    2 * math.asin(wavelength / (2 * d))
                )
    return result


def binary_selectivity(fractions, loadings, halfwidths=None, species=None, direction=None):
    require(set(species) == set(direction), "Direction must use both input species")
    require(
        math.isclose(sum(fractions), 1, rel_tol=0, abs_tol=1e-9),
        "Fractions must sum to one",
    )
    return mixture.selectivity(
        {
            g: {
                "fraction": y,
                "absolute": {"mmol/g": {"value": q, **({"uncertainty": {"value": u}} if u is not None else {})}},
            }
            for g, y, q, u in zip(species, fractions, loadings, halfwidths if halfwidths is not None else [None, None], strict=True)
        },
        direction,
    )


def heat_from_henry(temperatures, coefficients, halfwidths):
    require(
        temperatures[1] - temperatures[0] >= 1e-6,
        "Use increasing, distinct temperatures",
    )
    target = {"quantity": "qst_zero"}
    steps = [{"result": target}] + [
        {
            "result": {
                "conditions": {"temperature_k": t},
                "henry": {"value": k, "uncertainty": {"value": u}},
            }
        }
        for t, k, u in zip(temperatures, coefficients, halfwidths, strict=True)
    ]
    if any(k <= u for k, u in zip(coefficients, halfwidths)):
        return {"unavailable": "Henry interval includes zero."}
    require(min(coefficients) >= 1e-200, "Coefficients below supported range")
    henry.finalize({"steps": steps})
    out = target["qst_zero"]
    out["sign_convention"] = (
        "Exothermic positive. Preserve the minus sign for a negative estimate."
    )
    return out


def msd_fit(times, msd, counts):
    require(
        len(times) == len(msd) == len(counts)
        and all(a < b for a, b in itertools.pairwise(times)),
        "Provide matched observations at strictly increasing lags",
    )
    return diffusion.fit(
        [(t, y, 0, 0, 0, n) for t, y, n in zip(times, msd, counts)],
        [times[0], times[-1]],
    )


def dispatch(name, args):
    handlers = {
        f.__name__: f
        for f in (cell_metrics, binary_selectivity, heat_from_henry, msd_fit)
    }
    return {"analysis": handlers[name](**args)}
