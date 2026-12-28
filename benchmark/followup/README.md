# Direction and sign checks · 方向与符号专项诊断

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

The revised interface is tested on selectivity direction and adsorption heat signs. Report these diagnostic results separately from the main test.

## 中文

这些题检查选择性分子分母和吸附热符号，使用修订后的接口。单独报告成绩，避免与主测试重复计数。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`questions.jsonl`](questions.jsonl) | Define the conditions and inputs of the 12 diagnostic questions. |
| [`answers.jsonl`](answers.jsonl) | Specify the expected direction, signed values and tolerances. |
| [`tools.json`](tools.json) | Preserve the revised tool schemas used by the diagnostics. |
| [`predictions.jsonl`](predictions.jsonl) | Record paired model responses and tool calls for offline scoring. |
| [`summary.json`](summary.json) | Break down diagnostic scores by task. |
| [`frozen.sha256`](frozen.sha256) | Verify frozen diagnostic inputs from the repository root. |
