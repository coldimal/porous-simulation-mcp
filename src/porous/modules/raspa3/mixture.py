"""Single state point. Selectivity is defined using absolute molar loading."""

import math
import re

from ..engines import require
from .import_raspa3_output import NUM, loading, metadata, must

TASK = "mixture_gcmc"
DESCRIPTION = "Prepare one mixture GCMC point. For equilibrium selectivity include direction [numerator,denominator]. Absolute loadings determine selectivity."


def validate(a):
    gases = a["conditions"]["adsorbates"]
    names = {g["name"] for g in gases}
    require(
        len(names) == len(gases) and set(a.get("direction", [])) <= names,
        "Use unique molecules and a matching selectivity pair.",
    )
    require(
        abs(sum(g["mole_fraction"] for g in gases) - 1) < 1e-9, "Mole fractions must sum to one."
    )
    require(
        ("helium" in a) == (a["loading_kind"] != "absolute"),
        "Supply helium only for excess or both.",
    )
    require(
        isinstance(a["force_field"], str) or "molecule_files" in a["force_field"],
        "Provide one molecule file per gas.",
    )


def stages(p, cells, options):
    from .gcmc import pascal, simulation

    gases = p["conditions"]["adsorbates"]
    pressure = pascal(options["pressure"])
    sim = simulation(dict(p, mode="independent"), cells, gases[0]["name"], 1, pressure)
    sim["Components"] = [
        dict(sim["Components"][0], Name=g["name"], MolFraction=g["mole_fraction"]) for g in gases
    ]
    return [dict(id="mix", method="mixture", simulation=sim, pressure_pa=pressure, depends_on=[])]


def selectivity(values, direction):
    a, b = (values[g] for g in direction)
    q, r = (x["absolute"]["mmol/g"] for x in (a, b))
    meta = dict(
        direction=direction,
        basis="absolute molar loading",
        gas_fractions={g: row["fraction"] for g, row in values.items()},
        formula="S(A/B)=(q_abs(A)/q_abs(B))/(y(A)/y(B))",
        unit="1",
        uncertainty="Unavailable without paired block statistics",
    )
    width = (r.get("uncertainty") or {}).get("value")
    if r["value"] <= 0 or (width is not None and r["value"] <= width):
        return dict(meta, status="unavailable", unavailable="Denominator not resolved above zero.")
    return dict(meta, status="ok", value=q["value"] / r["value"] * b["fraction"] / a["fraction"])


def parse(raw, sim, path, options, app):
    out = metadata(raw, sim)
    y = {g["Name"]: g["MolFraction"] for g in sim["Components"]}
    found = re.findall(
        r"^Component \d+ \[([^\]]+)\](?:(?!^Component ).)*?Mol-fraction:\s+" + NUM, raw, re.M | re.S
    )
    must(
        len(found) == len(y)
        and {n for n, _ in found} == set(y)
        and all(math.isclose(y[n], float(v), rel_tol=1e-5) for n, v in found),
        "Gas composition changed.",
    )
    rows = {}
    parts = re.split(r"^Component \d+ \(([^)]+)\)\s*$", raw, flags=re.M)
    for name, block in zip(parts[1::2], parts[2::2]):
        if "Abs. loading average" not in block:
            continue
        must(name in y and name not in rows, "Unexpected or duplicate gas.")
        rows[name] = dict(fraction=y[name], absolute=loading(block, "Abs."))
        if "HeliumVoidFraction" in sim["Systems"][0]:
            rows[name]["excess"] = loading(block, "Excess")
            h = re.search(r"Helium void fraction:\s+" + NUM, raw)
            must(h, "Missing He fraction")
            out["helium_fraction"] = float(h[1])
    must(rows.keys() == y.keys(), "Missing gas loading")
    out["conditions"].pop("adsorbate")
    out["conditions"]["adsorbates"] = y
    if "direction" in options:
        out["selectivity"] = selectivity(rows, options["direction"])
    return dict(out, components=rows)


def inputs(base):
    from ..registry import SINGLE, STRING, multi_conditions

    fields = dict(
        SINGLE,
        conditions=multi_conditions(),
        direction=dict(type="array", items=STRING, minItems=2, maxItems=2, uniqueItems=True),
    )
    return fields, [*base, "pressure", "loading_kind"]
