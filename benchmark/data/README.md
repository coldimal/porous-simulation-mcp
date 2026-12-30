# Main questions and keys

Keep the eight development questions separate from the 32 test questions. Show only the prompt to the model. Join the answer key by ID after inference.

## File guide

| File or directory | Purpose |
| --- | --- |
| [`questions.jsonl`](questions.jsonl) | Store each prompt with its ID, split, task, inputs, material family, source and requested unit. |
| [`answers.jsonl`](answers.jsonl) | Supply reference answers, units and tolerances for scoring only. |
| [`cells.json`](cells.json) | Trace public lattice parameters to versioned structures and checksums. |
| [`tools.json`](tools.json) | Preserve the original tool definitions for compatibility replay. |
