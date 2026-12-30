# Offline planning benchmark

Use Python 3.12 with `jsonschema` from the repository root. The [24 development tasks](data/README.md) cover three planning dimensions. No server, model credentials or simulation engine are needed. [Review the checks and limits](REPORT.md).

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
- `parameter` contains `fixed_conditions`, `ask`, `choices` and `settings`. Each choice has `option` and `reason` codes. Use numeric values for settings. Empty questions, choices and settings may be omitted. See the [data dictionary](data/README.md).
- Quantities pair `value` with `unit`. Supported units include Pa, kPa, MPa, bar, atm, K, °C, nm, pm and Å. Pressure basis and uptake basis must match. Conversion uses relative tolerance 1e-12. Each unknown belongs in `ask` and must be absent from fixed values.

The report counts missing rows as failures across all requested tracks. Duplicate or unknown IDs invalidate the submission. `first_failure` follows the scoring order. Unassessed dimensions are listed separately. No weighted score is calculated.

## File guide

| File | Purpose |
| --- | --- |
| [`data/`](data/README.md) | Define planning tasks, parameter choices and valid workflow routes. |
| [`vocabulary.json`](vocabulary.json) | List response labels without case mappings, pairings or step order. |
| [`split_manifest.json`](split_manifest.json) | Track group membership and reserve empty training and test splits. |
| [`legacy.sha256`](legacy.sha256) | Record the pre-change hashes of legacy data, source modules and schemas. |
| [`catalog.py`](catalog.py) | Check schemas, references, scientific constraints and split isolation. |
| [`scorers.py`](scorers.py) | Diagnose intent, workflow and parameter errors independently. |
| [`selfcheck.py`](selfcheck.py) | Probe the scorers with synthetic valid and invalid plans. |
| [`__main__.py`](__main__.py) | Export prompts, validate the catalog and grade JSONL submissions. |
| [`REPORT.md`](REPORT.md) | Summarize the baseline, acceptance checks and deferred work. |
