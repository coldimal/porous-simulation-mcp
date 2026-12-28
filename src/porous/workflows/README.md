# 工作流和科学审查

用户刚提出研究目标时查看推荐逻辑。检查一个具体计划时查看科学审查。计算结束后查看逐点汇总。

| 文件或目录 | 用途 |
| --- | --- |
| [`recommendation.py`](recommendation.py) | 将目标映射到计算步骤，检查已知条件、缺失项与可复用的前置结果。 |
| [`scientific_review.py`](scientific_review.py) | 根据结构证据和实际计划核对适用范围、参数来源与风险提示。 |
| [`isotherm.py`](isotherm.py) | 从同一作业的已验证压力点生成等温线，用高压减低压计算工作容量并保留缺失值。 |
| [`__init__.py`](__init__.py) | 标记流程包，使工作流和单项计算实现分开导入。 |


入口见 [推荐工具](../modules/recommend_workflow.py)，材料依据见 [推荐数据](../data/recommendations.json)。
