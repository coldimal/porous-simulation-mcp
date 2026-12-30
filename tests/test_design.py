"""Offline MOF contracts and optional real-backend round trips."""

import sys

import pytest
from ase import Atoms

from porous.core.artifacts import crystal
from porous.core.registry import DESIGN, PACKAGES
from porous.modules.design.candidates import publish
from porous.service import App


@pytest.fixture
def app(tmp_path):
    service = App(tmp_path, packages=DESIGN)
    yield service
    service.db.close()


def row(e, x, y=4, z=4):
    return {"element": e, "xyz": [x, y, z]}


def ok(app, tool, **args):
    r = app.call(tool, args)
    assert not r["isError"], r
    return r["structuredContent"]["result"]


def test_all_profiles(tmp_path):
    service = App(tmp_path, packages=PACKAGES, adsorption=True, analysis=True)
    try:
        assert len(service.tools) == 67
        assert {"mofflow2_generate", "mofdiff_generate"} <= service.tools.keys()
    finally:
        service.db.close()


def test_registry(app, monkeypatch):
    monkeypatch.delenv("MOFFLOW2_ROOT", raising=False)
    assert not set(app.handlers).intersection(App(app.root, compat="modern").tools)
    guide = app.run("catalog", {})["guide"]
    assert set(DESIGN) <= guide["backends"].keys()
    assert "mof_find_blocks" in guide["supported"]
    assert not guide["backends"]["mofflow2"]["execute"]
    args = {"mode": "conditional", "count": 1, "seed": 4, "timeout_s": 30}
    assert app.call("mofflow2_generate", args)["structuredContent"]["code"] == "INVALID_ARGUMENT"
    args["target_mmol_g"] = 1.5
    assert (
        app.call("mofflow2_generate", args)["structuredContent"]["code"] == "CAPABILITY_UNAVAILABLE"
    )
    assert app.call("mofdiff_generate", args)["isError"]


def test_library(app):
    params = {
        "role": "linker",
        "name": "fragment",
        "source": "synthetic",
        "license": "test",
        "version": "1",
        "sites": [row("X", 0), row("C", 1), row("X", 2)],
    }
    a = ok(app, "mof_import_block", **params)
    ok(app, "mof_import_block", **dict(params, source="other"))
    ok(app, "mof_import_block", **dict(params, charge_e=0))
    s = ok(app, "mof_find_blocks", role="linker", connections=2)
    assert s["total"] == 2 and sorted(len(g["versions"]) for g in s["blocks"]) == [1, 2]
    assert a["charge_e"] is None
    result = ok(app, "mof_convert_block", block_uri=a["block_uri"], target="pormake")
    assert app.resource(result["xyz_uri"])["xyz"].startswith("3")
    assert (
        ok(app, "mof_convert_block", block_uri=a["block_uri"], target="mofdiff")["status"]
        == "unverified"
    )
    assert app.call("mof_import_block", dict(params, bonds=[[1, 9]]))["isError"]


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    app = App(tmp_path_factory.mktemp("edits"), packages=("mofun",))
    a = Atoms(
        "ZnCCHHe",
        positions=[[2, 4, 4], [4, 4, 4], [5.4, 4, 4], [6.5, 4, 4], [9, 9, 9]],
        cell=[12] * 3,
        pbc=True,
    )
    sid = publish(app, a, {"synthetic": True})["structure_model_id"]
    s = crystal(app, sid)
    ids = [int(abs(s.cart_coords[:, 0] - x).argmin()) for x in [2, 4, 5.4, 6.5, 9]]
    yield app, sid, ids
    app.db.close()


@pytest.mark.parametrize(
    "op",
    [
        "replace_metal",
        "functionalize",
        "replace_linker",
        "mixed_linkers",
        "guest",
        "defect",
        "compensate",
    ],
)
def test_edits(model, op):
    app, sid, (zn, c, d, h, g) = model
    fields = {
        "replace_metal": {"indices": [zn], "metal": "Cu"},
        "functionalize": {"indices": [h], "insert": [row("F", 6.7)]},
        "replace_linker": {"indices": [c, d, h], "insert": [row("N", 4), row("C", 5.4)]},
        "mixed_linkers": {
            "indices": [d],
            "eligible_groups": [[d], [c]],
            "fraction": 0.5,
            "insert": [row("N", 5.4)],
        },
        "guest": {"indices": [g], "insert": [row("Ar", 9, 9, 9)]},
        "defect": {"indices": [d, h]},
        "compensate": {"insert": [row("O", 2, 6)]},
    }
    args = dict(structure_model_id=sid, operation=op, basis="synthetic geometry only", **fields[op])
    assert ok(app, "mofun_edit", **args)["status"] == "needs_confirmation"
    result = ok(app, "mofun_edit", **args, confirmed=True)
    assert result["structure_model_id"] != sid and len(crystal(app, sid)) == 5
    assert result["charge_status"] == "unknown"


