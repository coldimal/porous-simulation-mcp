"""Verify MCP message contracts, tool discovery, payload limits and isolated job behavior.

The optional integration checks use evidence from scripts/verify.sh.
"""

import os, json
from concurrent.futures import ThreadPoolExecutor
import pytest
from jsonschema import Draft202012Validator as V
from porous.contracts import ROOT, SCHEMAS, CORE, TOOLS, wrap, ref, obj, text, num, arr
from porous.server import handle, dispatch, SPEC
from porous.service import App, Fault, LIMIT, size
from porous.modules import engines as eng


@pytest.fixture
def app(tmp_path):
    return App(tmp_path)


def call(app, n, error=None, **a):
    r = app.call(n, a)
    data = r["structuredContent"]
    assert size(data) <= LIMIT and r["content"][0]["text"]
    assert r["isError"] == bool(error), r
    if error:
        assert error == data["code"], r
    V(TOOLS[n]["outputSchema"]).validate(data)
    return data


def rpc(app, method, **params):
    x = handle(
        app,
        dict(
            jsonrpc="2.0",
            method=method,
            id=7,
            params=dict(_meta={"io.modelcontextprotocol/protocolVersion": SPEC}, **params),
        ),
    )
    assert "error" not in x, x
    return x["result"]


def test_l0_01_transport(app):
    d = json.loads(
        (
            ROOT / "tests/fixtures/mcp-schema.json"
        ).read_text()
    )

    def validate(method, schema, **p):
        r = rpc(app, method, **p)
        V({"$ref": "#/$defs/" + schema, "$defs": d["$defs"]}).validate(r)
        return r

    assert SPEC in validate("server/discover", "DiscoverResult")["supportedVersions"]
    l = validate("tools/list", "ListToolsResult")
    assert [t["name"] for t in l["tools"]] == list(CORE) and len(CORE) == 10
    assert size(l) <= json.loads((ROOT / "tests/budget.json").read_text())["core_list_utf8_bytes"]
    validate("tools/call", "CallToolResult", name="health_check", arguments={})
    validate("resources/templates/list", "ListResourceTemplatesResult")
    validate("resources/list", "ListResourcesResult")
    validate("resources/read", "ReadResourceResult", uri="pore://manuals/zeopp")
    validate("prompts/list", "ListPromptsResult")
    validate("prompts/get", "GetPromptResult", name="characterize_structure")
    assert (
        dispatch(app, "initialize", {"protocolVersion": "2025-11-25"})["protocolVersion"]
        == "2025-11-25"
    )
    assert (
        handle(app, dict(jsonrpc="2.0", method="tools/call", id=9, params={"name": "submit_job"}))[
            "error"
        ]["code"]
        == -32602
    )


def test_l0_02_health(app):
    r = call(app, "health_check")
    caps = r["capabilities"]
    assert not caps["lazy_discovery"] and caps["prepared_job_ttl_hours"] == 24
    assert caps["structured_content_max_bytes"] == 262144 and not caps["async_jobs"]
    assert r["profiles_enabled"] == ["core"]
    engines = {s["name"]: s for s in r["engines"]}
    assert all(not engines[k]["available"] for k in ["graspa", "raspa3"])
    assert engines["zeopp"]["installed"] == eng.ZEO.is_file()


def example(i):
    return json.loads(next((ROOT / "tests/fixtures/examples").glob(f"{i:02}_*")).read_text())


def test_l0_03_schemas():
    for s in SCHEMAS.values():
        V.check_schema(s)
    assert len(SCHEMAS) == 9
    for t in TOOLS.values():
        V.check_schema(t["inputSchema"])
        V.check_schema(t["outputSchema"])
    for i in [1, 2, 3, 6, 7]:
        x = example(i)
        t = TOOLS[x["tool"]]
        V(t["inputSchema"]).validate(x["request"])
        V(t["outputSchema"]).validate(x["response"].get("structuredContent", x["response"]))
    x = example(4)
    V(
        obj(
            dict(
                isotherm_dataset_id=text("ID"),
                selection=text("BET selection", "manual", "rouquerol_auto"),
            ),
            ["isotherm_dataset_id"],
        )
    ).validate(x["request"])
    V(
        wrap(
            {
                "property": ref("property"),
                "isotherm_dataset": ref("isotherm_dataset"),
                "diagnostics": {"type": "object"},
            },
            ["property", "isotherm_dataset"],
        )
    ).validate(x["response"])
    y = example(5)
    assert y["tool"] == "adsorption_isotherm + submit_job"  # frozen v0.2 example
    pressure = SCHEMAS["conditions"]["properties"]["pressure"]
    fields = dict(
        structure_model_id=text("ID"),
        engine=text("engine", "graspa", "raspa3"),
        conditions=SCHEMAS["conditions"],
        pressures={**arr(pressure), "minItems": 1},
        force_field=text("Force field"),
        charge_scheme=text("Charges"),
        cycles=obj(
            {k: num(k, 1, 10**9, "integer") for k in ("production", "equilibration")},
            ["production", "equilibration"],
        ),
        template=obj({"name": text("Name"), "version": text("Version")}, ["name", "version"]),
    )
    V(obj(fields, fields.keys())).validate(y["prepare_request"])
    V(TOOLS["submit_job"]["inputSchema"]).validate(y["submit_request"])
    jobs = []
    for k in ["prepare_response", "submit_response", "duplicate_submit_response"]:
        j = y[k]["job"]
        V(SCHEMAS["job"]).validate(j)
        jobs.append(j)
    assert len({j["confirmation"]["summary"] for j in jobs}) == 1
    for k in ("submit_response", "duplicate_submit_response"):
        V(TOOLS["submit_job"]["outputSchema"]).validate(y[k])


