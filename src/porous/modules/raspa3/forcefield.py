"""Explicit rigid-molecule models for the RASPA3 Lennard-Jones adapter."""

import json
import re
from math import isfinite

from porous.modules.catalog import HE_SOURCE, workspace_file
from porous.modules.engines import Fault, require
from porous.modules.util.common import ensure_finite


def read_model(app, spec, gas, guests=(), probe=False):
    helium = probe and gas == "He"
    require(
        re.fullmatch(r"[A-Za-z][A-Za-z0-9_+-]{0,47}", gas)
        and (helium or gas.lower() not in {"simulation", "force_field", "previous", "he", "guest_sites"}),
        "Use a safe molecule file stem. He is reserved for the probe.",
    )
    if isinstance(spec, str):
        from ..catalog import guest_sites, packaged

        ff = packaged(spec, "force_field.json")
        if not helium:
            molecule = packaged(spec, gas + ".json")
    else:
        require(spec["units"] == "K,angstrom,e,amu,Pa", "Declare RASPA3 units.")
        ff = workspace_file(app, spec["force_field_file"])
        if not helium:
            filename = spec.get("molecule_files", {}).get(gas, spec.get("molecule_file"))
            require(filename, "Missing definition for " + gas)
            molecule = workspace_file(app, filename)
    force = json.loads(ff.read_text())
    if isinstance(spec, str):
        for name, extension in guest_sites(spec).items():
            if name == gas or name in guests:
                for key in ("PseudoAtoms", "SelfInteractions"):
                    force[key].extend(extension[key])
    mol = add_helium(force) if helium else json.loads(molecule.read_text())
    require(
        isinstance(force, dict) and isinstance(mol, dict), "Model files must contain JSON objects."
    )
    require(
        set(force)
        <= {
            "PseudoAtoms",
            "SelfInteractions",
            "MixingRule",
            "TruncationMethod",
            "TailCorrections",
            "CutOffVDW",
            "CutOffCoulomb",
        }
        and set(mol)
        <= {
            "Type",
            "pseudoAtoms",
            "CriticalPressure",
            "CriticalTemperature",
            "AcentricFactor",
            "Source",
        },
        "Unsupported force-field or molecule option. Use rigid LJ definitions in native RASPA3 units.",
    )
    ensure_finite([force, mol])
    return force, mol


def add_helium(force):
    atoms = [a for a in force["PseudoAtoms"] if a["name"] == "He"]
    pairs = [a for a in force["SelfInteractions"] if a["name"] == "He"]
    if atoms or pairs:
        require(
            len(atoms) == len(pairs) == 1
            and atoms[0]["framework"] is False and atoms[0]["element"] == "He"
            and abs(atoms[0]["mass"] - 4.002602) < 0.001 and atoms[0]["charge"] == 0
            and pairs[0]["type"].lower() == "lennard-jones"
            and pairs[0]["parameters"] == [10.9, 2.64],
            "Incompatible He definition for He-10.9-2.64.",
        )
    else:
        force["PseudoAtoms"].append(
            dict(
                name="He",
                framework=False,
                print_to_output=True,
                element="He",
                print_as="He",
                mass=4.002602,
                charge=0.0,
                oxidationState=0,
            )
        )
        force["SelfInteractions"].append(
            dict(name="He", type="lennard-jones", parameters=[10.9, 2.64], source=HE_SOURCE)
        )
    return dict(
        Type="rigid",
        CriticalTemperature=5.1953,
        CriticalPressure=227460.0,
        AcentricFactor=-0.385,
        pseudoAtoms=[["He", [0.0, 0.0, 0.0]]],
    )


def number(x):
    return type(x) in (float, int) and isfinite(x)


def validate(force, mol, scheme, report):
    require(
        force["MixingRule"] == "Lorentz-Berthelot"
        and not force.get("BinaryInteractions")
        and not force.get("CrossInteractions"),
        "Only Lorentz-Berthelot without pair overrides is supported.",
    )
    atoms = {a["name"]: a for a in force["PseudoAtoms"]}
    pairs = {a["name"]: a for a in force["SelfInteractions"]}
    require(
        len(atoms) == len(force["PseudoAtoms"]) == len(pairs) == len(force["SelfInteractions"])
        and atoms.keys() == pairs.keys(),
        "Missing or duplicate atom or interaction type.",
    )
    for name, a in atoms.items():
        lj = pairs[name]
        virtual = (
            name == "N_com" and a["framework"] is False and a["element"] == "N"
            and a["mass"] == 0 and a["charge"] == 0.81
            and lj["type"].lower() == "none" and lj["parameters"] == [0, 1]
        )
        require(
            (virtual or lj["type"].lower() == "lennard-jones")
            and len(lj["parameters"]) == 2
            and all(number(v) and v >= 0 for v in lj["parameters"])
            and number(a["mass"])
            and (virtual or a["mass"] > 0)
            and number(a["charge"])
            and type(a["framework"]) is bool,
            "Invalid LJ parameters, mass or charge for " + name,
        )
    require(
        mol["Type"].lower() == "rigid"
        and mol["pseudoAtoms"]
        and all(
            number(mol[key]) and mol[key] > 0 for key in ("CriticalPressure", "CriticalTemperature")
        )
        and number(mol["AcentricFactor"]),
        "Supply a rigid molecule and its EOS constants.",
    )
    guest_charge = guest_mass = 0
    for name, xyz in mol["pseudoAtoms"]:
        require(
            name in atoms
            and not atoms[name]["framework"]
            and len(xyz) == 3
            and all(map(number, xyz)),
            "Unknown or invalid guest site: " + name,
        )
        guest_charge += atoms[name]["charge"]
        guest_mass += atoms[name]["mass"]
    require(guest_mass > 0, "Guest must have positive molecular mass.")
    require(abs(guest_charge) < 1e-6, "Guest must be neutral.")
    total = 0
    for row in report["sites"]:
        label = row["label"]
        key = label if label in atoms else re.split(r"\d", label)[0]
        require(
            key in atoms and atoms[key]["framework"] and atoms[key]["element"] == row["element"],
            "Missing or mismatched framework type: " + label,
            "VALIDATION_FAILED",
            "Match CIF labels to force-field atom types. Do not guess assignments.",
        )
        row["type"] = key
        row["effective_charge"] = row["charge"] if scheme == "cif" else atoms[key]["charge"]
        total += row["effective_charge"] * row["count"]
    require(abs(total) < 1e-4, "Non-neutral expanded cell.", "VALIDATION_FAILED")
    report.update(
        effective_charge_e=total,
        scheme=scheme,
        charge_source="force_field" if scheme == "pseudo_atoms" else "cif",
        cif_charge_state=report["state"],
        effective_all_zero=all(row["effective_charge"] == 0 for row in report["sites"]),
    )


def load(app, params, gas, report, probe=False):
    try:
        guests = {g["name"] for g in params.get("conditions", {}).get("adsorbates", [])}
        ff, molecule = read_model(app, params["force_field"], gas, guests | {gas}, probe)
        validate(ff, molecule, params["charge_scheme"], report)
        cutoff = float(params["cutoff_angstrom"])
        ff.update(CutOffVDW=cutoff, CutOffCoulomb=cutoff)
        return ff, molecule
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, OSError) as exc:
        raise Fault(
            "INVALID_ARGUMENT",
            "Invalid RASPA3 definition: " + str(exc)[:120],
            "Check atom definitions, charges, mixing rule, rigid coordinates and units.",
        ) from exc
