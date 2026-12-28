# Domain objects · 领域对象的 JSON Schema

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Check field types and required values here. See [core contracts](../contracts.py) and [adsorption registry](../modules/registry.py) for tool arguments. Check `health_check` for engines available locally.

## 中文

这里约定数据的字段、类型和必填项。检查某项操作需要哪些参数时，再看 [核心工具定义](../contracts.py) 和 [吸附工具注册表](../modules/registry.py)。

Schema 中保留的引擎名称不代表当前环境可执行。请用 `health_check` 确认可用性。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`material.json`](material.json) | Describe material identity, class, sources and external identifiers. |
| [`structure_model.json`](structure_model.json) | Link a concrete structure version to its material, content hash and transformations. |
| [`conditions.json`](conditions.json) | Define temperature, pressure, adsorbates and other calculation conditions. |
| [`calculation.json`](calculation.json) | Identify a calculation, its structure, calculation type and provenance. |
| [`job.json`](job.json) | Describe job state, confirmation and progress. |
| [`property.json`](property.json) | Define the value, unit, method and conditions of a single property. |
| [`isotherm_dataset.json`](isotherm_dataset.json) | Group pressure points for one adsorbate and loading convention. |
| [`provenance.json`](provenance.json) | Record engine versions, parameters and the basis for reproducing a result. |
| [`error.json`](error.json) | Specify error codes, explanations, retry guidance and alternatives. |
