# Server package · porous 服务包

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Start with installed `porous-mcp` or `python server.py` from the root. Both follow the same path.

[Startup](main.py) → [JSON-RPC](init_mcp.py) → [routing](service.py) → [calculation](modules/README.md) → [summary](modules/util/summary.py).

## 中文

[启动](main.py) → [接收 JSON-RPC](init_mcp.py) → [选择实现](service.py) → [计算](modules/README.md) → [生成结果摘要](modules/util/summary.py)。

运行已安装的 `porous-mcp` 或仓库根目录的 `python server.py`。二者使用同一个命令行入口。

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
| [`prompt.py`](prompt.py) | Maintain shared Chinese and English agent instructions and discoverable MCP prompts. |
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
