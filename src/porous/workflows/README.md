# Planning and scientific review · 工作流和科学审查

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Use the [recommendation tool](../modules/recommend_workflow.py) to translate a goal into steps. Review settings against [material evidence](../data/recommendations.json) before approval. Aggregate validated points after execution.

`recommend_workflow` accepts `single_point`, `isotherm`, `mixture_adsorption`, `equilibrium_selectivity`, `adsorption_heat` and `working_capacity`. Specify a direction for selectivity. Heat here means a zero-coverage Henry estimate using T ± ΔT. The host interprets language and schedules approved steps. A dependency orders tasks without transferring coordinates.

For a temperature swing, supply two roles instead of global temperature and pressures. This example can be tried without a structure ID to inspect the missing prerequisites.

```json
{"goal":"working_capacity","gases":["N2"],"loading_kind":"absolute","states":[
  {"id":"fill","role":"adsorption","temperature_k":300,"pressure":{"value":5,"unit":"bar"}},
  {"id":"empty","role":"desorption","temperature_k":350,"pressure":{"value":1,"unit":"bar"},"depends_on":["fill"]}
]}
```

Omit `depends_on` for independent states. After reviewing and running each point, pass its `dataset_id` (the returned `isotherm_dataset_id`) and `pressure` to `working_capacity` under each role. It checks the structure, gas, loading basis, engine and input hashes, then subtracts desorption from adsorption. Missing points are never interpolated. Cross-job covariance is unknown. For one temperature, the existing `isotherm` tool accepts `capacity` in low-to-high order.

## 中文

用户刚提出研究目标时查看推荐逻辑。检查一个具体计划时查看科学审查。计算结束后查看逐点汇总。

入口见 [推荐工具](../modules/recommend_workflow.py)，材料依据见 [推荐数据](../data/recommendations.json)。

`recommend_workflow` 分别表达单点、等温线、混合吸附、平衡选择性、吸附热与工作容量。混合吸附可只求各组分装载量，平衡选择性须指定方向。此处吸附热限于用 T±ΔT 的 Henry 系数估计零覆盖值。

上面的 JSON 描述变温变压过程。去掉 `depends_on` 可并行规划，无需共用温度。依赖表示执行先后，不自动传递构型。Agent Host 理解自然语言并调度已获授权的步骤。计算后，把两个 `isotherm_dataset_id` 分别作为 `adsorption` 和 `desorption` 下的 `dataset_id`，并附上各自的 `pressure` 交给 `working_capacity`。工具核对结构、气体、口径、引擎和输入校验值，按吸附量减脱附量计算，缺点不插值，跨作业误差标为未知。同温可继续使用 `isotherm` 的 `capacity`，端点按低压到高压排列。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`recommendation.py`](recommendation.py) | Map a research goal to steps, missing information and reusable prerequisite results. |
| [`scientific_review.py`](scientific_review.py) | Recheck model applicability, parameter sources and scientific risks against the proposed settings. |
| [`isotherm.py`](isotherm.py) | Collect validated points and join compatible cycle endpoints while preserving gaps. |
| [`__init__.py`](__init__.py) | Expose planning and aggregation separately from individual calculations. |

### Software routes

| File | Purpose |
| --- | --- |
| [`multiengine.py`](multiengine.py) | Recommend dependent calculations and independent file analysis branches. |
