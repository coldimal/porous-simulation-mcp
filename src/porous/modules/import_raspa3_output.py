"""Single-system RASPA3 text format. JSON alone omits loading statistics in 3.0.28."""

import math
import re

from porous.modules.catalog import workspace_file
from porous.modules.engines import Fault, require
from porous.modules.util.common import digest, ensure_finite

NUM = r"([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][-+]?\d+)?)"
PAIR = NUM + r"\s+\+/-\s+" + NUM
R = 0.00831446261815324  # kJ/(mol K)
STP = 22.413969545  # cm³/mmol, ideal gas 273.15 K, 101325 Pa


def must(value, reason):
    require(
        value,
        reason,
        "VALIDATION_FAILED",
        "Use a complete, single-component RASPA3 text output with compatible fields.",
    )


def measure(pair, unit, factor=1.0):
    value, err = map(float, pair)
    must(math.isfinite(value) and math.isfinite(err) and err >= 0, "Invalid statistic")
    return dict(
        value=value * factor, unit=unit, uncertainty=dict(type="ci95", value=err * abs(factor))
    )


def loading(text, label):
    def value(unit, required=True):
        match = re.search(
            re.escape(label) + r" loading average\s+" + PAIR + r"\s+\[" + re.escape(unit) + r"\]",
            text,
        )
        must(match or not required, "Missing loading for " + unit)
        return match.groups() if match else None

    raw = value("mol/kg-framework")
    result = {
        u: measure(raw, u, scale) for u, scale in [("mmol/g", 1), ("mol/kg", 1), ("cm3_stp/g", STP)]
    }
    for name, unit in [("mg/g-framework", "mg/g"), ("molecules/uc", "molecules/unit_cell")]:
        pair = value(name, False)
        if pair:
            result[unit] = measure(pair, unit)
        else:
            result[unit] = dict(unavailable="Missing native " + name + " or conversion basis.")
    return result


def parse(text):
    def field(pattern, cast=float):
        m = re.search(pattern, text, re.M)
        must(m, "Missing or invalid field: " + pattern[:48])
        return cast(m[1])

    must(
        text.count("Simulation finished!") == 1
        and len(re.findall(r"^Temperature:", text, re.M)) == 1
        and not re.search(r"^Component [1-9]\d* \[|^Framework [1-9]\d* \[", text, re.M),
        "Incomplete or multiple runs, frameworks or components.",
    )
    version = field(r"^RASPA (3\.\d+\.\d+)", str)
    must(version == "3.0.28", "Unverified RASPA3 text format " + version)
    temp = field(r"^Temperature:\s+" + NUM + r" \[K\]")
    pressure = field(r"^Pressure:\s+" + NUM + r" \[Pa\]")
    gas = field(r"^Component 0 \[([^\]\n]+)\]", str)
    framework = field(r"^Framework 0 \[([^\]\n]+)\]", str)
    cycles = field(r"Final state after (\d+) cycles", int)
    seed = field(r"Random seed: (\d+)", int)
    must(temp > 0 and pressure >= 0 and cycles > 0, "Invalid thermodynamic state or sampling")
    result = dict(
        engine=dict(name="raspa3", version=version),
        conditions=dict(
            temperature_k=temp, pressure_pa=pressure, adsorbate=gas, framework=framework
        ),
        cycles=cycles,
        seed=seed,
    )
    if gas == "He" and "Average Rosenbluth weight:" in text and not pressure:
        must(
            re.search(r"Excess loading average\s+" + PAIR + r"\s+\[mg/g-framework\]\s*$", text),
            "Truncated Widom output",
        )
        match = re.search(r"Average Rosenbluth weight:\s+" + PAIR, text)
        must(match, "Missing Widom estimate")
        result.update(method="Widom", helium=measure(match.groups(), "1"))
        must(result["helium"]["value"] > 0, "Nonpositive helium estimate")
        ensure_finite(result)
        return result
    must(pressure > 0 and re.search(r"Swappable:\s+true", text), "Expected a GCMC run")
    must(
        re.search(r"Excess loading average\s+" + PAIR + r"\s+\[mg/g-framework\]\s*$", text),
        "Truncated final statistics",
    )
    result.update(
        method="GCMC",
        basis="framework mass, crystallographic unit cell, ideal STP 273.15 K 101325 Pa",
        absolute=loading(text, "Abs."),
        excess=loading(text, "Excess"),
        helium_fraction=field(r"^Helium void fraction:\s+" + NUM),
        bulk_density_kg_m3=field(r"Bulk fluid density:\s+" + NUM),
        density_source="RASPA3 bulk fluid density (EOS)",
        uncertainty_basis="RASPA3 block 95% interval half-width, conditional on input parameters",
    )
    q = re.search(
        r"Enthalpy of adsorption:\s+" + PAIR + r"\s+\[K\]\s+" + PAIR + r"\s+\[kJ/mol\]", text
    )
    result["qst"] = (
        dict(
            **measure(q.groups()[2:], "kJ/mol", -1),
            method="GCMC fluctuation, Qst = -ΔHads",
            delta_h_ads_kj_mol=float(q[3]),
        )
        if q
        else dict(unavailable="No finite adsorption enthalpy.")
    )
    energy = re.search(
        r"Framework-molecule energy/k[^\n]+0-0 [^\n]+:\s*\n"
        r"(?:[ \t-]*\n|[ \t]*Block\[[ 0-9]+\][^\n]*\n)*"
        r"[ \t]+Average\s+" + PAIR + r"\s+\[K\]",
        text,
    )
    result["interaction"] = (
        dict(
            **measure(energy.groups(), "kJ/mol", R),
            basis="per mole of simulation boxes",
            method="framework-molecule energy/kB × R",
        )
        if energy
        else dict(unavailable="No finite framework-molecule energy breakdown.")
    )
    ensure_finite(result)
    return result


