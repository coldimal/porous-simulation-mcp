# Requests and responses · 请求与返回示例

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

These records test message formats. Historical examples do not establish default conditions or experimental reference values.

## 中文

这些记录用于检查接口格式。历史示例里的参数和模拟结果不能作为默认工况或实验标签。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`01_register_structure.json`](01_register_structure.json) | Register a relative workspace path and distinguish the returned material and structure IDs. |
| [`02_pore_geometry.json`](02_pore_geometry.json) | Illustrate pore dimensions, units, calculation methods and provenance. |
| [`03_identify_material.json`](03_identify_material.json) | Show a material identification request and its identifiers. |
| [`04_bet_surface_area.json`](04_bet_surface_area.json) | Illustrate a proposed BET surface area extension unavailable in the production tool list. |
| [`05_gcmc_prepare_submit.json`](05_gcmc_prepare_submit.json) | Illustrate legacy isotherm preparation, approval, repeat submission and expiry. |
| [`06_guardrail_refusal.json`](06_guardrail_refusal.json) | Show the expected `NOT_APPLICABLE` response when MOFid is requested for a COF. |
| [`07_health_check.json`](07_health_check.json) | Illustrate service capabilities and engine versions. |
