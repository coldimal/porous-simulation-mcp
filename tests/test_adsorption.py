"""No production simulations during pytest. See the opt-in ADK smoke run for real CLI tests."""

import json
import sys
from concurrent.futures import ThreadPoolExecutor

import pytest
from jsonschema import Draft202012Validator as Validator

from porous.init_mcp import dispatch
from porous.workflows.isotherm import capacity
from porous.modules.raspa3.import_raspa3_output import STP, parse
from porous.modules.util import comm as jobs, worker
from porous.modules.registry import TOOLS
from porous.service import LIMIT, App, Fault, size

SID = "stm_" + "a" * 64
PARAM = dict(
    structure_model_id=SID,
    engine="raspa3",
    charge_scheme="cif",
    force_field=dict(
        force_field_file="field.json",
        molecule_file="mol.json",
        source="test",
        version="1",
        units="K,angstrom,e,amu,Pa",
    ),
    conditions=dict(temperature_k=298.0, adsorbates=[dict(name="testgas", mole_fraction=1)]),
    pressures=[dict(value=x, unit="bar") for x in (1, 2)],
    cycles=50,
    initialization_cycles=20,
    seed=111,
    mode="independent",
    loading_kind="absolute",
    cutoff_angstrom=12.0,
    timeout_s=10,
)
HE = dict(probe="He-10.9-2.64", cycles=100, temperature_k=298.0)
CIF = """data_example
_cell_length_a 25
_cell_length_b 25
_cell_length_c 25
_cell_angle_alpha 90
_cell_angle_beta 90
_cell_angle_gamma 90
_symmetry_space_group_name_H-M 'P 1'
_chemical_formula_sum 'C O'
loop_
_symmetry_equiv_pos_as_xyz
'x,y,z'
loop_
_atom_site_label
_atom_site_type_symbol
_atom_site_fract_x
_atom_site_fract_y
_atom_site_fract_z
_atom_site_charge
C1 C 0 0 0 1.0
O1 O 0.1 0 0 -1.0
"""
TEXT = """RASPA 3.0.28
Random seed: 12345
Temperature: 298 [K]
Pressure: 1e5 [Pa]
Helium void fraction: 0.7 [-]
Framework 0 [test]
Component 0 [testgas]
    Swappable: true
    Bulk fluid density: 1.2 [-]
Simulation finished!
Final state after 100 cycles
    Framework-molecule energy/kB 0-0 [testgas]:
    ----
    Block[  0] -10
    ----
    Average -10 +/- 1 [K]
    Enthalpy of adsorption: -2000 +/- 25 [K]
                       -16.63 +/- 0.21 [kJ/mol]
    Abs. loading average 1 +/- 0.2 [molecules/uc]
    Abs. loading average 2 +/- 0.4 [mol/kg-framework]
    Abs. loading average 44 +/- 8.8 [mg/g-framework]
    Excess loading average 1 +/- 0.5 [mol/kg-framework]
    Excess loading average 22 +/- 11 [mg/g-framework]
"""


def call(app, name, expected=None, **args):
    r = app.call(name, args)
    data = r["structuredContent"]
    assert r["isError"] == (expected is not None) and data.get("code") == expected, data
    Validator(app.tools[name]["outputSchema"]).validate(data)
    assert size(data) <= LIMIT
    return data


@pytest.fixture
def service(tmp_path, monkeypatch):
    monkeypatch.setenv("RASPA3_BIN", sys.executable)
    monkeypatch.setenv("RASPA3_VERSION", "3.0.28")
    app = App(tmp_path, adsorption=True)
    app.put(SID, "structure_model", dict(format="cif", atom_count=2, material_id="mat_12345678"))
    app.put("check_" + SID, "report", dict(issues=[], finite_components=[]))
    (app.base / SID).mkdir()
    (app.base / SID / "original").write_text(CIF)
    atoms = [
        dict(name=n, framework=i != 2, element=n[0], mass=12.0, charge=q)
        for i, (n, q) in enumerate([("C1", 1.0), ("O1", -1.0), ("X", 0.0)])
    ]
    ff = dict(
        MixingRule="Lorentz-Berthelot",
        PseudoAtoms=atoms,
        SelfInteractions=[
            dict(name=a["name"], type="lennard-jones", parameters=[10.0, 3.0]) for a in atoms
        ],
    )
    mol = dict(
        Type="rigid",
        pseudoAtoms=[["X", [0, 0, 0]]],
        CriticalPressure=1000.0,
        CriticalTemperature=200.0,
        AcentricFactor=0.0,
    )
    (tmp_path / "field.json").write_text(json.dumps(ff))
    (tmp_path / "mol.json").write_text(json.dumps(mol))
    return app


