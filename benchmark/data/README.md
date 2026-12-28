# Main questions and keys · 主评测题面与答案

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

Keep the eight development questions separate from the 32 test questions. Show only the prompt to the model. Join the answer key by ID after inference.

## 中文

主集包括 8 道开发题和 32 道测试题。对模型只提供题面，核对答案时再按题号关联参考值。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`questions.jsonl`](questions.jsonl) | Store each prompt with its ID, split, task, inputs, material family, source and requested unit. |
| [`answers.jsonl`](answers.jsonl) | Supply reference answers, units and tolerances for scoring only. |
| [`cells.json`](cells.json) | Trace public lattice parameters to versioned structures and checksums. |
| [`tools.json`](tools.json) | Preserve the original tool definitions for compatibility replay. |
