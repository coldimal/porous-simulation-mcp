# Planning and scientific review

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
