"""Evidence attached to a proposal and independently recomputed on real plans."""

import json
import math

from porous.modules.catalog import DATA
from porous.modules.raspa3.gcmc import pascal


def library():
    return json.loads((DATA / "recommendations.json").read_text())


def review(p, origins=None):
    db = library()
    card = db["structures"].get(p.get("structure_model_id"), {})
    risks = [card.get("risk", "Validate each site before transferring parameters to a new structure. A name match is insufficient.")]
    conditions = p.get("conditions", {})
    fractions = {g["name"]: g["mole_fraction"] for g in conditions.get("adsorbates", [])}
    if isinstance(p.get("force_field"), str):
        from porous.modules.catalog import guest_sites

        for gas, site in guest_sites().items():
            if gas in fractions:
                risks.append(site["scope"])
    level = "exploratory"
    warning = card.get("warning")
    if (
        warning
        and p.get("force_field") == card["model"]
        and p.get("charge_scheme") == card["charge_scheme"]
        and conditions.get("temperature_k") == warning["temperature_k"]
        and "pressure" in p
        and math.isclose(pascal(p["pressure"]), warning["pressure_pa"])
        and fractions.keys() == warning["fractions"].keys()
        and all(math.isclose(v, warning["fractions"][k]) for k, v in fractions.items())
    ):
        level = "diagnostic"
        risks.append(warning["risk"])
    risks.append("Approval covers settings only. Check convergence and uncertainty against independent controls.")
    return dict(
        version=db["version"],
        level=level,
        risks=risks,
        material=card.get("material"),
        reference=card.get("reference"),
        proposed_by={
            k: ("caller_unverified" if v == "explicit" else v) for k, v in (origins or {}).items()
        },
    )


def review_plan(plan):
    return review(plan["parameters"], plan.get("parameter_sources"))
