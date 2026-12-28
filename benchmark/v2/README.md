# Offline planning benchmark · 离线规划评测

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Use Python 3.12 with `jsonschema` from the repository root. The [24 development tasks](../../datasets/v2/README.md) cover three planning dimensions. No server, model credentials or simulation engine are needed. [Review the checks and limits](REPORT.md).

```bash
python -m benchmark.v2 --check
python -m benchmark.v2 --prompts --track workflow
python -m benchmark.v2 --prompts --track parameter
python -m benchmark.v2 --score answers.jsonl --track parameter
python -m pytest -q tests/test_planning.py
```

Give the agent the exported fields and the same [response vocabulary](vocabulary.json) across cases. `intent` and `workflow` receive the request alone. `parameter` additionally receives a fixed method for controlled evaluation. The default `all` asks for the three plans together without a method hint. Keep separate submissions for each track. Never pass the annotations, references, example builder or error feedback into an evaluated run.

Each JSONL line contains `task_id` and `response`. Supply only the requested sections within `response`. This development example shows a valid parameter answer. Changing the pressure basis to `gauge` fails with `wrong_basis:pressure_basis`.

```json
{"task_id":"V2-05","response":{"parameter":{"fixed_conditions":{"temperature":{"value":310,"unit":"K"},"pressure":{"value":250,"unit":"kPa"},"pressure_basis":"absolute","uptake_basis":"absolute","cutoff":{"value":1.15,"unit":"nm"}}}}}
```

- `intent` contains `intent` (property, ordered components and material_class), `expected_outputs`, `fixed_conditions` and `ask`.
- `workflow` contains `method`, `inputs` and an ordered list of `steps`. The scorer checks the selected route's dependency graph. It ignores input order.
- `parameter` contains `fixed_conditions`, `ask`, `choices` and `settings`. Each choice has `option` and `reason` codes. Use numeric values for settings. Empty questions, choices and settings may be omitted. See the [data dictionary](../../datasets/v2/README.md).
- Quantities pair `value` with `unit`. Supported units include Pa, kPa, MPa, bar, atm, K, °C, nm, pm and Å. Pressure basis and uptake basis must match. Conversion uses relative tolerance 1e-12. Each unknown belongs in `ask` and must be absent from fixed values.

The report counts missing rows as failures across all requested tracks. Duplicate or unknown IDs invalidate the submission. `first_failure` follows the scoring order. Unassessed dimensions are listed separately. No weighted score is calculated.

## 中文

在仓库根目录使用安装了 `jsonschema` 的 Python 3.12 环境，执行上面的命令。`--check` 检查数据和评分器，`--prompts` 导出题面，`--score` 读取本地 JSONL 作答。无需模型密钥、MCP 服务或模拟引擎。[验收报告](REPORT.md)列出范围和限制。

- `intent` 只看需求，填写目标、按方向排列的组分、材料类别、产出、工况和追问项。
- `workflow` 只看需求，填写方法、输入和有序步骤。评分检查依赖关系，允许合法替代路线。
- `parameter` 额外给定方法，填写工况、追问项、选项及理由代码和数值设置。物理量可用等价单位。空列表和空设置可省略。上面的样例将绝压改成表压会被拒绝。
- 默认 `all` 一次检查三个维度，不提供方法提示。分项测试应独立提交。缺题计入该维失败，重复或未知题号会拒绝整份提交。报告列出首个失败位置、逐题错误和各维分母。工具、分析与恢复本轮不计分。

给模型导出的题面和全体题目共用的[作答词表](vocabulary.json)。开发参考、示范生成器和判分反馈不得回灌到评测中。字段定义见[数据字典](../../datasets/v2/README.md#中文)。

## File guide

| File | Purpose |
| --- | --- |
| [`cases.jsonl`](cases.jsonl) | Supply natural-language requests and case IDs only. |
| [`vocabulary.json`](vocabulary.json) | List response labels without case mappings, pairings or step order. |
| [`method_context.jsonl`](method_context.jsonl) | Provide a method hint for the parameter control only. |
| [`references.jsonl`](references.jsonl) | Link case IDs to scoring fields in the development catalog. |
| [`split_manifest.json`](split_manifest.json) | Track group membership and reserve empty training and test splits. |
| [`legacy.sha256`](legacy.sha256) | Record the pre-change hashes of legacy data, source modules and schemas. |
| [`catalog.py`](catalog.py) | Check schemas, references, scientific constraints and split isolation. |
| [`scorers.py`](scorers.py) | Diagnose intent, workflow and parameter errors independently. |
| [`selfcheck.py`](selfcheck.py) | Probe the scorers with synthetic valid and invalid plans. |
| [`__main__.py`](__main__.py) | Export prompts, validate the catalog and grade JSONL submissions. |
| [`REPORT.md`](REPORT.md) | Summarize the baseline, acceptance checks and deferred work. |
