"""Match original CIF labels to symmetry-expanded sites. Never use the charge-stripped core model."""

from collections import Counter
from math import ceil, isfinite

from porous.modules.engines import Fault, require


def sites(app, sid, cutoff):
    from pymatgen.io.cif import CifParser

    m = app.get(sid, "structure_model")
    require(m["format"] == "cif", "Provide a CIF with explicit atom labels and type symbols.")
    raw = (app.base / sid / "original").read_text(encoding="utf-8-sig")
    try:
        parser = CifParser.from_str(raw)
        block = next(iter(parser.as_dict().values()))
        labels = block["_atom_site_label"]
        symbols = block["_atom_site_type_symbol"]
        structure = parser.parse_structures(primitive=False, on_error="raise")[0]
        counts = Counter(site.label for site in structure)
        require(
            structure.is_ordered
            and len(structure) == m["atom_count"]
            and len(labels) == len(set(labels)) == len(symbols)
            and set(counts) == set(labels),
            "Site correspondence ambiguous. Use ordered CIF with unique labels.",
            "VALIDATION_FAILED",
        )
        values = block.get("_atom_site_charge", [])
        charges = [float(v) for v in values if v not in ("?", ".", "")]
        require(all(map(isfinite, charges)), "Non-finite site charge")
        complete = len(values) == len(charges) == len(labels)
        total = sum(q * counts[label] for label, q in zip(labels, charges)) if complete else None
        state = (
            "missing"
            if not values
            else "partial"
            if not complete
            else "all_zero"
            if not any(charges)
            else "neutral"
            if abs(total) < 1e-4
            else "non_neutral"
        )
        cells = [
            max(1, ceil(2 * cutoff * x - 1e-10))
            for x in structure.lattice.reciprocal_lattice_crystallographic.abc
        ]
        rows = [
            dict(
                label=label,
                element=symbol,
                count=counts[label],
                position=[float(block["_atom_site_fract_" + axis][i]) for axis in "xyz"],
                charge=charges[i] if complete else None,
            )
            for i, (label, symbol) in enumerate(zip(labels, symbols))
        ]
        return dict(
            state=state,
            total_charge_e=total,
            unit_cells=cells,
            sites=rows,
            cutoff_angstrom=cutoff,
            atom_count=len(structure),
        ), raw
    except (ValueError, TypeError, KeyError, IndexError, OverflowError) as exc:
        raise Fault(
            "VALIDATION_FAILED",
            "Invalid CIF labels, coordinates or partial charges.",
            "Provide explicit numeric coordinates and site types.",
        ) from exc


def eqeq_info():
    import importlib.util

    from .util.common import digest

    if not importlib.util.find_spec("openbabel"):
        raise Fault(
            "CAPABILITY_UNAVAILABLE",
            "Open Babel EQeq is missing.",
            "Install openbabel-wheel with EQeq.",
        )
    from pathlib import Path

    from openbabel import _openbabel
    from openbabel import openbabel as ob

    require(ob.OBChargeModel.FindType("eqeq"), "Open Babel lacks EQeq.", "CAPABILITY_UNAVAILABLE")
    return dict(name="openbabel_eqeq", version=ob.OBReleaseVersion()), digest(
        Path(_openbabel.__file__).read_bytes()
    )


def plan_assignment(app, args):
    sid = args["structure_model_id"]
    app.get(sid, "structure_model")
    require(
        args["method"] == "eqeq",
        "No verified site assignment for this backend.",
        "CAPABILITY_UNAVAILABLE",
        "Select eqeq explicitly or supply a charged CIF.",
    )
    engine, sha = eqeq_info()
    report, raw = sites(app, sid, 1)
    require(
        report["state"] in ("missing", "all_zero"),
        "Existing charges conflict with assignment. Review the source first.",
        "VALIDATION_FAILED",
    )
    require(
        len(report["sites"]) == report["atom_count"] <= 1000,
        "Use an ordered P1 CIF with unique labels and at most 1000 atoms.",
        "VALIDATION_FAILED",
    )
    uri = app.save(dict(cif=raw, sites=report["sites"]))
    return dict(
        engine=engine,
        executable_sha256=sha,
        input_uri=uri,
        parameters=dict(args, target_charge_e=0, tolerance_e=1e-4, timeout_s=90),
        template=None,
        unit_cells=[1, 1, 1],
        budget=dict(backend="local_cpu", concurrency=1, max_engine_seconds=90),
        rationale="Open Babel EQeq, neutral ordered cell only. Validate transferability separately.",
        stages=[dict(id="eqeq", method="EQeq")],
    ), None


