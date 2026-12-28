# Planning and scientific review · 工作流和科学审查

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Use the [recommendation tool](../modules/recommend_workflow.py) to translate a goal into steps. Review settings against [material evidence](../data/recommendations.json) before approval. Aggregate validated points after execution.

## 中文

用户刚提出研究目标时查看推荐逻辑。检查一个具体计划时查看科学审查。计算结束后查看逐点汇总。

入口见 [推荐工具](../modules/recommend_workflow.py)，材料依据见 [推荐数据](../data/recommendations.json)。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`recommendation.py`](recommendation.py) | Map a research goal to steps, missing information and reusable prerequisite results. |
| [`scientific_review.py`](scientific_review.py) | Recheck model applicability, parameter sources and scientific risks against the proposed settings. |
| [`isotherm.py`](isotherm.py) | Collect validated points and compute high-minus-low working capacity while preserving gaps. |
| [`__init__.py`](__init__.py) | Expose planning and aggregation separately from individual calculations. |
