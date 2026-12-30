# MCP server and scientific tools

Start the stdio server with `porous-mcp` after installation or run `python server.py` from the repository root.

[Startup](main.py) → [JSON-RPC](init_mcp.py) → [routing](service.py) → [calculation](modules/README.md) → [summary](modules/util/summary.py).

The server lists one English simulation prompt, `porous_assistant`. Existing clients can also request it as `porous_assistant_en`. Use English field labels for automatic extraction and explicit units for resolution checks.

## File guide

### Service entry points

| File or directory | Purpose |
| --- | --- |
| [`main.py`](main.py) | Parse workspace and profile options and read newline-delimited JSON-RPC requests. |
| [`init_mcp.py`](init_mcp.py) | Handle MCP initialization, tool discovery and calls, resources and prompts. |
| [`service.py`](service.py) | Assemble the enabled tools, validate inputs and return structured results or errors. |
| [`server.py`](server.py) | Support `python -m porous.server` and the earlier Python import paths. |
| [`contracts.py`](contracts.py) | Define core and validation-only tool contracts and shared fields. |
| [`env.py`](env.py) | Locate Zeo++, MOFid and the structure worker from configuration and installed packages. |
| [`__init__.py`](__init__.py) | Expose the server version for initialization and provenance. |

### Science and agent integration

| File or directory | Purpose |
| --- | --- |
| [`modules/`](modules/README.md) | Find structure, pore, adsorption, diffusion and job execution code. |
| [`workflows/`](workflows/README.md) | Plan scientific steps, review risks and aggregate isotherms and working capacities. |
| [`schemas/`](schemas/README.md) | Check the fields and constraints of domain objects. |
| [`data/`](data/README.md) | Inspect bundled model definitions, checksums and the evidence behind recommendations. |
| [`prompt.py`](prompt.py) | Maintain shared English agent instructions and discoverable MCP prompts. |
| [`adk_guard.py`](adk_guard.py) | Check whether an ADK turn changes the requested pore-size histogram resolution. |
| [`grounding.py`](grounding.py) | Bind labelled measurements to read-only operations and extract fields with units. |
| [`manuals.json`](manuals.json) | Record upstream documentation sources, versions and licensing notes. |

### Shared infrastructure

| File | Purpose |
| --- | --- |
| [`core/__init__.py`](core/__init__.py) | Group shared service infrastructure. |
| [`core/registry.py`](core/registry.py) | Map legacy and software-qualified names without duplicate registration. |
| [`core/artifacts.py`](core/artifacts.py) | Verify content-addressed resources and registered crystals. |
| [`core/capabilities.py`](core/capabilities.py) | Detect local executables independently from file support. |
| [`core/results.py`](core/results.py) | Build and validate optional software tool responses. |
| [`core/jobs.py`](core/jobs.py) | Bind approved local commands to immutable inputs and execution limits. |
