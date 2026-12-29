"""Multiple-origin MSD in the lab frame and total-volume-normalized RDF."""

import numpy as np

from porous.contracts import num, text
from porous.core.artifacts import read
from porous.modules.engines import require
from porous.modules.raspa3.diffusion import fit

from . import integer, vector


def install(add):
    common = dict(
        trajectory_uri=text("Constant-cell unwrapped trajectory"), species=text("Guest type")
    )
    add(
        "diffusion",
        "Fit single-site guest self MSD by dimension. Plane and normal use a cross b.",
        dict(
            common,
            fit_ps=vector(num("ps", 1e-12, 1e9), 2),
            direction=text("Projection", "xyz", "ab", "normal", "x", "y", "z"),
        ),
        analyze,
    )
    add(
        "rdf",
        "Guest pair RDF normalized by total cell volume, not accessible pore volume.",
        dict(
            common,
            other=text("Second type"),
            bins=integer("Bins", 1000),
            radius=num("angstrom", 0.1, 100),
        ),
        rdf,
    )


def series(app, a):
    data = read(app, a["trajectory_uri"], "trajectory")
    require(
        data["args"]["ensemble"] != "npt" and a["species"] in data["species"],
        "Requires fixed box and matching guest type.",
    )
    return data, np.array(data["frames"]), np.array(data["species"])


def analyze(app, a):
    data, x, species = series(app, a)
    require(
        data["rigid"], "Need a host drift correction before fitting flexible-host trajectories."
    )
    x = x[:, species == a["species"]]
    normal = np.cross(*data["cell"][:2])
    normal = normal / np.linalg.norm(normal)
    direction = a["direction"]
    dimension = 3
    if direction == "ab":
        x = x - (x @ normal)[..., None] * normal
        dimension = 2
    elif direction != "xyz":
        axis = normal if direction == "normal" else np.eye(3)["xyz".index(direction)]
        x = (x @ axis)[..., None]
        dimension = 1
    dt = data["interval_ps"]
    lo, hi = a["fit_ps"]
    require(
        0 < lo < hi <= dt * (len(x) - 1) and hi / dt <= 2000,
        "Window outside production or over 2000 lags.",
    )
    rows = []
    for i in range(1, int(hi / dt + 1e-8) + 1):
        sq = ((x[i:] - x[:-i]) ** 2).sum(axis=-1)
        rows.append([dt * i, float(sq.mean()), 0, 0, 0, int(sq.size)])
    result = fit(rows, [lo, hi])
    if "value" in result:
        result.update(
            value=result["slope_A2_ps"] / (2 * dimension) * 1e-8,
            basis=f"{direction} slope / {2 * dimension}",
        )
    else:
        result["unavailable"] = result["unavailable"].replace("3D", direction)
    return dict(
        fit=result,
        msd_uri=app.save(dict(columns="ps A2 pairs", rows=[[r[0], r[1], r[5]] for r in rows])),
        particles=len(x[0]),
        independence="Overlapping origins. Use independent seed runs for uncertainty.",
    )


def rdf(app, a):
    from ase.geometry import find_mic

    data, x, species = series(app, a)
    cell = np.array(data["cell"])
    r = a["radius"]
    require(
        r <= 0.5 / max(np.linalg.norm(np.linalg.inv(cell), axis=0)),
        "Radius exceeds half box width.",
    )
    left = np.flatnonzero(species == a["species"])
    right = np.flatnonzero(species == a["other"])
    require(len(left) * len(right) * len(x) <= 2100000, "Excessive pair count.")
    i, j = np.repeat(left, len(right)), np.tile(right, len(left))
    i, j = i[i != j], j[i != j]
    require(0 < len(i) * len(x) <= 2000000, "No pairs or excessive pair count.")
    bins = np.linspace(0, r, a["bins"] + 1)
    counts = sum(np.histogram(find_mic(frame[i] - frame[j], cell)[1], bins)[0] for frame in x)
    norm = len(x) * len(i) * 4 * np.pi * np.diff(bins**3) / (3 * np.linalg.det(cell))
    return dict(
        edges_A=bins.tolist(), g=(counts / norm).tolist(), normalization="total periodic volume"
    )
