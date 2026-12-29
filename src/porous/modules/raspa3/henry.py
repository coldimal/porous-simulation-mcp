"""Dilute adsorption via explicit temperature offsets, using mol/kg/Pa."""

import math
import re

from ..engines import require
from .import_raspa3_output import PAIR, R, measure, metadata, must

DESCRIPTION = "Widom Henry coefficient at T. Optional symmetric temperature offsets estimate Qst by a van't Hoff finite difference."
TASK = "widom_henry"


def validate(a):
    t = a["conditions"]["temperature_k"]
    require(a.get("delta_k", 0) < t, "Temperature offsets must keep T positive.")


def stages(p, cells, options):
    from .gcmc import simulation

    t = p["conditions"]["temperature_k"]
    gas = p["conditions"]["adsorbates"][0]["name"]
    delta = options.get("delta_k")
    out = []
    for i, temp in enumerate([t, t - delta, t + delta] if delta else [t]):
        sim = simulation(
            dict(p, helium=dict(cycles=p["cycles"], temperature_k=temp)), cells, gas, i
        )
        sim["Components"][0]["Name"] = gas
        sim["NumberOfInitializationCycles"] = p["initialization_cycles"]
        out.append(
            dict(id=["target", "cold", "hot"][i], method="henry", simulation=sim, depends_on=[])
        )
    return out


def parse(raw, sim, path, options, app):
    out = metadata(raw, sim)
    match = re.search(r"Average Henry coefficient:\s+" + PAIR + r"\s+\[mol/kg/Pa\]", raw)
    must(match and float(match[1]) > 0, "Missing or nonpositive Henry coefficient")
    return dict(out, henry=measure(match.groups(), "mol/kg/Pa"))


def finalize(result):
    steps = result["steps"]
    if len(steps) != 3 or not steps[0].get("result"):
        return
    target, a, b = [s.get("result", {}) for s in steps]
    if not a or not b:
        target["qst_zero"] = dict(unavailable="Incomplete temperature pair.")
        return
    cold, hot = a["henry"], b["henry"]
    if any(x["value"] <= x["uncertainty"]["value"] for x in (cold, hot)):
        target["qst_zero"] = dict(unavailable="Henry interval includes zero.")
        steps[0].update(state="partial", reason="Unresolved Henry coefficient.")
        return
    scale = R / (1 / a["conditions"]["temperature_k"] - 1 / b["conditions"]["temperature_k"])
    target["qst_zero"] = dict(
        value=scale * math.log(cold["value"] / hot["value"]),
        unit="kJ/mol",
        method="Estimate R d ln(Kp)/d(1/T), positive for exothermic adsorption. Finite temperature interval.",
        uncertainty=dict(
            type="approximate_ci95_independent_seeds_excludes_discretization",
            value=scale
            * math.hypot(*(x["uncertainty"]["value"] / x["value"] for x in (cold, hot))),
        ),
    )


def inputs(base):
    from porous.contracts import num

    return dict(base, delta_k=num("Half width K for heat estimate", 0.001, 1000)), base
