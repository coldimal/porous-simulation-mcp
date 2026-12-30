# Planning tasks

This development set contains 24 original, hypothetical MOF and COF scenarios. The English prompts translate the original requests. Task IDs, conditions and scoring keys are unchanged. Each family has four tasks, covering extraction, model or analysis choices, incomplete or inconsistent input, and adjustment after a simulated observation. The records contain no measured property labels. For the two actual CIFs see the [reference structures](../../../references/README.md).

| Family | IDs | Decision |
| --- | --- | --- |
| Pore geometry | 01–04 | Accessible volume, connectivity and probe size |
| Pure gas | 05–08 | Equilibrium uptake, reservoir and cell size |
| Mixtures | 09–12 | Finite-pressure competition and direction of the ratio |
| Henry limit | 13–16 | Dilute affinity at a common temperature |
| Working capacity | 17–20 | Matched high and low endpoints |
| Diffusion | 21–24 | Axial or total displacement and the fitting window |

## Data dictionary

- `task_id` joins the prompt and scoring references. `structure_ref` resolves a hypothetical scenario. `source` names the original case. `license` covers the planning record only.
- `intent` gives the property, material class and components. For a selectivity ratio, the first component is the numerator. `expected_outputs` specifies future deliverables. `reference_id` stays null for all `plan_only` tasks.
- `workflow_ref` selects the method family. Each route has its own prerequisite edges, written as pairs in predecessor–successor order. Independent steps can exchange places. Plan conditional steps even when the calculation must wait.
- `parameter_ref` selects the fixed conditions, allowed choices and numeric ranges. `required_unknowns` names fields to clarify before execution. A negative radius or inconsistent fractions must be queried. Never normalize an invalid feed silently.
- `level` 1 covers extraction and questions, 2 covers scientific choices, 3 covers simulated diagnostics. `choices` maps each allowed option to a reason code. `ranges` contains inclusive lower and upper bounds. A null upper endpoint means no specified maximum. `observations` contains scenario evidence only.
- All tasks are development data. The split manifest keeps shared templates in one `group_id`. No training or confirmation records exist. Before introducing real structures, group parent structures, near duplicates, source papers and simulation batches together.

Keep task annotations out of model inputs. Use the [prompt exporter](../README.md). See the [data license](../../LICENSE.md) for attribution.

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
