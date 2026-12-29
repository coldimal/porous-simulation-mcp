"""Opt-in local RASPA3 smoke test. No LLM key, remote service or cluster required."""

import argparse
import asyncio
import json
import math
import os
import re
import sys
import time
from importlib.metadata import version
from pathlib import Path

import tiktoken
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from porous.init_mcp import dispatch
from porous.modules.catalog import example
from porous.service import App, dump, size

os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(Path.home() / ".cache/porous-tiktoken"))


def request(sid):
    pressures = [dict(value=x, unit="bar") for x in (1, 2)]
    return dict(
        structure_model_id=sid,
        engine="raspa3",
        charge_scheme="cif",
        force_field="Cu-BTC",
        conditions=dict(temperature_k=298.0, adsorbates=[dict(name="CO2", mole_fraction=1.0)]),
        pressures=pressures,
        capacity=pressures,
        mode="independent",
        loading_kind="both",
        initialization_cycles=50,
        cycles=100,
        seed=12345,
        cutoff_angstrom=12.0,
        timeout_s=60,
        helium=dict(probe="He-10.9-2.64", cycles=100, temperature_k=298.0),
    )


async def run(folder, confirm):
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "sample.cif").write_bytes((example("Cu-BTC") / "Cu-BTC.cif").read_bytes())
    params = StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=["server.py", "--compat", "legacy", "--workspace", str(folder), "--adsorption"],
            cwd=str(ROOT),
            env={
                k: v
                for k, v in os.environ.items()
                if k
                in (
                    "PATH",
                    "HOME",
                    "RASPA3_DATA",
                    "RASPA3_BIN",
                    "RASPA3_VERSION",
                    "OMP_NUM_THREADS",
                    "OPENBLAS_NUM_THREADS",
                )
            },
        ),
        timeout=90,
    )
    client = McpToolset(connection_params=params)
    trace = []
    try:
        tools = {t.name: t for t in await client.get_tools()}
        declarations = [
            t._get_declaration().model_dump(mode="json", exclude_none=True, by_alias=True)
            for t in tools.values()
        ]
        encoding = tiktoken.get_encoding("o200k_base")
        app = App(folder, adsorption=True)
        listing = dispatch(app, "tools/list", {})
        assert set(tools) == set(app.tools)
        budget = dict(
            tools=list(tools),
            adk=version("google-adk"),
            list_bytes=size(listing),
            adk_tokens=len(encoding.encode(dump(declarations))),
            tokenizer="o200k_base",
        )
        selected = [
            "health_check",
            "catalog",
            "check_charges",
            "isotherm",
            "submit_job",
            "get_job_status",
            "get_job_result",
            "cancel_job",
        ]
        filtered = McpToolset(connection_params=params, tool_filter=selected)
        try:
            subset = await filtered.get_tools()
            assert {t.name for t in subset} == set(selected)
            subset_decl = [
                t._get_declaration().model_dump(mode="json", exclude_none=True, by_alias=True)
                for t in subset
            ]
            budget.update(
                filtered_names=selected, filtered_tokens=len(encoding.encode(dump(subset_decl)))
            )
        finally:
            await filtered.close()
        print(budget, flush=True)
        (folder / "budget.json").write_text(dump(budget))

        async def call(name, **kw):
            reply = await tools[name].run_async(args=kw, tool_context=None)
            if hasattr(reply, "model_dump"):
                reply = reply.model_dump(mode="json", exclude_none=True, by_alias=True)
            data = reply["structuredContent"]
            assert not reply["isError"], str(data)[:500]
            assert size(data) <= 262144
            if name != "get_job_status":
                trace.append(dict(tool=name, args=kw, output=data))
            return data

        await call("health_check")
        await call("catalog", point_count=2)
        reg = await call(
            "register_structure",
            source=dict(kind="path", path="sample.cif"),
            material_class_hint="mof",
        )
        sid = reg["structure_model"]["structure_model_id"]
        await call("inspect_structure", structure_model_id=sid, rule_set="generic")
        assert (await call("check_charges", structure_model_id=sid, cutoff_angstrom=12.0))[
            "report"
        ]["state"] == "neutral"
        for mode in ("independent", "sequential"):
            args = request(sid)
            args["mode"] = mode
            plan = await call("validate_inputs", calculation_type="validate_inputs", **args)
            prep = await call("isotherm", **args)
            assert plan["plan"] == prep["plan"]
            jid = prep["job"]["job_id"]
            print(mode, jid, prep["plan"]["budget"], flush=True)
            if not confirm:
                print(prep["job"]["confirmation"]["summary"])
                continue
            approval = dict(
                job_id=jid, confirmed=True, confirmation_token=prep["confirmation_token"]
            )
            started = time.monotonic()
            assert not (await call("submit_job", **approval))["already_submitted"]
            assert (await call("submit_job", **approval))["already_submitted"]
            while (await call("get_job_status", job_id=jid))["job"]["state"] in (
                "queued",
                "running",
            ):
                await asyncio.sleep(0.5)
                assert time.monotonic() - started < 240
            r = await call("get_job_result", job_id=jid)
            print(mode, r["job"]["progress"], round(time.monotonic() - started, 3), flush=True)
            (folder / (mode + ".json")).write_text(json.dumps(r, ensure_ascii=False, indent=2))
            assert r["job"]["state"] == "succeeded"
            assert r["steps"][0]["reused"] == (mode == "sequential")
            assert {d["loading_kind"] for d in r["datasets"]} == {"absolute", "excess"}
            for d in r["datasets"]:
                assert app.resource("pore://isotherms/" + d["isotherm_dataset_id"]) == d
                assert (
                    d["points"][1]["loading"] - d["points"][0]["loading"]
                    == r["capacity"][d["loading_kind"]]["value"]
                )
            for step in r["steps"][1:]:
                data = step["result"]
                assert "value" in data["interaction"] and "value" in data["qst"]
                path = mode + step["id"] + ".txt"
                raw = app.resource(step["raw_uri"])["text"]
                (folder / path).write_text(raw)
                guest_mass = float(re.search(r"^    Mass:\s+(\S+)", raw, re.M)[1])
                cell_mass = float(re.search(r"^    mass:\s+(\S+)", raw, re.M)[1])
                for kind in ("absolute", "excess"):
                    units = data[kind]
                    for key, factor in [
                        ("mol/kg", 1),
                        ("mg/g", guest_mass),
                        ("molecules/unit_cell", cell_mass / 1000),
                        ("cm3_stp/g", 22.413969545),
                    ]:
                        assert math.isclose(
                            units[key]["value"] / factor, units["mmol/g"]["value"], rel_tol=2e-5
                        )
                        assert math.isclose(
                            units[key]["uncertainty"]["value"] / factor,
                            units["mmol/g"]["uncertainty"]["value"],
                            rel_tol=2e-5,
                        )
                expected = (
                    data["bulk_density_kg_m3"]
                    * data["helium_fraction"]
                    * (26.343**3)
                    * 1e-30
                    * 6.02214076e23
                    * 1000
                    / guest_mass
                )
                difference = (
                    data["absolute"]["molecules/unit_cell"]["value"]
                    - data["excess"]["molecules/unit_cell"]["value"]
                )
                assert math.isclose(difference, expected, abs_tol=2e-5)
                assert math.isclose(data["qst"]["value"], -data["qst"]["delta_h_ads_kj_mol"])
                imported = await call("import_raspa3_output", path=path)
                assert imported["result"] == data
            assert (await call("list_objects", object_type="isotherm_dataset"))["total_count"] >= 2
    finally:
        (folder / "trace.json").write_text(dump(trace))
        await client.close()


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument(
        "--confirm-example",
        action="store_true",
        help="Approve the two local Cu-BTC smoke jobs defined here.",
    )
    cli.add_argument(
        "--output", type=Path, default=ROOT / "evidence" / time.strftime("adsorption-%Y%m%d-%H%M%S")
    )
    args = cli.parse_args()
    asyncio.run(run(args.output.resolve(), args.confirm_example))
