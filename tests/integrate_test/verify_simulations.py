"""Local opt-in software checks, never benchmarks. Requires the RASPA3 examples."""

import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
import argparse

from porous.modules.catalog import example
from porous.service import App

ROOT = Path(__file__).resolve().parents[2]


def call(n, **kw):
    x = app.call(n, kw)
    d = x["structuredContent"]
    assert not x["isError"], d
    return d


def reg(path, fam):
    sid = call("register_structure", source=dict(kind="path", path=path), material_class_hint=fam)[
        "structure_model"
    ]["structure_model_id"]
    call("inspect_structure", structure_model_id=sid, rule_set="generic")
    return sid


def do(n, p, out=None):
    t = call(n, **p)
    j = t["job"]["job_id"]
    print(n, j, flush=True)
    kw = dict(job_id=j, confirmation_token=t["confirmation_token"], confirmed=True)
    call("submit_job", **kw)
    receipt = call("submit_job", **kw)
    assert receipt["already_submitted"]
    for i in range(600):
        time.sleep(1)
        a = call("get_job_result", job_id=j)
        if a["job"]["state"] not in ("queued", "running"):
            break
    (r / ((out or n) + ".json")).write_text(json.dumps(a, indent=2))
    print(
        a["job"]["state"], [(s.get("reason"), s.get("elapsed_s")) for s in a["steps"]], flush=True
    )
    assert a["job"]["state"] == "succeeded", a["job"]["progress"]
    return a


def reference():
    pressure = [dict(value=i, unit="bar") for i in (1, 2)]
    return dict(
        engine="raspa3",
        force_field="Cu-BTC",
        charge_scheme="cif",
        conditions=dict(temperature_k=298.0, adsorbates=[dict(name="CO2", mole_fraction=1.0)]),
        cycles=100,
        initialization_cycles=50,
        cutoff_angstrom=12.0,
        mode="sequential",
        seed=12345,
        pressures=pressure,
        capacity=pressure,
        helium=dict(probe="He-10.9-2.64", temperature_k=298.0, cycles=100),
        timeout_s=60,
    )


def params():
    p = reference()
    for k in ["capacity", "mode", "pressures", "helium"]:
        p.pop(k)
    p.update(pressure=dict(value=1, unit="bar"), loading_kind="absolute")
    return p


def base():
    p = params()
    p.pop("pressure")
    p.pop("loading_kind")
    p.update(
        structure_model_id=(r / "irmof.id").read_text(),
        force_field="IRMOF-1",
        charge_scheme="pseudo_atoms",
        conditions=dict(temperature_k=300.0, adsorbates=[dict(name="methane", mole_fraction=1)]),
        timeout_s=300,
    )
    return p


if __name__ == "__main__":
    cli = argparse.ArgumentParser(
        description="Run the fixed CPU software checks in a fresh evidence folder. No model, no remote service."
    )
    cli.add_argument(
        "--confirm-examples",
        action="store_true",
        required=True,
        help="Approve EQeq, GCMC, Widom, plots, PSD and two 150000-step MD replicas using only the packaged examples.",
    )
    r = ROOT / "evidence" / time.strftime("simulation-%Y%m%d-%H%M%S")
    cli.parse_args()
    r.mkdir(parents=True)
    print(r, flush=True)
    app = App(r, adsorption=True)
    for filename, name in [("sample", "Cu-BTC"), ("irmof", "IRMOF-1")]:
        shutil.copy(example(name) / (name + ".cif"), r / (filename + ".cif"))
        sid = reg(filename + ".cif", "mof")
        (r / (filename + ".id")).write_text(sid)
        if filename == "sample":
            do("gcmc", dict(params(), structure_model_id=sid))
    import re

    raw = (ROOT / "references/cof.cif").read_text()
    (r / "cof.cif").write_text(
        "\n".join(
            re.sub(r"^([BCOH])\s+", lambda m: m[1] + str(i) + " ", line)
            for i, line in enumerate(raw.splitlines())
        )
        + "\n"
    )
    sid = reg("cof.cif", "cof")
    res = do("assign_charges", dict(structure_model_id=sid, method="eqeq"))
    sid = res["steps"][0]["result"]["structure_model_id"]
    (r / "cof.id").write_text(sid)
    call("inspect_structure", structure_model_id=sid, rule_set="generic")
    ff = json.loads((example("IRMOF-1") / "force_field.json").read_text())
    for k in ("PseudoAtoms", "SelfInteractions"):
        ff[k] = [x for x in ff[k] if x["name"] == "CH4"]
    for name, mass, d, e in [
        ("C", 12.011, 3.851, 0.105),
        ("B", 10.81, 4.083, 0.18),
        ("H", 1.008, 2.886, 0.044),
        ("O", 15.999, 3.5, 0.06),
    ]:
        ff["PseudoAtoms"].append(
            dict(
                name=name,
                element=name,
                framework=True,
                charge=0.0,
                mass=mass,
                print_as=name,
                print_to_output=True,
            )
        )
        ff["SelfInteractions"].append(
            dict(
                name=name, type="lennard-jones", parameters=[e / 0.00198720425864, d / 2 ** (1 / 6)]
            )
        )
    (r / "field.json").write_text(json.dumps(ff))
    shutil.copy(example("IRMOF-1") / "methane.json", r)
    p = reference()
    p.pop("helium")
    p.update(
        structure_model_id=(r / "cof.id").read_text(),
        conditions=dict(temperature_k=300.0, adsorbates=[dict(name="methane", mole_fraction=1.0)]),
        force_field=dict(
            force_field_file="field.json",
            molecule_file="methane.json",
            source="UFF B_2/C_R/H_/O_2 via OB UFF.prm, RASPA3 IRMOF-1 methane, software smoke only",
            version="3.1.0/3.0.28",
            units="K,angstrom,e,amu,Pa",
        ),
        mode="independent",
        loading_kind="absolute",
        timeout_s=120,
    )
    do("isotherm", p, "cof_result")

    p = base()
    p["conditions"]["adsorbates"] = [
        dict(name="CO2", mole_fraction=0.25),
        dict(name="methane", mole_fraction=0.75),
    ]
    p.update(
        loading_kind="absolute",
        pressure=dict(value=10, unit="bar"),
        direction=["CO2", "methane"],
        cycles=150,
    )
    do("mixture", p)
    p["conditions"]["adsorbates"].reverse()
    do("mixture", p, "reversed")
    do("henry", dict(base(), delta_k=15.0, cycles=1500, initialization_cycles=0))
    src = json.loads((r / "cof_result.json").read_text())["datasets"][0]["isotherm_dataset_id"]
    sid = (r / "cof.id").read_text()
    d = call(
        "pore_size_distribution",
        structure_model_id=sid,
        probe=dict(name="geometric-sphere", radius_angstrom=1.2),
        engine="zeopp",
        engine_options={"zeopp": {"sampling_points": 10000}},
    )
    for kind, key in [("iso", src), ("psd", d["properties"][0]["property_id"])]:
        x = call("visualize", source_id=key)
        raw = app.resource(x["figure_uri"])["svg"]
        table = app.resource(x["table_uri"])
        import xml.etree.ElementTree as ET

        ET.fromstring(raw)
        (r / (kind + ".svg")).write_text(raw)
        (r / (kind + "-table.json")).write_text(json.dumps(table))
        print(x)
    do(
        "diffusion",
        dict(
            base(),
            cycles=150000,
            initialization_cycles=500,
            equilibration=3000,
            step_ps=0.0005,
            sample_every=5,
            molecules=12,
            fit_ps=[5.0, 20.0],
            replicas=2,
        ),
    )
