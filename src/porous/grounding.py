"""Bind explicitly labelled measurements to read-only MCP operations.

This restricted input grammar never reads a structure, task manifest or answer key.
"""

import itertools
import json
import math
import re
from dataclasses import dataclass

VECTOR = r"(\[[^][]+\])"
SEP = r"\s*(?:=|:|are|of|is)?\s*"
ANG = r"(?:Å|angstroms?)"
NUMBER = r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)"


@dataclass(frozen=True)
class Action:
    tool: str
    arguments: dict
    field: str
    unit: str
    description: str


def unique(pattern, text):
    values = re.findall(pattern, text, re.IGNORECASE)
    if len(values) > 1:
        raise ValueError("Ambiguous measurement")
    return values[0] if values else None


def vector(label, text):
    raw = unique(label + SEP + VECTOR, text)
    if raw is None:
        raise ValueError("Missing labelled array")
    values = json.loads(raw)
    if not values or any(
        type(v) not in (float, int) or not math.isfinite(v) for v in values
    ):
        raise ValueError("Expected finite measurements")
    return values


def cell(text):
    edge = unique(r"\b(?:edge|side|a)" + SEP + NUMBER + r"\s*" + ANG, text)
    if edge and re.search(r"lengths|angles", text, re.IGNORECASE):
        raise ValueError("Conflicting cell specifications")
    if edge and re.search(r"\bcubic\b", text, re.IGNORECASE):
        args = {"lengths": [float(edge)] * 3, "angles": [90] * 3}
    else:
        args = {
            "lengths": vector(r"\blengths(?:\s+a,\s*b,\s*c)?\s*\(" + ANG + r"\)", text),
            "angles": vector(
                r"\bangles(?:\s*alpha,\s*beta,\s*gamma)?\s*\((?:degrees?|°)\)", text
            ),
        }
    fields = {}
    if re.search(r"\bvolume\b", text, re.IGNORECASE):
        fields["cell_volume"] = ("volume_A3", "Å³", "volume of the unit cell")
    if re.search(r"\bcutoff\b", text, re.IGNORECASE):
        r = unique(r"\bcutoff" + SEP + NUMBER + r"\s*" + ANG, text)
        if not r:
            raise ValueError("Cutoff in angstrom required")
        args["cutoff"] = float(r)
        fields["supercell_repeats"] = (
            "repeats",
            "integer triplet",
            "minimum repeats along the three cell axes",
        )
    if re.search(r"\bhkl\b", text, re.IGNORECASE):
        args["hkl"] = vector(r"\bhkl", text)
        w = unique(r"\bwavelength" + SEP + NUMBER + r"\s*" + ANG, text)
        if w:
            args["wavelength"] = float(w)
            fields["bragg_angle"] = (
                "two_theta_deg",
                "degrees",
                "first order diffraction angle 2 theta",
            )
        elif re.search("wavelength|2θ|two.theta", text, re.IGNORECASE):
            raise ValueError("Wavelength in angstrom required")
        if re.search(r"d.spacing|interplanar", text, re.IGNORECASE):
            fields["plane_spacing"] = ("d_A", "Å", "interplanar spacing")
    return {k: Action("cell_metrics", args, *items) for k, items in fields.items()}


def binary(text):
    gas = r"([A-Za-z][A-Za-z0-9_-]*)"
    names = unique(
        r"(?:\bbinary\s+|\b(?:columns|species)" + SEP + r"\[)" + gas + r"\s*,\s*" + gas,
        text,
    )
    order = unique(r"\bselectivity" + SEP + gas + r"\s*/\s*" + gas, text)
    if not names or not order or len(set(names)) != 2 or set(names) != set(order):
        raise ValueError("Need the input ordering and a directed ratio")
    if not re.search(r"\]\s*mmol/g\b", text, re.IGNORECASE):
        raise ValueError("Loadings in mmol/g required")
    return {
        "species": list(names),
        "direction": list(order),
        "fractions": vector(r"\bmole fractions", text),
        "loadings": vector(r"\babsolute (?:uptake|loadings)", text),
        "halfwidths": vector(r"\bhalf[ -]?widths?", text),
    }


def henry(text):
    temps = unique(VECTOR + r"\s*K\b", text)
    if not temps or not re.search(
        r"mol(?:/kg/Pa|\s+kg\^-1\s+Pa\^-1)", text, re.IGNORECASE
    ):
        raise ValueError("Require kelvin and pressure-based coefficients")
    args = {
        "temperatures": vector("", temps),
        "coefficients": vector(r"\bHenry coefficients?", text),
        "halfwidths": vector(r"\bhalf[ -]?widths?", text),
    }
    if any(len(x) != 2 for x in args.values()):
        raise ValueError("Expected two temperatures")
    if args["temperatures"][0] > args["temperatures"][1]:
        args = {k: list(reversed(v)) for k, v in args.items()}
    return args


def msd(text):
    return {
        "times": vector(r"\blags?\s*\(ps\)", text),
        "msd": vector(r"\btotal MSD\s*\((?:Å²|A\^2)\)", text),
        "counts": vector(r"\b(?:time )?origin counts", text),
    }


GOALS = {
    "affinity": "infinite dilution or low-pressure uptake slope",
    "heat": "zero coverage adsorption heat",
    "equilibrium_selectivity": "competitive mixture loading at equilibrium",
    "self_diffusion": "molecular displacements or mobility at fixed loading",
    "pore_geometry": "limiting aperture or largest traversable sphere",
    "pore_distribution": "histogram of local pore sizes",
    "surface_volume": "accessible area and volume",
    "diffraction": "powder diffraction pattern or peaks",
    "helium_void": "helium void fraction for excess adsorption",
    "working_capacity": "deliverable uptake across operating pressures",
}