def test_profile(service):
    assert len(App(service.root).tools) == 10
    assert set(TOOLS).isdisjoint(App(service.root).tools)
    assert set(TOOLS) <= service.tools.keys()
    with pytest.raises(Fault):
        App(service.root, True, adsorption=True)
    assert service.health()["capabilities"]["async_jobs"]
    assert not service.health()["engines"][-1]["assignment_verified"]
    assert size(dispatch(service, "tools/list", {})) < 100 * 1024
    for tool in TOOLS.values():
        Validator.check_schema(tool["inputSchema"])
        Validator.check_schema(tool["outputSchema"])
    call(
        service, "assign_charges", "CAPABILITY_UNAVAILABLE", structure_model_id=SID, method="raspa3"
    )


@pytest.mark.parametrize(
    "value,state",
    [
        ("missing", "missing"),
        ("?", "partial"),
        ("0", "all_zero"),
        ("-1.0", "neutral"),
        ("1.0", "non_neutral"),
    ],
)
def test_charge_cases(service, value, state):
    cif = CIF.replace("-1.0", value)
    if value == "0":
        cif = cif.replace("0 0 0 1.0", "0 0 0 0.0")
    if value == "missing":
        cif = (
            CIF.replace("_atom_site_charge\n", "").replace(" 1.0\n", "\n").replace(" -1.0\n", "\n")
        )
    (service.base / SID / "original").write_text(cif)
    r = call(service, "check_charges", structure_model_id=SID, cutoff_angstrom=13)["report"]
    assert r["state"] == state and r["unit_cells"] == [2, 2, 2]
    if state != "neutral":
        call(service, "isotherm", "VALIDATION_FAILED", **PARAM)


@pytest.mark.parametrize(
    "change",
    [
        {"engine": "raspa2"},
        {"pressures": []},
        {"seed": -3},
        {"mode": "random"},
        {"loading_kind": "both"},
        {"capacity": [dict(value=1, unit="bar"), dict(value=3, unit="bar")]},
        {"force_field": dict(PARAM["force_field"], units="unknown")},
    ],
)
def test_invalid(service, change):
    call(service, "isotherm", "INVALID_ARGUMENT", **{**PARAM, **change})


def test_requirements(service, monkeypatch):
    assert (
        "cycles" in call(service, "isotherm", "INVALID_ARGUMENT")["details"]["missing"]
    )
    call(service, "isotherm", "CAPABILITY_UNAVAILABLE", **dict(PARAM, engine="graspa"))
    monkeypatch.setenv("RASPA3_BIN", str(service.root / "missing"))
    call(service, "isotherm", "CAPABILITY_UNAVAILABLE", **PARAM)
    assert not service.health()["engines"][-1]["available"]


@pytest.mark.parametrize("bad", ["pair", "mass", "charge", "missing_type", "mixing"])
def test_definitions(service, bad):
    f = service.root / "field.json"
    ff = json.loads(f.read_text())
    if bad == "pair":
        ff["SelfInteractions"].pop()
    if bad == "mass":
        ff["PseudoAtoms"][0]["mass"] = -1
    if bad == "charge":
        ff["PseudoAtoms"][-1]["charge"] = 1
    if bad == "missing_type":
        ff["PseudoAtoms"][0]["name"] = ff["SelfInteractions"][0]["name"] = "Z"
    if bad == "mixing":
        ff["MixingRule"] = "unknown"
    f.write_text(json.dumps(ff))
    call(
        service,
        "isotherm",
        "VALIDATION_FAILED" if bad == "missing_type" else "INVALID_ARGUMENT",
        **PARAM,
    )


