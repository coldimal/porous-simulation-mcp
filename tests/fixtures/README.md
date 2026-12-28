# Protocol fixtures · 协议测试材料

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Check request and response shapes here. All numbers are illustrative. Query the running server for available tools.

## 中文

接口样例只展示输入输出的形状。数值是示意值，不能用作材料物性参考。以当前服务列出的工具为准。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`mcp-schema.json`](mcp-schema.json) | Validate protocol messages against the upstream MCP schema. |
| [`MCP-LICENSE`](MCP-LICENSE) | Preserve the upstream license for the protocol schema. |
| [`examples/01_register_structure.json`](examples/01_register_structure.json) | Register a relative workspace path and distinguish the returned material and structure IDs. |
| [`examples/02_pore_geometry.json`](examples/02_pore_geometry.json) | Illustrate pore dimensions, units, calculation methods and provenance. |
| [`examples/03_identify_material.json`](examples/03_identify_material.json) | Show a material identification request and its identifiers. |
| [`examples/04_bet_surface_area.json`](examples/04_bet_surface_area.json) | Illustrate a proposed BET surface area extension unavailable in the production tool list. |
| [`examples/05_gcmc_prepare_submit.json`](examples/05_gcmc_prepare_submit.json) | Illustrate legacy isotherm preparation, approval, repeat submission and expiry. |
| [`examples/06_guardrail_refusal.json`](examples/06_guardrail_refusal.json) | Show the expected `NOT_APPLICABLE` response when MOFid is requested for a COF. |
| [`examples/07_health_check.json`](examples/07_health_check.json) | Illustrate service capabilities and engine versions. |
| [`invalid/01_register_structure.json`](invalid/01_register_structure.json) | Reject `kind=file` in place of `kind=path` for a relative workspace path. |
| [`invalid/02_pore_geometry.json`](invalid/02_pore_geometry.json) | Detect mismatched probe radii in the reported conditions and provenance. |
