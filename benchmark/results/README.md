# Original paired run · 原版配对实验

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

These records use the [main questions](../data/questions.jsonl). Read `groups.test` for the test split and the [report](../RESULTS.md) for limitations.

## 中文

这组记录使用 [主评测题面](../data/questions.jsonl)。只统计测试集时请看 `groups.test`。解释与局限见 [结果报告](../RESULTS.md)。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`predictions.jsonl`](predictions.jsonl) | Keep both arms of the original evaluation, including tool calls and token usage. |
| [`summary.json`](summary.json) | Summarize accuracy by split and task, including paired gains and losses. |
| [`frozen.sha256`](frozen.sha256) | Check the frozen main-suite inputs from the repository root. |