def test_inputs_and_template(service):
    t = dict(name="test", version="1", parameters=PARAM)
    plan = call(
        service, "validate_inputs", calculation_type="validate_inputs", template=t, cycles=70
    )["plan"]
    assert (
        plan["parameter_sources"]["cycles"] == "explicit"
        and plan["parameter_sources"]["conditions"] == "template"
    )
    bundle = service.resource(plan["input_uri"])
    assert bundle["files"]["framework.cif"] == CIF
    assert bundle["steps"][1]["simulation"]["NumberOfCycles"] == 70
    assert not service.db.execute("select * from executions").fetchall()
    assert not service.listing(dict(object_type="job"))["objects"]
    call(
        service,
        "isotherm",
        "INVALID_ARGUMENT",
        template=dict(t, parameters={"unsafe": 1}),
    )
    call(
        service,
        "void_fraction",
        **{
            k: v
            for k, v in PARAM.items()
            if k not in ("pressures", "mode", "cycles", "initialization_cycles", "loading_kind")
        },
        helium=HE,
    )


def approval(prep):
    return dict(
        job_id=prep["job"]["job_id"], confirmed=True, confirmation_token=prep["confirmation_token"]
    )


def test_confirmation_expiry_and_edit(service):
    now = [1000.0]
    service.clock = lambda: now[0]
    a = call(service, "isotherm", **PARAM)
    assert a == call(service, "isotherm", **PARAM)
    kw = approval(a)
    call(service, "submit_job", "CONFIRMATION_REQUIRED", **dict(kw, confirmed=False))
    b = call(service, "isotherm", **dict(PARAM, cycles=60, replace_job_id=kw["job_id"]))
    call(service, "submit_job", "CONFLICT", **kw)
    call(
        service,
        "submit_job",
        "CONFIRMATION_REQUIRED",
        **dict(approval(b), confirmation_token=kw["confirmation_token"]),
    )
    now[0] += 86400
    call(service, "submit_job", "JOB_EXPIRED", **approval(b))
    assert service.resource("pore://jobs/" + b["job"]["job_id"])["state"] == "expired"
    assert call(service, "isotherm", **dict(PARAM, cycles=60))["job"] != b["job"]


def test_duplicate_reconnect_cancel(service, monkeypatch):
    starts = []
    monkeypatch.setattr(jobs, "launch", lambda app, jid: starts.append(jid))
    args = approval(call(service, "isotherm", **PARAM))

    def submit(_):
        return call(App(service.root, adsorption=True), "submit_job", **args)["already_submitted"]

    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(submit, range(4))) == [False, True, True, True]
    jid = args["job_id"]
    assert starts == [jid]
    call(service, "cancel_job", job_id=jid)
    call(service, "cancel_job", "CONFLICT", job_id=jid)
    assert call(service, "submit_job", **args)["already_submitted"]
    assert call(service, "get_job_result", job_id=jid)["job"]["state"] == "cancelled"


@pytest.mark.parametrize("mode,last", [("independent", "succeeded"), ("sequential", "blocked")])
def test_failure_isolation(service, monkeypatch, mode, last):
    def fake(app, jid, path, bundle, sim, step, timeout, previous):
        if step["id"] == "p1":
            raise Fault("ENGINE_FAILED", "test failure")
        d = parse(TEXT)
        step.update(state="succeeded", result=d)
        return d

    monkeypatch.setattr(worker, "compute", fake)
    monkeypatch.setattr(jobs, "launch", worker.run)
    args = approval(
        call(service, "isotherm", **dict(PARAM, mode=mode, capacity=PARAM["pressures"]))
    )
    call(service, "submit_job", **args)
    r = call(service, "get_job_result", job_id=args["job_id"])
    assert r["job"]["state"] == "failed" and r["steps"][-1]["state"] == last
    assert "unavailable" in r["capacity"]["absolute"]