def test_reject_bad_edits(model):
    app, sid, (_, c, d, _, _) = model
    args = {"structure_model_id": sid, "confirmed": True, "basis": "test"}
    for extra in [
        {"operation": "guest", "indices": [c]},
        {"operation": "replace_metal", "indices": [c], "metal": "Fe"},
        {
            "operation": "mixed_linkers",
            "indices": [c],
            "eligible_groups": [[c], [d]],
            "fraction": 0.3,
            "insert": [row("C", 4)],
        },
        {"operation": "compensate", "insert": [row("O", 2)]},
    ]:
        assert app.call("mofun_edit", dict(args, **extra))["isError"]


def test_real_match(app):
    pytest.importorskip("mofun")
    a = Atoms("CH", positions=[[0.5, 4, 4], [11.4, 4, 4]], cell=[12] * 3, pbc=True)
    sid = publish(app, a, {"test": True})["structure_model_id"]
    r = ok(app, "mofun_match", structure_model_id=sid, pattern=[row("C", 0), row("H", 1.1)])
    assert r["count"] == 1


def test_real_assembly(app):
    pytest.importorskip("autografs")
    from pymatgen.analysis.structure_matcher import StructureMatcher

    spec = {"topology": "pcu", "blocks": ["Zn_mof5_octahedral", "Benzene_linear"]}
    ok(app, "autografs_import", name="Benzene_linear")
    result = ok(app, "autografs_build", combinations=[spec, dict(spec, blocks=["unknown"])])
    assert result["returned"] == 1 and result["items"][1]["status"] == "failed"
    parent = result["items"][0]
    assert parent["periodic_dimensions"] == [3]
    ok(
        app,
        "autografs_edit",
        native_uri=parent["native_uri"],
        operation="defect",
        indices=[1],
        confirmed=True,
        basis="test",
    )
    aminated = ok(
        app,
        "autografs_edit",
        native_uri=parent["native_uri"],
        operation="functionalize",
        indices=parent["terminal_h"][:1],
        group="amine",
        confirmed=True,
        basis="test",
    )
    assert "N" in aminated["formula"]
    d = ok(app, "autografs_deconstruct", structure_model_id=parent["structure_model_id"])
    blocks = {b["role"]: b["block_uri"] for b in d["blocks"]}
    spec["blocks"] = [blocks["node"], blocks["linker"]]
    r = ok(app, "autografs_build", combinations=[spec, dict(spec, confirmed=True)])
    assert r["returned"] == 1
    ref = crystal(app, parent["structure_model_id"])

    def compare(item):
        other = crystal(app, item["structure_model_id"])
        print(
            "Volume A^3",
            ref.volume,
            other.volume,
            "normalized RMS and maximum",
            StructureMatcher(scale=False).get_rms_dist(ref, other),
        )
        assert ref.composition == other.composition and item["periodic_dimensions"] == [3]
        assert StructureMatcher(scale=False).fit(ref, other)

    compare(r["items"][1])
    import importlib.util

    if not importlib.util.find_spec("pormake"):
        pytest.skip("Install pormake for cross-backend verification")
    ok(app, "pormake_import", name="N101")
    p = {
        "topology": "pcu",
        "nodes": [blocks["node"]],
        "linker": blocks["linker"],
        "confirmed": True,
    }
    compare(ok(app, "pormake_build", combinations=[p])["items"][0])