def test_l0_04_guards(app, tmp_path):
    for f in ("../outside", "/etc/passwd", "C:\\unsafe"):
        call(app, "register_structure", "PATH_NOT_ALLOWED", source=dict(kind="path", path=f))
    (tmp_path / "link").symlink_to(ROOT / "references/mof.cif")
    call(app, "register_structure", "PATH_NOT_ALLOWED", source=dict(kind="path", path="link"))
    t = example(1)["response"]
    m = t["structure_model"]
    sid = m["structure_model_id"]
    mat = t["material"]
    mat["material_class"] = "cof"
    app.put(sid, "structure_model", m)
    app.put(mat["material_id"], "material", mat)
    x = call(app, "identify_material", "NOT_APPLICABLE", structure_model_id=sid, method="mofid")
    assert x["alternatives"]
    call(app, "identify_material", "CAPABILITY_UNAVAILABLE", structure_model_id=sid, method="iza")
    call(app, "inspect_structure", "NOT_APPLICABLE", structure_model_id=sid, rule_set="mofchecker")
    call(app, "pore_geometry", "VALIDATION_FAILED", structure_model_id=sid)


@pytest.mark.skipif(not os.getenv("POROUS_RUN"), reason="Run bash scripts/verify.sh for live integration")
def test_l0_05_adk():
    d = json.loads((ROOT / "evidence" / os.getenv("POROUS_RUN", "local") / "adk.json").read_text())
    assert set(d["filtered"]["tools"]) == set(d["core"]["tools"]) == set(CORE)
    assert len(d["unfiltered"]["tools"]) == 12 and "submit_job" in d["unfiltered"]["tools"]
    assert d["core"]["health"]["structuredContent"]["profiles_enabled"] == ["core"]
    assert not d["core"]["health"]["isError"]


def test_l0_06_resources(app):
    assert any(
        "manuals" in x["uriTemplate"]
        for x in rpc(app, "resources/templates/list")["resourceTemplates"]
    )
    for name in CORE:
        info = app.resource("pore://manuals/" + name)
        assert "Version" in info["source"] and "License" in info["source"]
    with pytest.raises(Fault):
        app.resource("pore://manuals/..")


def test_l0_07_lazy(tmp_path, app):
    lazy = App(tmp_path, lazy=True)
    assert call(lazy, "health_check")["capabilities"]["lazy_discovery"]
    listing = rpc(lazy, "tools/list")
    assert size(listing) < size(rpc(app, "tools/list")) <= LIMIT
    assert all(
        "resources/read" in t["description"]
        and t["inputSchema"] == app.tools[t["name"]]["inputSchema"]
        for t in listing["tools"]
    )
    assert len(listing["tools"]) == len(CORE)
    for t in listing["tools"]:
        full = rpc(lazy, "resources/read", uri="pore://tools/" + t["name"])
        assert t["description"] and json.loads(full["contents"][0]["text"]) == app.tools[t["name"]]


PREP = dict(
    engine="raspa3",
    structure_model_id="stm_Example01",
    calculation_type="widom_henry",
    conditions=dict(temperature_k=300, adsorbates=[{"name": "test"}]),
    cycles=10,
    force_field="fixture",
    charge_scheme="fixture",
)


def count(app):
    return app.db.execute("select count(*) from executions").fetchone()[0]


def test_l0_08_time_confirmation(tmp_path):
    t = [1000000.0]
    app = App(tmp_path, True, clock=lambda: t[0])
    call(app, "prepare_calculation", "INVALID_ARGUMENT", **{**PREP, "engine": "raspa2"})
    prepare = lambda: call(app, "prepare_calculation", **PREP)["job"]
    j = prepare()
    assert prepare() == j
    kw = {"job_id": j["job_id"]}
    call(app, "submit_job", "CONFIRMATION_REQUIRED", **kw)
    call(app, "submit_job", "CONFIRMATION_REQUIRED", confirmed=False, **kw)
    t[0] += 86400
    call(app, "submit_job", "JOB_EXPIRED", confirmed=True, **kw)
    j2 = prepare()
    assert j2["job_id"] != kw["job_id"] and not j2["confirmation"]["confirmed"]
    j2["confirmation"]["summary"] += "changed"
    app.put(j2["job_id"], "job", j2)
    call(app, "submit_job", "CONFIRMATION_REQUIRED", confirmed=True, job_id=j2["job_id"])
    assert count(app) == 0


