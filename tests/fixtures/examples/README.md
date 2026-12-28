# 请求与返回示例

这些记录用于检查接口格式。历史示例里的参数和模拟结果不能作为默认工况或实验标签。

| 文件或目录 | 用途 |
| --- | --- |
| [`01_register_structure.json`](01_register_structure.json) | 用工作区相对路径登记结构，返回材料和结构两个标识。 |
| [`02_pore_geometry.json`](02_pore_geometry.json) | 展示孔径相关属性的名称、单位、计算方法和来源。 |
| [`03_identify_material.json`](03_identify_material.json) | 展示材料身份识别请求与返回的标识信息。 |
| [`04_bet_surface_area.json`](04_bet_surface_area.json) | BET 比表面积扩展示例。当前正式工具未开放这一接口。 |
| [`05_gcmc_prepare_submit.json`](05_gcmc_prepare_submit.json) | 历史等温线示例，解释准备、确认、重复提交与过期。当前工具名和可用引擎请查 `tools/list`。 |
| [`06_guardrail_refusal.json`](06_guardrail_refusal.json) | 对 COF 请求 MOFid 时应收到 `NOT_APPLICABLE` 和可选方案。 |
| [`07_health_check.json`](07_health_check.json) | 展示服务能力、引擎状态及版本信息的组织形式。 |
