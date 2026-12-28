# 方向与符号专项诊断

这些题检查选择性分子分母和吸附热符号，使用修订后的接口。单独报告成绩，避免与主测试重复计数。

| 文件或目录 | 用途 |
| --- | --- |
| [`questions.jsonl`](questions.jsonl) | 12 道专项题的工况、输入和问题。 |
| [`answers.jsonl`](answers.jsonl) | 逐题给出带方向或符号的参考值及容差。 |
| [`tools.json`](tools.json) | 记录专项题使用的修订工具参数与说明。 |
| [`predictions.jsonl`](predictions.jsonl) | 保存两组回答和工具调用记录，可用 `benchmark.score` 重算。 |
| [`summary.json`](summary.json) | 汇总诊断集成绩，用于检查失误是否集中在某一类题。 |
| [`frozen.sha256`](frozen.sha256) | 校验专项题的冻结输入，在仓库根目录执行检查。 |