def test_l0_08_concurrent(tmp_path):
    app = App(tmp_path, True)
    j = call(app, "prepare_calculation", **PREP)["job"]
    kw = {"job_id": j["job_id"], "confirmed": True}

    def submit(i):
        return call(App(tmp_path, True), "submit_job", **kw)["already_submitted"]

    with ThreadPoolExecutor(4) as e:
        assert sorted(e.map(submit, range(4))) == [False, True, True, True]
    assert count(app) == 1
    for state in ["queued", "running", "failed", "cancelled", "succeeded"]:
        q = app.get(kw["job_id"], "job")
        q["state"] = state
        app.put(q["job_id"], "job", q)
        r = call(app, "submit_job", **kw)
        assert r["already_submitted"] and r["job"] == q and count(app) == 1


def test_l0_09_large(app):
    # Storage-level fixture to exceed the wire budget despite ordinary short user labels.
    for i in range(200):
        app.put("mat_" + str(i).zfill(9), "material", dict(name="MOF₅" * 800))
    ids = []
    args = dict(object_type="material", limit=200)
    while True:
        x = call(app, "list_objects", **args)
        assert x["total_count"] == 200 and x["returned_count"] == len(x["objects"])
        ids.extend(q["material_id"] for q in x["objects"])
        if not x["next_cursor"]:
            break
        assert x["truncated"]
        args["cursor"] = x["next_cursor"]
    assert ids == ["mat_" + str(i).zfill(9) for i in range(200)]
    call(app, "list_objects", "INVALID_ARGUMENT", object_type="material", cursor="bad")
    call(app, "list_objects", "INVALID_ARGUMENT", object_type="material", limit=201)
    data = list(range(100000))
    uri = app.save(data)
    assert size(data) > LIMIT and app.resource(uri) == data


@pytest.mark.parametrize("delta", [-1, 0, 1])
def test_l0_09_boundary(app, monkeypatch, delta):
    payload = call(app, "health_check")
    payload["capabilities"]["example"] = "Å"
    payload["capabilities"]["example"] += "a" * (LIMIT + delta - size(payload))
    assert size(payload) == LIMIT + delta
    monkeypatch.setattr(app, "run", lambda *_: payload)
    result = app.call("health_check", {})["structuredContent"]
    if delta <= 0:
        assert result == payload
    else:
        assert result["details"]["truncated"] and size(result) < LIMIT
        assert app.resource(result["details"]["resource_uri"]) == payload


def test_l0_09_large_error(app, monkeypatch):
    def fail(*_):
        raise Fault("VALIDATION_FAILED", "Data rejected", "Review", raw="λ" * 150000)

    monkeypatch.setattr(app, "run", fail)
    e = call(app, "health_check", "VALIDATION_FAILED")
    assert (
        e["details"]["truncated"]
        and app.resource(e["details"]["resource_uri"])["raw"] == "λ" * 150000
    )


def test_default_pages(app):
    for collection in ("material", "structure_model", "job", "isotherm_dataset"):
        empty = call(app, "list_objects", object_type=collection)
        assert empty["total_count"] == 0 and not empty["next_cursor"]
    for i in range(103):
        app.put(
            "mat_" + str(i).zfill(8),
            "material",
            {"name": str(i), "material_class": "cof" if i % 2 else "mof"},
        )
    p1 = call(app, "list_objects", object_type="material")
    assert p1["returned_count"] == 50
    p2 = call(app, "list_objects", object_type="material", cursor=p1["next_cursor"])
    p3 = call(app, "list_objects", object_type="material", cursor=p2["next_cursor"])
    assert p2["returned_count"] == 50 and p3["returned_count"] == 3 and not p3["next_cursor"]
    assert len({x["material_id"] for p in (p1, p2, p3) for x in p["objects"]}) == 103
    assert (
        call(app, "list_objects", object_type="material", filter={"material_class": "cof"})[
            "total_count"
        ]
        == 51
    )
    call(
        app,
        "list_objects",
        "INVALID_ARGUMENT",
        object_type="material",
        cursor=p1["next_cursor"],
        filter={"material_class": "cof"},
    )


def test_l0_08_before_and_after_expiry(tmp_path):
    time = [1000000.0]
    app = App(tmp_path, True, clock=lambda: time[0])
    job = call(app, "prepare_calculation", **PREP)["job"]
    args = dict(job_id=job["job_id"], confirmed=True)
    time[0] += 86399
    assert not call(app, "submit_job", **args)["already_submitted"]
    time[0] += 86401
    assert call(app, "submit_job", **args)["already_submitted"] and count(app) == 1
