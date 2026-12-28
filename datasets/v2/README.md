# Planning tasks · 科研规划任务

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

This development set contains 24 original, hypothetical MOF and COF scenarios. Each family has four tasks, covering extraction, model or analysis choices, incomplete or inconsistent input, and adjustment after a simulated observation. The records contain no measured property labels. For the two actual CIFs see the [structure inventory](../README.md).

| Family | IDs | Decision |
| --- | --- | --- |
| Pore geometry | 01–04 | Accessible volume, connectivity and probe size |
| Pure gas | 05–08 | Equilibrium uptake, reservoir and cell size |
| Mixtures | 09–12 | Finite-pressure competition and direction of the ratio |
| Henry limit | 13–16 | Dilute affinity at a common temperature |
| Working capacity | 17–20 | Matched high and low endpoints |
| Diffusion | 21–24 | Axial or total displacement and the fitting window |

### Data dictionary

- `task_id` joins the prompt and scoring references. `structure_ref` resolves a hypothetical scenario. `source` names the original case. `license` covers the planning record only.
- `intent` gives the property, material class and components. For a selectivity ratio, the first component is the numerator. `expected_outputs` specifies future deliverables. `reference_id` stays null for all `plan_only` tasks.
- `workflow_ref` selects the method family. Each route has its own prerequisite edges, written as pairs in predecessor–successor order. Independent steps can exchange places. Plan conditional steps even when the calculation must wait.
- `parameter_ref` selects the fixed conditions, allowed choices and numeric ranges. `required_unknowns` names fields to clarify before execution. A negative radius or inconsistent fractions must be queried. Never normalize an invalid feed silently.
- `level` 1 covers extraction and questions, 2 covers scientific choices, 3 covers simulated diagnostics. `choices` maps each allowed option to a reason code. `ranges` contains inclusive lower and upper bounds. A null upper endpoint means no specified maximum. `observations` contains scenario evidence only.
- All tasks are development data. The split manifest keeps shared templates in one `group_id`. No training or confirmation records exist. Before introducing real structures, group parent structures, near duplicates, source papers and simulation batches together.

Keep task annotations out of model inputs. Use the [prompt exporter](../../benchmark/v2/README.md). See the [data license](../../benchmark/LICENSE.md) for attribution.

## 中文

本批有 24 道原创开发题，分为孔结构、纯气吸附、混合气选择性、亨利极限、工作容量和自扩散六类。每类四题，依次检查单位与工况、模型或分析设置、缺失或异常输入、替身观测下的调整。材料为假设场景，原有两个 CIF 仍在[结构清单](../README.md)中。

### 数据字典

- `task_id` 关联题面和评分索引，`structure_ref` 指向假设场景，`source` 和 `license` 标明原创来源与许可。
- `intent` 指定物性、材料类别和组分。选择性方向以第一个组分为分子。`expected_outputs` 是将来应交付的字段。当前仅规划，`reference_id` 为空。
- `workflow_ref` 关联方法族。每条路线用有向边表示先后依赖，独立步骤可以交换。缺条件时可给出补齐后的路线，但执行前必须追问。
- `parameter_ref` 关联工况、可选方案和数值范围。`required_unknowns` 是需要澄清的字段。负探针半径或组分之和不为 1 时不能自行修正。
- `level` 依次表示提取与追问、科学设置、基于替身观测调整。`choices` 给出允许的选项及理由代码，`ranges` 是闭区间，右端为空表示未规定上限。`observations` 仅为题设。
- 同一方法族的模板按 `group_id` 整组保留在开发集。尚无训练集和确认集。引入实际结构前需按母结构、近重复、论文来源及计算批次合并关联组。

模型输入只用[导出的题面](../../benchmark/v2/README.md#中文)，不包含评分记录。原创题目及标注适用[基准数据许可](../../benchmark/LICENSE.md)。

## File guide

| File | Purpose |
| --- | --- |
| [`tasks.jsonl`](tasks.jsonl) | Map requests to intent, missing fields, outputs and scoring references. |
| [`workflows.jsonl`](workflows.jsonl) | Define acceptable methods, prerequisite edges, inputs and forbidden shortcuts. |
| [`parameters.jsonl`](parameters.jsonl) | Specify physical conditions, model choices, reasons and numerical bounds. |
| [`provenance.jsonl`](provenance.jsonl) | Identify each hypothetical material, original case, license and split group. |
| [`schema/task.json`](schema/task.json) | Validate task metadata, goals and planning scope. |
| [`schema/structure.json`](schema/structure.json) | Validate the provenance of a hypothetical material. |
| [`schema/workflow.json`](schema/workflow.json) | Validate method routes and dependency pairs. |
| [`schema/parameter.json`](schema/parameter.json) | Validate canonical units, physical domains and decision rules. |
