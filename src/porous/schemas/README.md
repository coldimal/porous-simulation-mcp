# 领域对象的 JSON Schema

这里约定数据的字段、类型和必填项。检查某项操作需要哪些参数时，再看 [核心工具定义](../contracts.py) 和 [吸附工具注册表](../modules/registry.py)。

| 文件或目录 | 用途 |
| --- | --- |
| [`material.json`](material.json) | 材料身份、类别、来源与外部标识。 |
| [`structure_model.json`](structure_model.json) | 与材料关联的具体结构版本、内容哈希和处理记录。 |
| [`conditions.json`](conditions.json) | 描述温度、压力、吸附质等计算条件。 |
| [`calculation.json`](calculation.json) | 标识一次计算及其结构、计算类型和溯源信息。 |
| [`job.json`](job.json) | 描述作业状态、确认信息与执行进度。 |
| [`property.json`](property.json) | 约定单个物性结果的数值、单位、方法和条件。 |
| [`isotherm_dataset.json`](isotherm_dataset.json) | 保存同一组分和吸附口径下按压力组织的等温线点。 |
| [`provenance.json`](provenance.json) | 记录引擎版本、参数和计算依据，便于复算。 |
| [`error.json`](error.json) | 定义错误码、原因、可重试性和替代建议。 |


Schema 中保留的引擎名称不代表当前环境可执行。请用 `health_check` 确认可用性。