@pytest.mark.parametrize("failure", [None, "ENGINE_FAILED", "ENGINE_TIMEOUT"])
def test_ai_jobs(app, monkeypatch, tmp_path, failure):
    from pathlib import Path

    from porous.modules.design import inference
    from porous.modules.engines import Fault
    from porous.modules.util import comm, worker

    model = tmp_path / "models"
    for path in (
        "models/flow_module.py",
        "data/sampler.py",
        "models/seq_module.py",
        "data/dataset_gen.py",
        "data/metals/gen/metal_lib_train.pkl",
        "data/seqs/vocab.json",
    ):
        file = model / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("fixture")
    for folder in (
        "csp/sp_module",
        "gen/sp_module",
        "gen/seq_module_uncond",
        "gen/seq_module_cond",
    ):
        d = model / "logs" / folder
        d.mkdir(parents=True)
        for f in ("ckpt.pt", "config.yaml"):
            (d / f).write_text("fixture")
    monkeypatch.setenv("MOFFLOW2_ROOT", str(model))
    monkeypatch.setenv("MOFFLOW2_PYTHON", sys.executable)
    assert len(inference.identity("mofflow2")["modes"]) == 3
    general = model / "logs/gen/sp_module/ckpt.pt"
    general.unlink()
    assert inference.identity("mofflow2")["modes"] == ["known_blocks"]
    general.write_text("fixture")

    def plan(mode, **kw):
        r = app.call("mofflow2_generate", dict(mode=mode, count=2, seed=42, timeout_s=40, **kw))
        assert not r["isError"], r
        data = r["structuredContent"]
        assert data["job"]["resources"]["gpu_required"]
        return {
            "job_id": data["job"]["job_id"],
            "confirmation_token": data["confirmation_token"],
            "confirmed": True,
        }

    a = plan("conditional", target_mmol_g=2)
    assert app.call("submit_job", dict(a, confirmed=False))["isError"]
    assert app.run("cancel_job", {"job_id": a["job_id"]})["job"]["state"] == "cancelled"
    b = plan("known_blocks", sequence="[Zn]<SEP>C")
    assert b == plan("known_blocks", sequence="[Zn]<SEP>C")
    (model / "logs/csp/sp_module/ckpt.pt").write_text("changed")
    assert app.call("submit_job", b)["structuredContent"]["code"] == "CAPABILITY_UNAVAILABLE"
    c = plan("unconditional")
    monkeypatch.setattr(comm, "launch", lambda *args: None)
    assert not app.run("submit_job", c)["already_submitted"]
    assert app.run("submit_job", c)["already_submitted"]

    def simulate_partial(app, jid, path, timeout, command):
        from pymatgen.core import Structure
        from pymatgen.io.cif import CifWriter

        s = Structure.from_file(
            str(Path(__file__).resolve().parents[1] / "references/mof.cif"), primitive=False
        )
        (path / "sample_1.cif").write_text(str(CifWriter(s)))
        (path / "sample_1.json").write_text(
            '{"sequence":"synthetic","atoms_per_block":[' + str(len(s)) + "]}"
        )

        if failure:
            (path / ".partial_0.cif").write_text("incomplete")
            raise Fault(failure, "Interrupted inference")

    monkeypatch.setattr(worker, "run_cli", simulate_partial)
    worker.run(app, c["job_id"])
    res = app.call("get_job_result", {"job_id": c["job_id"]})["structuredContent"]
    assert res["job"]["state"] == "failed", res
    step = res["steps"][0]
    if failure:
        assert step["reason"] == "Interrupted inference"
    assert step.get("result", {}).get("registered") == 1, step
    rows = app.resource(step["result"]["samples_uri"])["samples"]
    assert rows[0]["status"] == "failed" and "structure_model_id" in rows[1]


def test_adk_stdio(tmp_path):
    import asyncio
    from pathlib import Path

    pytest.importorskip("google.adk")
    from google.adk.tools.mcp_tool import McpToolset
    from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
    from mcp import StdioServerParameters

    async def run():
        params = StdioConnectionParams(
            server_params=StdioServerParameters(
                command=sys.executable,
                args=["server.py", "--workspace", str(tmp_path), *["--" + name for name in DESIGN]],
                cwd=str(Path(__file__).resolve().parents[1]),
            ),
            timeout=90,
        )
        ts = McpToolset(connection_params=params)
        try:
            found = {t.name: t for t in await ts.get_tools()}
            assert {
                "autografs_build",
                "pormake_build",
                "mofun_edit",
                "mofflow2_generate",
                "mofdiff_generate",
            } <= found.keys()
            result = await found["mof_find_blocks"].run_async(args={}, tool_context=None)
            if hasattr(result, "model_dump"):
                result = result.model_dump(mode="json", by_alias=True)
            assert result["structuredContent"]["result"]["total"] == 0
        finally:
            await ts.close()

    asyncio.run(run())


def test_reject_short_periodic_contacts(app):
    a = Atoms("ZnZn", positions=[[0, 0, 0], [0.9, 0, 0]], cell=[3.5, 10, 10], pbc=True)
    result = publish(app, a, {"test": True})
    assert result["periodic_dimensions"] == [1]
    assert result["status"] == "rejected_geometry"
    assert "SHORT_CONTACT" in result["geometry_issues"]


def test_reject_finite_structure(app):
    a = Atoms("CC", positions=[[0, 0, 0], [1.4, 0, 0]], cell=[10, 10, 10], pbc=True)
    result = publish(app, a, {"test": True})
    assert result["status"] == "rejected_geometry"
    assert "NO_PERIODIC_FRAMEWORK" in result["geometry_issues"]
