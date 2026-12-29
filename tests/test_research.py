"""Executable tutorial contracts, dry-run model checks and synthetic scientific controls."""

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from porous.modules.raspa3 import forcefield
from porous.modules.engines import Fault
from porous.service import App

ROOT = Path(__file__).resolve().parents[1]
CASES = [json.loads(line) for line in (ROOT / "quick_start/cases.jsonl").read_text("utf8").splitlines()]
INPUT = {case["tool"]: case["input"] for case in CASES if not case.get("profile")}


@pytest.fixture
def app(tmp_path):
    return App(tmp_path, adsorption=True, analysis=True)


def register(app, text, family="cof", name="structure.cif"):
    (app.root / name).write_text(text, encoding="utf8")
    data = app.run("register_structure", dict(
        source=dict(kind="path", path=name), material_class_hint=family,
    ))
    return data["structure_model"]["structure_model_id"]


def test_tutorial_contracts(app):
    assert set(INPUT) == set(app.tools)
    modern = App(app.root, packages=("lammps", "vasp", "bader"))
    assert {c["tool"] for c in CASES if c.get("profile")} == modern.handlers.keys()
    for case in CASES:
        name, args = case["tool"], case["input"]
        server = modern if case.get("profile") else app
        schema = server.tools[name]
        Draft202012Validator(schema["inputSchema"]).validate(args)
        assert case["expected"] in schema["outputSchema"]["anyOf"][0]["properties"]
        error = server.call(name, args | case["invalid"])["structuredContent"]
        assert error["code"] == "INVALID_ARGUMENT", name
    for name in ("health_check", "list_objects", "cell_metrics", "binary_selectivity",
                 "heat_from_henry", "msd_fit", "catalog"):
        out = app.call(name, INPUT[name])["structuredContent"]
        assert next(c for c in CASES if c["tool"] == name)["expected"] in out
    assert app.run("cell_metrics", INPUT["cell_metrics"])["analysis"]["repeats"] == [2, 2, 2]


@pytest.mark.parametrize("model", ["IRMOF-1", "Cu-BTC"])
def test_preparation_and_planning(app, monkeypatch, model):
    # Only version/availability checks are substituted. No submit_job or engine invocation.
    import sys

    monkeypatch.setenv("RASPA3_BIN", sys.executable)
    monkeypatch.setenv("RASPA3_VERSION", "3.0.28")
    item = next(x for x in json.loads((ROOT / "datasets/dataset.json").read_text("utf8"))
                if x["model"] == model)
    sid = register(app, "\n".join(item["stru"]) + "\n", "mof")
    app.run("inspect_structure", dict(structure_model_id=sid, rule_set="generic"))
    for case in CASES:
        if "steps" not in case:
            continue
        args = dict(case["input"], structure_model_id=sid)
        result = app.run("recommend_workflow", args)["recommendation"]
        assert not result["authorization"]
        assert [step["tool"] for step in result["steps"][2:]] == case["steps"]
        for step in result["steps"][2:]:
            assert not step.get("missing") and not step.get("conflicts"), step
        if args["goal"] == "working_capacity":
            assert result["steps"][3]["depends_on"] == ["sites", "point_a"]
            assert result["steps"][4]["depends_on"] == ["point_a", "point_b"]
        if args["goal"] == "helium_void":
            assert result["steps"][-1]["gases"] == ["He"]
    assert not app.db.execute("select 1 from objects where kind='job'").fetchone()
    from porous.workflows.scientific_review import library

    scheme = library()["structures"][sid]["charge_scheme"]
    for name in ("mixture", "void_fraction", "gcmc", "isotherm", "henry", "validate_inputs"):
        args = dict(INPUT[name], structure_model_id=sid, force_field=model, charge_scheme=scheme)
        result = app.call(name, args)["structuredContent"]
        assert "plan" in result, result
        bundle = app.resource(result["plan"]["input_uri"])
        ff = bundle["files"]["force_field.json"]
        names = [x["name"] for x in ff["PseudoAtoms"]]
        assert ff["CutOffVDW"] == ff["CutOffCoulomb"] == 12
        if name == "mixture":
            assert {"N_n2", "N_com", "H2_ua"} <= set(names)
            assert "direction" not in bundle["options"]
        if name == "void_fraction":
            assert names.count("He") == 1 and "N2.json" not in bundle["files"]
            forcefield.add_helium(ff)
            assert sum(x["name"] == "He" for x in ff["PseudoAtoms"]) == 1
            next(x for x in ff["SelfInteractions"] if x["name"] == "He")["parameters"][0] = 20
            with pytest.raises(Fault):
                forcefield.add_helium(ff)
    invalid = dict(INPUT["gcmc"], structure_model_id=sid, engine="graspa")
    assert app.call("gcmc", invalid)["structuredContent"]["code"] == "CAPABILITY_UNAVAILABLE"


def test_invalid_dependencies_and_recovery(app):
    args = dict(INPUT["recommend_workflow"])
    args.pop("structure_model_id")
    a, b = args["states"]
    for states in ([a, a], [dict(a, depends_on=["b"]), dict(b, depends_on=["a"])],
                   [a, dict(b, depends_on=["missing"])]):
        with pytest.raises(Fault):
            app.run("recommend_workflow", dict(args, states=states))
    result = app.run("recommend_workflow", args)["recommendation"]
    assert all(step["depends_on"] == ["sites"] for step in result["steps"][2:])
    bad = dict(args, goal="working_capacity", temperature_k=298)
    with pytest.raises(Fault):
        app.run("recommend_workflow", bad)


