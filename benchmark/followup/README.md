# Direction and sign checks

The revised interface is tested on selectivity direction and adsorption heat signs. Report these diagnostic results separately from the main test.

## File guide

| File or directory | Purpose |
| --- | --- |
| [`questions.jsonl`](questions.jsonl) | Define the conditions and inputs of the 12 diagnostic questions. |
| [`answers.jsonl`](answers.jsonl) | Specify the expected direction, signed values and tolerances. |
| [`tools.json`](tools.json) | Preserve the revised tool schemas used by the diagnostics. |
| [`predictions.jsonl`](predictions.jsonl) | Record paired model responses and tool calls for offline scoring. |
| [`summary.json`](summary.json) | Break down diagnostic scores by task. |
| [`frozen.sha256`](frozen.sha256) | Verify frozen diagnostic inputs from the repository root. |