def test_import(service):
    f = service.root / "run.txt"
    f.write_text(TEXT)
    r = call(service, "import_raspa3_output", path="run.txt")["result"]
    assert r["absolute"]["cm3_stp/g"]["uncertainty"]["value"] == pytest.approx(0.4 * STP)
    assert r["qst"]["value"] == 16.63 and r["interaction"]["value"] == pytest.approx(-0.083144626)
    assert "unavailable" in r["excess"]["molecules/unit_cell"]
    assert f.read_text() == TEXT
    for data in (
        TEXT[:-42],
        TEXT + TEXT.replace("298", "300"),
        TEXT.replace("Simulation finished!", "failed"),
    ):
        f.write_text(data)
        call(service, "import_raspa3_output", "VALIDATION_FAILED", path="run.txt")
    call(service, "import_raspa3_output", "PATH_NOT_ALLOWED", path="../run.txt")
    call(service, "import_raspa3_output", "PATH_NOT_ALLOWED", path=".porous/objects.db")


def test_helium_failure_keeps_absolute(service, monkeypatch):
    def fake(app, jid, path, bundle, sim, step, timeout, previous):
        if step["id"] == "he":
            raise Fault("ENGINE_FAILED", "No Widom statistics")
        assert "HeliumVoidFraction" not in sim["Systems"][0]
        data = parse(TEXT)
        step.update(state="succeeded", result=data)
        return data

    monkeypatch.setattr(worker, "compute", fake)
    monkeypatch.setattr(jobs, "launch", worker.run)
    params = dict(PARAM, loading_kind="both", helium=HE, capacity=PARAM["pressures"])
    args = approval(call(service, "isotherm", **params))
    call(service, "submit_job", **args)
    r = call(service, "get_job_result", job_id=args["job_id"])
    assert [s["state"] for s in r["steps"]] == ["failed", "partial", "partial"]
    assert [d["loading_kind"] for d in r["datasets"]] == ["absolute"]
    assert "unavailable" in r["capacity"]["excess"] and "value" in r["capacity"]["absolute"]


def test_tamper_protection(service):
    r = call(service, "isotherm", **PARAM)
    rid = r["plan"]["input_uri"].split("/")[-1]
    service.db.execute("update resources set data='{}' where id=?", (rid,))
    call(service, "submit_job", "CONFIRMATION_REQUIRED", **approval(r))
    assert not service.db.execute("select * from executions").fetchall()


def test_large_job_result(service):
    r = call(service, "isotherm", **PARAM)
    jid = r["job"]["job_id"]
    huge = dict(steps=[dict(id=str(i), reason="x" * 3000) for i in range(100)])
    service.put("result_" + jid, "result", huge)
    compact = call(service, "get_job_result", job_id=jid)
    assert compact["truncated"] and compact["total_count"] == 100
    assert service.resource(compact["resource_uri"])["steps"] == huge["steps"]


def test_bad_restart(tmp_path):
    step = tmp_path / "step"
    (step / "output").mkdir(parents=True)
    (step / "output" / "restart_x.json").write_text('{"X":[[1,2,3],[4,5,6]]}')
    with pytest.raises(Fault):
        worker.coordinates(step, "X", 3)
    assert len(worker.coordinates(step, "X", 2)["X"]) == 2


def test_sequential_uncertainty():
    points = [dict(id=str(i), pressure_pa=i * 1e5, result=parse(TEXT)) for i in (1, 2)]
    points[1]["result"]["absolute"]["mmol/g"]["value"] = 5
    for independent in (False, True):
        out = capacity(points, PARAM["pressures"], "absolute", independent)
        assert out["value"] == 3
        if independent:
            assert out["uncertainty"]["value"] == pytest.approx(2**0.5 * 0.4)
        else:
            assert out["uncertainty"]["type"] == "unknown"


def test_forcefield_charge_source_is_separate_from_cif(service):
    original = service.base / SID / "original"
    original.write_text(CIF.replace("0 0 0 1.0", "0 0 0 0.0").replace("-1.0", "0.0"))
    args = {k: PARAM[k] for k in ("structure_model_id","force_field","conditions","cutoff_angstrom")}
    r = call(service, "forcefield", **args, charge_scheme="pseudo_atoms")["report"]
    assert r["cif_charge_state"] == "all_zero"
    assert r["charge_source"] == "force_field"
    assert r["effective_charge_e"] == 0 and not r["effective_all_zero"]
