"""Single-species NVT MD. Verify self MSD, not the Onsager table."""

import math

from ..engines import require
from .import_raspa3_output import metadata, must

TASK = "diffusivity"
DESCRIPTION = "NVT self diffusion. Explicit initial loading, time step in ps, and fit interval in ps. Returns self MSD even when the fit fails."


def validate(a):
    require(
        a["step_ps"] == 0.0005,
        "RASPA3 3.0.28 verified step is 0.0005 ps. Other time steps are unsupported.",
    )
    low, high = a["fit_ps"]
    require(0 < low < high < a["cycles"] * a["step_ps"], "Fit interval must lie within production.")
    require(a["cycles"] % a["sample_every"] == 0, "Use an integer number of samples.")


def stages(p, cells, options):
    from .gcmc import simulation

    gas = p["conditions"]["adsorbates"][0]["name"]
    for i in range(options["replicas"]):
        sim = simulation(dict(p, mode="independent"), cells, gas, i, 1.0)
        sim.update(
            SimulationType="MolecularDynamics", NumberOfEquilibrationCycles=options["equilibration"]
        )
        s = sim["Systems"][0]
        del s["ExternalPressure"]
        s.update(
            Ensemble="NVT",
            ComputeMSD=True,
            SampleMSDEvery=options["sample_every"],
            WriteMSDEvery=max(1, p["cycles"] // 10),
            TimeStep=options["step_ps"],
            OutputPDBMovie=True,
            SampleMovieEvery=max(1, p["cycles"] // 100),
        )
        c = sim["Components"][0]
        c.pop("SwapProbability")
        c.update(CreateNumberOfMolecules=options["molecules"])
        yield dict(id=f"md{i}", method="diffusion", simulation=sim, depends_on=[])


def fit(rows, window):
    import numpy as np

    use = np.array([r for r in rows if window[0] <= r[0] <= window[1] and r[5] >= 30])
    if len(use) < 8:
        return dict(unavailable="Fewer than 8 lags with 30 observations.")
    x, y = use[:, 0], use[:, 1]
    if min(y) <= 0 or min(x) <= 0:
        return dict(unavailable="Nonpositive MSD or lag.")
    slope = np.polyfit(x, y, 1)[0]
    alpha = np.polyfit(np.log(x), np.log(y), 1)[0]
    r2 = np.corrcoef(x, y)[0, 1] ** 2 if np.ptp(y) > 0 else 0.0
    inner = np.polyfit(x[1:-1], y[1:-1], 1)[0]
    info = dict(
        window_ps=window,
        slope_A2_ps=float(slope),
        log_slope=float(alpha),
        r2=float(r2),
        trimmed_slope=float(inner),
        lags=len(use),
    )
    if slope <= 0 or not 0.8 <= alpha <= 1.2 or r2 < 0.95 or abs(inner / slope - 1) > 0.2:
        return dict(
            info, unavailable="Unstable 3D diffusive regime; inspect MSD or extend sampling."
        )
    return dict(
        info, value=float(slope / 6 * 1e-8), unit="m2/s", basis="3D trace average, slope / 6"
    )


def parse(raw, sim, path, options, app):
    out = metadata(raw, sim, md=True)
    name = sim["Components"][0]["Name"]
    f = path / "msd" / ("msd_self_" + name + ".s0.txt")
    must(f.is_file(), "Missing self MSD.")
    text = f.read_text()
    must("time [ps]" in text and "msd xyz [A^2]" in text, "Unexpected MSD units.")
    rows = []
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        x = line.split()
        row = [float(v) for v in x[:5]] + [int(x[-1].rstrip(")"))]
        must(
            all(map(math.isfinite, row))
            and math.isclose(row[1], sum(row[2:5]), rel_tol=1e-5, abs_tol=1e-9),
            "Invalid MSD components.",
        )
        rows.append(row)
    must(
        rows
        and math.isclose(rows[0][0], options["step_ps"] * options["sample_every"], rel_tol=1e-6),
        "Sampling interval mismatch.",
    )
    result = fit(rows, options["fit_ps"])
    movie = path / "movies" / "movie.s0.pdb"
    if movie.is_file():
        from ..util.common import digest

        out["movie"] = dict(file=movie.name, sha256=digest(movie.read_bytes()))
    out["conditions"].pop("pressure_pa")
    out["conditions"].update(ensemble="NVT", molecules=options["molecules"])
    return dict(out, msd_uri=app.save(dict(text=text, rows=rows)), diffusion=result)


def finalize(result):
    import statistics

    steps = result["steps"]
    ds = [
        s["result"]["diffusion"]["value"]
        for s in steps
        if "value" in s.get("result", {}).get("diffusion", {})
    ]
    for step in steps:
        if "result" in step and "unavailable" in step["result"]["diffusion"]:
            step.update(state="partial", reason=step["result"]["diffusion"]["unavailable"])
    if len(ds) == len(steps) and len(ds) > 1:
        steps[0]["result"]["aggregate"] = dict(
            mean=statistics.mean(ds),
            standard_error=statistics.stdev(ds) / math.sqrt(len(ds)),
            replicas=len(ds),
            unit="m2/s",
            method="Independent seeds, standard error of mean",
        )


def inputs(base):
    from porous.contracts import num

    fields = dict(
        base,
        step_ps={"type": "number", "const": 0.0005, "description": "Verified MD step in ps"},
        equilibration=num("Equilibration steps", 1, 10000000, "integer"),
        sample_every=num("MSD stride", 1, 100000, "integer"),
        replicas=num("Independent seeds", 1, 10, "integer"),
        molecules=num("Molecules per simulation box", 1, 100000, "integer"),
        fit_ps=dict(type="array", minItems=2, maxItems=2, items=num("Lag in ps", 0, 1e8)),
    )
    return fields, fields
