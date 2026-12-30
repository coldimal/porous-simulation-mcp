# Original paired run

These records use the [main questions](../data/questions.jsonl). Read `groups.test` for the test split and the [report](../RESULTS.md) for limitations.

## File guide

| File or directory | Purpose |
| --- | --- |
| [`predictions.jsonl`](predictions.jsonl) | Keep both arms of the original evaluation, including tool calls and token usage. |
| [`summary.json`](summary.json) | Summarize accuracy by split and task, including paired gains and losses. |
| [`frozen.sha256`](frozen.sha256) | Check the frozen main-suite inputs from the repository root. |
