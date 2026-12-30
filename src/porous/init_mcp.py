"""Newline-delimited local stdio transport, supporting per-request and session clients."""

import base64

from porous import __version__
from porous.service import CORE, SPEC, Fault, dump

INFO = {"name": "porous-materials-mcp", "version": __version__}
CAPS = {"tools": {}, "resources": {}, "prompts": {}}
META = {"io.modelcontextprotocol/serverInfo": INFO}
LEGACY = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
TEMPLATES = {
    "materials": "material_id",
    "structures": "structure_model_id",
    "manuals": "tool",
    "results": "id",
    "properties": "property_id",
    "calculations": "calculation_id",
    "isotherms": "isotherm_dataset_id",
    "jobs": "job_id",
}
from .prompt import PROMPTS


class RPCError(Exception):
    pass


def dispatch(app, method, p):
    from porous.core.registry import prompt
    if method == "initialize":
        v = p.get("protocolVersion")
        return dict(
            protocolVersion=v if v in LEGACY else LEGACY[0],
            serverInfo=(
                {**INFO, "version": __version__} if app.adsorption or app.modern else INFO
            ),
            capabilities=CAPS,
        )
    if method == "server/discover":
        return dict(supportedVersions=[SPEC], capabilities=CAPS)
    if method == "ping":
        return {}
    if method == "tools/list":
        start = p.get("cursor")
        items = list(app.tools.values())
        if app.lazy and not start:
            return dict(
                tools=[
                    dict(
                        name=t["name"],
                        inputSchema=t["inputSchema"],
                        description=(
                            "core"
                            if app.names[t["name"]] in CORE
                            else t["name"].split("_")[0] if t["name"] in app.handlers
                            else "analysis"
                            if app.analysis
                            and t["name"]
                            in (
                                "cell_metrics",
                                "binary_selectivity",
                                "msd_fit",
                                "heat_from_henry",
                            )
                            else "adsorption"
                            if app.adsorption
                            else "validation"
                        )
                        + " · "
                        + t["description"].split(".")[0]
                        + ". Full definition via resources/read pore://tools/"
                        + t["name"],
                    )
                    for t in items
                ]
            )
        if start:
            raise RPCError(-32602, "Unknown page")
        if app.adsorption or app.packages:
            # Full schemas remain available through resources/read and validate every reply.
            items = [{k: v for k, v in t.items() if k != "outputSchema"} for t in items]
        return dict(tools=items)
    if method == "tools/call":
        name = p.get("name")
        if name not in app.tools:
            raise RPCError(-32602, "Unknown tool")
        return app.call(name, p.get("arguments", {}))
    if method == "resources/templates/list":
        ts = [
            dict(
                name=k,
                uriTemplate="pore://" + k + "/{" + v + "}",
                mimeType="application/json",
            )
            for k, v in TEMPLATES.items()
        ]
        ts.extend(
            [
                dict(
                    name="source",
                    uriTemplate="pore://structures/{structure_model_id}/file",
                ),
                dict(
                    name="full-tool",
                    uriTemplate="pore://tools/{name}",
                    mimeType="application/json",
                ),
            ]
        )
        return dict(resourceTemplates=ts)
    if method == "resources/list":
        return dict(
            resources=[
                dict(name=k, uri="pore://manuals/" + k, mimeType="application/json")
                for k,original in app.names.items() if original in CORE
            ]
        )
    if method == "resources/read":
        uri = p["uri"]
        if uri.startswith("pore://tools/"):
            name = uri.removeprefix("pore://tools/")
            if name not in app.tools:
                raise RPCError(-32002, "Tool not enabled")
            val = app.tools[name]
        else:
            val = app.resource(uri)
        entry = dict(uri=uri)
        if isinstance(val, bytes):
            entry.update(
                blob=base64.b64encode(val).decode(), mimeType="application/octet-stream"
            )
        else:
            entry.update(text=dump(val), mimeType="application/json")
        return dict(contents=[entry])
    if method == "prompts/list":
        return dict(
            prompts=[
                dict(
                    name=n,
                    description="Plan MOF and COF simulations and review results."
                    if n == "porous_assistant"
                    else prompt(app, t),
                )
                for n, t in PROMPTS.items()
                if n == "characterize_structure"
                or app.testing
                or (app.adsorption and n.startswith("porous_assistant"))
            ]
        )
    if method == "prompts/get":
        name = p["name"]
        if name == "porous_assistant_en":
            name = "porous_assistant"
        if name not in PROMPTS or (
            name != "characterize_structure"
            and not app.testing
            and not (app.adsorption and name.startswith("porous_assistant"))
        ):
            raise RPCError(-32602, "No enabled prompt")
        return dict(
            messages=[dict(role="user", content=dict(type="text", text=prompt(app,PROMPTS[name])))]
        )
    raise RPCError(-32601, "Unknown method")


def handle(app, x):
    if (
        not isinstance(x, dict)
        or x.get("jsonrpc") != "2.0"
        or not isinstance(x.get("method"), str)
    ):
        return dict(
            jsonrpc="2.0", id=None, error=dict(code=-32600, message="Invalid request")
        )
    if "id" not in x:
        return None
    response = dict(jsonrpc="2.0", id=x["id"])
    try:
        m = x["method"]
        p = x.get("params", {})
        v = p.get("_meta", {}).get("io.modelcontextprotocol/protocolVersion")
        if v and v != SPEC:
            response["error"] = dict(
                code=-32022,
                message="Unsupported protocol version",
                data={"supported": [SPEC, *LEGACY], "requested": v},
            )
            return response
        r = dispatch(app, m, p)
        if v or m == "server/discover":
            r.update(resultType="complete", _meta=META)
            if m in (
                "tools/list",
                "resources/templates/list",
                "resources/list",
                "resources/read",
                "prompts/list",
                "server/discover",
            ):
                r.update(cacheScope="private", ttlMs=0)
        response["result"] = r
    except RPCError as e:
        response["error"] = dict(code=e.args[0], message=e.args[1])
    except (KeyError, TypeError, ValueError, AttributeError, Fault) as e:
        response["error"] = dict(code=-32602, message=str(e)[:200])
    return response