def verify_cutoffs(text, expected):
    for key in ("Framework-Molecule VDW", "Molecule-Molecule VDW", "Coulomb"):
        values = re.findall(r"(?m)^[ \t]*Cutoff " + re.escape(key) + r":[ \t]*(\S*)", text)
        must(
            values
            and all(
                re.fullmatch(NUM, v) and math.isfinite(float(v)) and abs(float(v) - expected) < 1e-5
                for v in values
            ),
            "Engine cutoff mismatch: " + key,
        )


def verify(text, result, simulation, report):
    system = simulation["Systems"][0]
    c = result["conditions"]
    engine_atoms = re.search(r"number Of Atoms:\s+(\d+)", text)
    must(
        engine_atoms and int(engine_atoms[1]) == report["atom_count"],
        "Symmetry-expanded atom count mismatch",
    )
    must(
        result["cycles"] == simulation["NumberOfCycles"]
        and result["seed"] == simulation["RandomSeed"]
        and ("adsorbates" in c or c["adsorbate"] == simulation["Components"][0]["Name"])
        and math.isclose(c["temperature_k"], system["ExternalTemperature"], rel_tol=1e-5)
        and math.isclose(c.get("pressure_pa", 0), system.get("ExternalPressure", 0), rel_tol=1e-5),
        "Output conditions differ from prepared input.",
    )
    if "HeliumVoidFraction" in system:
        must(
            math.isclose(result["helium_fraction"], system["HeliumVoidFraction"], rel_tol=1e-5),
            "Incorrect helium fraction.",
        )
    verify_cutoffs(text, report["cutoff_angstrom"])
    framework = text.split("Framework 0 [", 1)[1].split("Component 0 [", 1)[0]
    positions = re.findall(
        r"^\s*\d+:\s+(\S+)\s+position\s+"
        + NUM
        + r"\s+"
        + NUM
        + r"\s+"
        + NUM
        + r", charge\s+"
        + NUM,
        framework,
        re.M,
    )
    must(len(positions) == len(report["sites"]), "Engine did not preserve site count")
    for (name, x, y, z, q), site in zip(positions, report["sites"]):
        must(
            name == site["type"]
            and abs(float(q) - site["effective_charge"]) < 1e-5
            and all(abs(float(a) - b) < 1e-5 for a, b in zip((x, y, z), site["position"])),
            "Engine changed atom type, coordinates or charge for " + name,
        )


def read_output(app, path):
    raw = workspace_file(app, path).read_bytes()
    try:
        result = parse(raw.decode("utf-8"))
    except UnicodeError as exc:
        raise Fault("VALIDATION_FAILED", "Expected UTF-8 RASPA3 text.") from exc
    return dict(
        result=result,
        source=dict(
            path=path,
            sha256=digest(raw),
            warning="Imported output. Check helium fraction and model provenance before using excess loading.",
        ),
    )


def metadata(raw, sim, md=False):
    def field(pattern, cast):
        m = re.search(pattern, raw, re.M)
        must(m, "Missing simulation metadata: " + pattern)
        return cast(m[1])

    must(
        raw.count("Simulation finished!") == 1 and field(r"^RASPA (\S+)", str) == "3.0.28",
        "Unverified or incomplete output",
    )
    gas = field(r"^Component 0 \[([^\]]+)\]", str)
    cycles = field(
        r"^Current cycle: \d+ out of (\d+)" if md else r"Final state after (\d+) cycles", int
    )
    return dict(
        engine=dict(name="raspa3", version="3.0.28"),
        seed=field(r"^Random seed:\s+(\d+)", int),
        cycles=cycles,
        conditions=dict(
            temperature_k=field(r"^Temperature:\s+" + NUM + r"\s+\[K\]", float),
            pressure_pa=field(r"^Pressure:\s+" + NUM + r"\s+\[Pa\]", float),
            adsorbate=gas,
        ),
    )