def normalize(text):
    """Normalize literal labels only. Never translate quantities or change units."""
    text = text.translate(
        str.maketrans("，：（）［］－−₀₁₂₃₄₅₆₇₈₉", ",:()[]--0123456789")
    )
    for term, label in (
        ("立方晶胞", "cubic cell"),
        ("晶胞边长", "cell lengths"),
        ("边长", "edge"),
        ("晶胞角", "angles"),
        ("晶胞体积", "cell volume"),
        ("体积", "volume"),
        ("截断半径", "cutoff"),
        ("波长", "wavelength"),
        ("晶面指数", "hkl"),
        ("晶面间距", "interplanar"),
        ("选择性", "selectivity"),
        ("组分顺序", "species"),
        ("气相摩尔分数", "mole fractions"),
        ("绝对吸附量", "absolute loadings"),
        ("亨利系数", "Henry coefficients"),
        ("吸附热", "heat"),
        ("区间半宽", "half widths"),
        ("半宽", "half widths"),
        ("总均方位移", "total MSD"),
        ("滞后时间", "lags"),
        ("时间原点数", "origin counts"),
        ("自扩散", "self diffusion"),
        ("推荐方法", "recommend method"),
        ("为", "is"),
    ):
        text = text.replace(term, " " + label + " ")
    return re.sub(r"\(\s*度\s*\)", "(degrees)", text)


def acceptable(action):
    from jsonschema import Draft202012Validator

    from .modules.analysis import TOOLS

    a = action.arguments
    if not Draft202012Validator(TOOLS[action.tool]["inputSchema"]).is_valid(a):
        return False
    if action.tool == "binary_selectivity":
        return math.isclose(sum(a["fractions"]), 1, abs_tol=1e-9, rel_tol=0)
    if action.tool == "msd_fit":
        times = a["times"]
        return len(times) == len(a["msd"]) == len(a["counts"]) and all(
            b > a for a, b in itertools.pairwise(times)
        )
    if action.tool == "heat_from_henry":
        return a["temperatures"][1] - a["temperatures"][0] >= 1e-6
    if action.tool == "cell_metrics":
        x, y, z = (math.cos(math.radians(v)) for v in a["angles"])
        return 1 + 2 * x * y * z - x * x - y * y - z * z > 1e-10 and any(
            a.get("hkl", [1])
        )
    return False


def presentation(action, out):
    """Build a client-facing answer from structured MCP evidence, never model text."""
    value = extract(action, out)
    if value is None:
        return {
            "status": "needs_review",
            "error": out.get("error", "Missing requested field"),
        }
    result = {
        "tool": action.tool,
        "arguments": action.arguments,
        "field": action.field,
        "unit": action.unit,
        "value": value,
        "status": "unavailable" if value == "unavailable" else "reported",
    }
    if action.tool == "recommend_workflow":
        result["status"] = "suggested_method"
        result["review"] = (
            "Confirm the scientific goal and prerequisites. No calculation was submitted."
        )
    for field in (
        "unavailable",
        "uncertainty",
        "direction",
        "basis",
        "method",
        "window_ps",
        "sign_convention",
        "steps",
    ):
        if field in out:
            result[field] = out[field]
    return result


def actions(text):
    """Return compatible candidate calls only. No guessed units or absent arrays."""
    if not isinstance(text, str) or not text.strip() or len(text) > 4096:
        return {}
    text = normalize(text)
    try:
        if re.search(
            r"\b(?:choose|select|recommend|which)\b[^.?!]{0,65}\b(?:method|calculation|workflow|tool)\b",
            text,
            re.IGNORECASE,
        ):
            return {
                k: Action("recommend_workflow", {"goal": k}, "last_step", "label", v)
                for k, v in GOALS.items()
            }
        if re.search(
            r"(?i)(?:\bnm|\bpm\b|\bradians?\b|\bcm[²2]|\bmg/g|\bmol/g|\bkcal|\bJ/mol(?!/K)|\bexcess\b|过量吸附|\b2D\b|\b1D\b|\bmol/kg/bar|°C)",
            text,
        ):
            return {}
        options = {}
        if re.search(r"\b(?:cell|lattice|cubic)\b", text, re.IGNORECASE):
            options.update(cell(text))
        if re.search(r"\bselectivity\b", text, re.IGNORECASE):
            options["gas_selectivity"] = Action(
                "binary_selectivity",
                binary(text),
                "value",
                "1",
                "binary equilibrium selectivity in the requested direction",
            )
        if re.search(r"\bHenry\b", text, re.IGNORECASE) and re.search(
            r"\bheat\b", text, re.IGNORECASE
        ):
            options["zero_coverage_heat"] = Action(
                "heat_from_henry",
                henry(text),
                "value",
                "kJ/mol",
                "signed heat of adsorption",
            )
        if re.search(r"\bMSD\b", text, re.IGNORECASE) and re.search(
            "diffusion", text, re.IGNORECASE
        ):
            options["diffusivity"] = Action(
                "msd_fit",
                msd(text),
                "value",
                "m²/s",
                "three dimensional self diffusivity",
            )
        if len(options) != 1 or not acceptable(next(iter(options.values()))):
            return {}
        return options
    except (ValueError, OverflowError, RecursionError):
        return {}


def extract(action, out):
    """Keep the actual field and sign, including unresolved estimates."""
    if "error" in out:
        return None
    if action.field == "last_step":
        return (out.get("steps") or [None])[-1]
    if action.field in out:
        return out[action.field]
    if out.get("unavailable"):
        return "unavailable"
    return None
