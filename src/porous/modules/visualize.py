"""Offline plots from stored records only."""

import io

from .engines import Fault, require


def series(app, source):
    if source.startswith("iso_"):
        d = app.get(source, "isotherm_dataset")
        pts = d["points"]
        by_p = {pt["pressure"]: pt for pt in pts}
        order = [
            s["pressure_pa"]
            for s in d["provenance"]["parameters"].get("stages", [])
            if "pressure_pa" in s
        ]
        rows = [
            [p, by_p[p]["loading"], by_p[p].get("loading_uncertainty")]
            if p in by_p
            else [p, None, None]
            for p in (order or by_p)
        ]
        return dict(
            title=f"{d['adsorbate']} {d['temperature_k']} K ({d['loading_kind']})",
            x="Pressure (" + d["pressure_unit"] + ")",
            y="Loading (" + d["loading_unit"] + ")",
            rows=rows,
        )
    prop = app.get(source, "property")
    require(
        prop["name"] == "geometric_pore_size_distribution",
        "Expected a PSD property or an isotherm dataset.",
    )
    uri = prop["provenance"]["parameters"].get("distribution_uri")
    require(uri, "Archived PSD lacks bin coordinates. Recompute the PSD.", "VALIDATION_FAILED")
    table = app.resource(uri)["rows"]
    require(
        table and [v[3] for v in table] == prop["value"],
        "PSD metadata mismatch.",
        "VALIDATION_FAILED",
    )
    return dict(
        title="Geometric PSD",
        x="Diameter (angstrom)",
        y="Derivative (1/angstrom)",
        rows=[[v[0], v[3], None] for v in table],
        source_uri=uri,
    )


def plot(app, source, log_x=False):
    try:
        from matplotlib.figure import Figure
    except ImportError:
        raise Fault("CAPABILITY_UNAVAILABLE", "Install the plot extra.")
    table = series(app, source)
    x, y, err = zip(*table["rows"])
    require(not log_x or min(x) > 0, "Log scale requires positive coordinates.")
    fig = Figure(figsize=(7, 4), layout="constrained")
    ax = fig.subplots()
    ax.set(
        title=table["title"],
        xlabel=table["x"],
        ylabel=table["y"],
        xscale="log" if log_x else "linear",
    )
    ax.plot(x, y, "o-" if source.startswith("iso_") else "-", color="#006e73")
    for px, py, e in table["rows"]:
        if e is not None:
            ax.errorbar(px, py, yerr=e, capsize=3, color="#006e73")
    ax.grid(alpha=0.2)
    buf = io.StringIO()
    fig.savefig(buf, format="svg")
    return dict(
        source_id=source,
        figure_uri=app.save(dict(mime_type="image/svg+xml", svg=buf.getvalue())),
        table_uri=app.save(dict(table, source_id=source)),
        points=sum(v is not None for v in y),
    )