def calculate(raw, rows):
    import math

    import numpy as np
    from openbabel import openbabel as ob
    from pymatgen.io.cif import CifParser

    m = ob.OBMol()
    c = ob.OBConversion()
    require(
        c.SetInFormat("cif") and c.ReadString(m, raw) and m.NumAtoms() == len(rows),
        "Ambiguous EQeq input.",
        "VALIDATION_FAILED",
    )
    parser = CifParser.from_str(raw)
    lattice = parser.parse_structures(primitive=False, on_error="raise")[0].lattice
    for a, row in zip(ob.OBMolAtomIter(m), rows, strict=True):
        frac = lattice.get_fractional_coords([a.GetX(), a.GetY(), a.GetZ()])
        d = frac - row["position"]
        require(
            ob.GetSymbol(a.GetAtomicNum()) == row["element"] and np.max(abs(d - np.rint(d))) < 1e-5,
            "EQeq changed site order or position.",
            "VALIDATION_FAILED",
        )
    model = ob.OBChargeModel.FindType("eqeq")
    require(model.ComputeCharges(m), "EQeq failed. Check element coverage.", "ENGINE_FAILED")
    charges = list(model.GetPartialCharges())
    require(
        len(charges) == len(rows)
        and all(map(math.isfinite, charges))
        and any(charges)
        and abs(sum(charges)) < 1e-4,
        "Invalid or non-neutral EQeq result.",
        "VALIDATION_FAILED",
    )
    from pymatgen.io.cif import CifFile

    key = "_atom_site_charge"
    blocks = CifFile.from_str(raw).data
    require(len(blocks) == 1, "Provide a single CIF block.")
    original = next(iter(blocks.values()))
    original.data[key] = [str(x) for x in charges]
    loop = next(loop for loop in original.loops if "_atom_site_label" in loop)
    if key not in loop:
        loop.append(key)
    return str(original) + "\n", dict(zip((r["label"] for r in rows), charges, strict=True))


def execute_assignment(app, jid, plan, bundle, result):

    from .util.common import digest
    from .util.worker import persist

    step = result["steps"][0]
    require(
        digest_bytes(bundle) == plan["input_uri"].split("/")[-1]
        and eqeq_info()[1] == plan["executable_sha256"],
        "Assignment inputs changed.",
        "CONFIRMATION_REQUIRED",
    )
    if not persist(app, jid, result, "EQeq", 0):
        return
    try:
        import json
        import subprocess
        import sys
        from pathlib import Path

        proc = subprocess.run(
            [
                sys.executable,
                "-c",
                "import runpy,sys;sys.path.insert(0,sys.argv[1]);runpy.run_module('porous.modules.charges',run_name='__main__')",
                str(Path(__file__).resolve().parents[2]),
            ],
            input=json.dumps(bundle),
            capture_output=True,
            text=True,
            timeout=plan["parameters"]["timeout_s"],
        )
        require(proc.returncode == 0, proc.stderr[-400:] or "EQeq failed.", "ENGINE_FAILED")
        raw, charges = json.loads(proc.stdout)
        parent = plan["parameters"]["structure_model_id"]
        original = app.get(parent, "structure_model")
        family = app.get(original["material_id"], "material")["material_class"]
        wd = app.base / jid
        wd.mkdir()
        from . import engines

        source = wd / "source"
        source.write_text(raw)
        info = engines.worker(wd, "register", source, format="cif", target=str(wd / "model.cif"))
        sid = "stm_" + digest(("cif\n" + raw.strip()).encode())
        new = app.store_model(
            sid, original["material_id"], "cif", raw.encode(), wd, info, family, [], parent
        )
        sid = new["structure_model_id"]
        report, _ = sites(app, sid, 1)
        require(
            report["state"] == "neutral"
            and {row["label"]: row["charge"] for row in report["sites"]} == charges,
            "Charge round-trip failed.",
            "VALIDATION_FAILED",
        )
        step.update(
            state="succeeded",
            raw_uri=app.save(charges),
            result=dict(
                structure_model_id=sid,
                parent_id=parent,
                method="EQeq",
                sites=len(charges),
                total_charge_e=report["total_charge_e"],
                tolerance_e=1e-4,
            ),
        )
    except (Fault, ValueError, KeyError, subprocess.TimeoutExpired) as e:
        step.update(
            state="failed",
            reason=str(e)[:400],
            code=e.data["code"] if isinstance(e, Fault) else "ENGINE_FAILED",
        )
    persist(app, jid, result, "", 1, final=True)


def digest_bytes(bundle):
    from .util.common import digest, dump

    return digest(dump(bundle).encode())


if __name__ == "__main__":
    import json
    import sys

    b = json.load(sys.stdin)
    print(json.dumps(calculate(b["cif"], b["sites"])))
