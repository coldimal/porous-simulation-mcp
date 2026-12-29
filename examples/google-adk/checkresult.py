"""No model or remote provider required. Counts tokens with a named local encoding."""

import asyncio, sys, os, json, tempfile
from pathlib import Path
from importlib.metadata import version

root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(root / "src"))
from porous.service import CORE, dump, size
from porous.server import App
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters
import tiktoken

os.environ.setdefault("TIKTOKEN_CACHE_DIR", str(Path.home() / ".cache/porous-tiktoken"))


async def sample(workspace, test=False, filtered=False):
    params = StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=["server.py", "--compat", "legacy", "--workspace", workspace]
            + (["--validation-only"] if test else []),
            cwd=str(root),
        ),
        timeout=90,
    )
    ts = McpToolset(connection_params=params, tool_filter=list(CORE) if filtered else None)
    try:
        tools = await ts.get_tools()
        names = [t.name for t in tools]
        print(names, flush=True)
        assert set(names) == set(CORE) | (
            {"prepare_calculation", "submit_job"} if test and not filtered else set()
        )
        decl = [
            t._get_declaration().model_dump(mode="json", exclude_none=True, by_alias=True)
            for t in tools
        ]
        result = await next(t for t in tools if t.name == "health_check").run_async(
            args={}, tool_context=None
        )
        if hasattr(result, "model_dump"):
            result = result.model_dump(mode="json", exclude_none=True, by_alias=True)
        print(str(result)[:200], flush=True)
        assert "structured_content_max_bytes" in str(result)
        trace = []

        async def invoke(name, **arguments):
            response = await next(t for t in tools if t.name == name).run_async(
                args=arguments, tool_context=None
            )
            if hasattr(response, "model_dump"):
                response = response.model_dump(mode="json", exclude_none=True, by_alias=True)
            trace.append(dict(tool=name, arguments=arguments, response=response))
            assert not response["isError"] and response["content"][0]["text"], str(response)[:500]
            return response["structuredContent"]

        if not test:
            for kind in ("mof", "cof"):
                source = (root / "references" / (kind + ".cif")).read_bytes()
                (Path(workspace) / (kind + ".cif")).write_bytes(source)
                reg = await invoke(
                    "register_structure",
                    source={"kind": "path", "path": kind + ".cif"},
                    material_class_hint=kind,
                )
                kw = dict(structure_model_id=reg["structure_model"]["structure_model_id"])
                await invoke("inspect_structure", **kw)
                probe = {"name": "geometric-sphere", "radius_angstrom": 1.2}
                await invoke("pore_geometry", **kw, probe=probe, engine="zeopp")
                await invoke("identify_material", **kw)
                if kind == "cof":
                    for n in ("pore_surface_volume", "pore_size_distribution"):
                        await invoke(
                            n,
                            **kw,
                            probe=probe,
                            engine="zeopp",
                            engine_options={"zeopp": {"sampling_points": 10000}},
                        )
                    await invoke(
                        "simulate_pxrd", **kw, wavelength_angstrom=1.5406, two_theta_range=[2, 40]
                    )
            page = await invoke("list_objects", object_type="structure_model")
            assert page["total_count"] == 2
            (Path(workspace) / "guest.cif").write_bytes(source + b"\nHe1 He 0.0 0.0 0.50\n")
            guest = await invoke(
                "register_structure",
                source={"kind": "path", "path": "guest.cif"},
                material_class_hint="cof",
            )
            sid = guest["structure_model"]["structure_model_id"]
            check = await invoke("inspect_structure", structure_model_id=sid)
            indices = check["report"]["finite_components"][0]
            child = await invoke(
                "curate_structure",
                structure_model_id=sid,
                operations=[dict(operation="remove_solvent", indices=indices)],
            )
            assert child["structure_model"]["parent_structure_model_id"] == sid
        return dict(tools=names, health=result, declarations=decl, trace=trace)
    finally:
        await ts.close()


async def run(out):
    with tempfile.TemporaryDirectory() as d:
        result = {"versions": {n: version(n) for n in ["mcp", "google-adk", "tiktoken"]}}
        app = App(d)
        result["wire_format"] = (
            "compact UTF-8 JSON tools/list result incl. resultType and serverInfo"
        )
        from porous.server import handle, SPEC

        full = handle(
            app,
            dict(
                jsonrpc="2.0",
                method="tools/list",
                id=1,
                params={"_meta": {"io.modelcontextprotocol/protocolVersion": SPEC}},
            ),
        )["result"]
        result["list_bytes"] = size(full)
        for name, mode, filtering in [
            ("core", False, False),
            ("unfiltered", True, False),
            ("filtered", True, True),
        ]:
            result[name] = await sample(d, mode, filtering)
        enc = tiktoken.get_encoding("o200k_base")
        result["encoding"] = enc.name
        result["core_declaration_tokens"] = len(enc.encode(dump(result["core"]["declarations"])))
        result["list_tokens"] = len(enc.encode(dump(full)))
        print(result["list_bytes"], result["core_declaration_tokens"], result["list_tokens"])
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    asyncio.run(run(Path(sys.argv[1])))
