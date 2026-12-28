"""Independent standard-library reference calculations for the frozen task manifest."""

import json
import math
from pathlib import Path
from statistics import correlation, linear_regression

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
METHODS = dict(
    zip(
        ["P" + str(n) for n in range(33, 41)],
        [
            "henry",
            "mixture",
            "diffusion",
            "pore_geometry",
            "simulate_pxrd",
            "isotherm",
            "void_fraction",
            "pore_size_distribution",
        ],
        strict=True,
    )
)


def read(path):
    return [json.loads(s) for s in path.read_text(encoding="utf-8").splitlines()]


def reference(row):
    p = row["inputs"]
    task = row["task"]
    if task == "method":
        return METHODS[row["id"]]
    if task in ["volume", "bragg", "replication"]:
        a, b, c = p["lengths"]
        alpha, beta, gamma = map(math.radians, p["angles"])
        x, y, z = map(math.cos, [alpha, beta, gamma])
        f = 1 + 2 * x * y * z - x * x - y * y - z * z
        if task == "volume":
            return a * b * c * math.sqrt(f)
        if task == "replication":
            return [
                math.ceil(2 * p["cutoff"] * math.sin(t) / (l * math.sqrt(f)))
                for t, l in zip([alpha, beta, gamma], [a, b, c])
            ]
        h, k, l = (u / v for u, v in zip(p["hkl"], [a, b, c]))
        inv_d2 = (
            h * h * (1 - x * x)
            + k * k * (1 - y * y)
            + l * l * (1 - z * z)
            + 2 * h * k * (x * y - z)
            + 2 * k * l * (y * z - x)
            + 2 * h * l * (x * z - y)
        ) / f
        return 2 * math.degrees(math.asin(p["wavelength"] * math.sqrt(inv_d2) / 2))
    if task == "diffusion":
        pts = [
            (x, y)
            for x, y, n in zip(p["times"], p["msd"], p["counts"], strict=True)
            if n >= 30
        ]
        if len(pts) < 8:
            return "unavailable"
        x, y = zip(*pts)
        m = linear_regression(x, y).slope
        alpha = linear_regression(list(map(math.log, x)), list(map(math.log, y))).slope
        if (
            m <= 0
            or not 0.8 <= alpha <= 1.2
            or correlation(x, y) ** 2 < 0.95
            or abs(linear_regression(x[1:-1], y[1:-1]).slope - m) > 0.2 * m
        ):
            return "unavailable"
        return m * 1e-8 / 6
    if task == "heat":
        a, b = p["coefficients"]
        t, v = p["temperatures"]
        if any(k <= w for k, w in zip([a, b], p["halfwidths"])):
            return "unavailable"
        return 0.008314462618 * (math.log(a) - math.log(b)) * t * v / (v - t)
    if task == "selectivity":
        i, j = (0, 1) if p["order"] == "CO2/CH4" else (1, 0)
        q, y = p["loadings"], p["fractions"]
        if q[j] <= p["halfwidths"][j]:
            return "unavailable"
        return (q[i] * y[j]) / (q[j] * y[i])
    raise ValueError(task)


def keys(data=DATA):
    for row in read(data / "questions.jsonl"):
        v = reference(row)
        yield {
            "id": row["id"],
            "answer": v,
            "unit": row["unit"],
            "rtol": 0.001 if isinstance(v, float) else 0,
        }


if __name__ == "__main__":
    for key in keys():
        print(json.dumps(key, ensure_ascii=False))