def test_center_interval_and_convergence(app):
    args = INPUT["binary_selectivity"]
    select = lambda **kwargs: app.run("binary_selectivity", dict(args, **kwargs))["analysis"]
    assert select()["value"] == 2 and "Unavailable" in select()["uncertainty"]
    assert select(direction=["H2", "N2"])["value"] == 0.5
    assert "value" not in select(loadings=[1, 0])
    assert "value" not in select(halfwidths=[0.2, 1])
    with pytest.raises(Fault):
        select(fractions=[0.7, 0.8])
    msd = INPUT["msd_fit"]
    for change in (dict(counts=[29] * 8), dict(msd=[t**2 for t in msd["times"]])):
        assert "unavailable" in app.run("msd_fit", dict(msd, **change))["analysis"]
    assert app.run("msd_fit", msd)["analysis"]["value"] == pytest.approx(5e-9, abs=1e-15)


def test_capacity_join(app):
    args = INPUT["working_capacity"]
    for role, temp, q in (("adsorption", 300, 4), ("desorption", 350, 1)):
        point = args[role]
        plan = dict(parameters=INPUT["gcmc"], engine=dict(name="raspa3", version="3.0.28"),
                    execution_settings=dict(files={"force_field.json": "same"}))
        data = dict(source="simulation", structure_model_id="stm_example", adsorbate="N2", loading_kind="absolute",
                    loading_unit="mmol/g", pressure_unit="Pa", temperature_k=temp,
                    provenance=dict(parameters=plan),
                    points=[dict(pressure=point["pressure"]["value"] * 1e5, loading=q)])
        app.put(point["dataset_id"], "isotherm_dataset", data)
    different_unit = dict(args["desorption"], pressure=dict(value=100, unit="kPa"))
    result = app.run("working_capacity", dict(args, desorption=different_unit))["analysis"]
    assert result["value"] == 3 and result["unit"] == "mmol/g"
    assert app.resource(result["desorption"]["resource_uri"])["temperature_k"] == 350
    assert result["uncertainty"]["type"] == "unknown"
    with pytest.raises(Fault):
        app.run("working_capacity", dict(args, desorption=dict(
            different_unit, pressure=dict(value=2, unit="bar"))))
    app.put(different_unit["dataset_id"], "isotherm_dataset", dict(data, loading_kind="excess"))
    with pytest.raises(Fault):
        app.run("working_capacity", args)


def test_structure_conversion(app):
    sid = register(app, (ROOT / "references/cof.cif").read_text("utf8"))
    app.run("inspect_structure", dict(structure_model_id=sid, rule_set="generic"))
    for fmt in ("poscar", "xyz", "lammps_data", "cif"):
        args = dict(structure_model_id=sid, target_format=fmt)
        out = app.call("convert_structure", args)["structuredContent"]
        assert "conversion" in out, out
        result = out["conversion"]
        assert result["atom_count"] == 192
        assert result["cell_metric_verified"] and result["max_displacement_angstrom"] <= 1e-5
        artifact = app.resource(result["resource_uri"])
        sid = register(app, artifact["content"], name="converted." + fmt)
        assert app.get(sid, "structure_model")["format"] == fmt


def test_charged_conversion_requires_consent(app):
    example = json.loads((ROOT / "datasets/dataset.json").read_text("utf8"))[1]
    sid = register(app, "\n".join(example["stru"]), "mof")
    args = dict(structure_model_id=sid, target_format="poscar")
    out = app.call("convert_structure", args)["structuredContent"]
    assert "allow_lossy" in out["message"]
    result = app.run("convert_structure", dict(args, allow_lossy=True))["conversion"]
    assert "charges or oxidation states" in result["losses"]
    with pytest.raises(Fault):
        register(app, "1\nno cell\nC 0 0 0\n", name="invalid.xyz")


def test_mixture_postprocess_only_reads_verified_data(app):
    job = INPUT["get_job_result"]["job_id"]
    app.put(job, "job", dict(job_id=job, state="succeeded"))
    raw = app.save({"text": "synthetic mixture"})
    components = {g: dict(fraction=0.5, absolute={"mmol/g": {"value": q}})
                  for g, q in (("H2", 1), ("N2", 2))}
    step = dict(state="succeeded", raw_uri=raw, result=dict(components=components))
    app.put("result_" + job, "result", dict(steps=[step]))
    request = INPUT["get_job_result"]
    response = app.run("get_job_result", request)["steps"][0]["result"]
    assert response["selectivity"]["value"] == 2
    assert response["selectivity"]["resource_uri"] == raw
    assert "selectivity" not in app.run("get_job_result", {"job_id": job})["steps"][0]["result"]
    step["state"] = "failed"
    app.put("result_" + job, "result", dict(steps=[step]))
    with pytest.raises(Fault):
        app.run("get_job_result", request)


def test_goal_and_heat_boundaries(app):
    def decision(goal, **kwargs):
        return app.run("recommend_workflow", dict(goal=goal, **kwargs))["recommendation"]["steps"][-1]

    mix = dict(gases=["N2", "H2"], fractions=[0.5, 0.5], temperature_k=300,
               pressures=[dict(value=1, unit="bar")])
    assert "direction" in decision("equilibrium_selectivity", **mix)["missing"]
    assert "direction" not in decision("mixture_adsorption", **mix)["missing"]
    heat = decision("adsorption_heat", gases=["H2"], temperature_k=12, delta_k=15)
    assert any("T−ΔT" in conflict for conflict in heat["conflicts"])
