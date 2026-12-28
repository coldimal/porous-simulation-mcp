# 原版配对实验

这组记录使用 [主评测题面](../data/questions.jsonl)。只统计测试集时请看 `groups.test`。解释与局限见 [结果报告](../RESULTS.md)。

| 文件或目录 | 用途 |
| --- | --- |
| [`predictions.jsonl`](predictions.jsonl) | 保存每道题无工具和有工具两组的原始回答、调用过程与用量。 |
| [`summary.json`](summary.json) | 汇总各划分、任务和配对增减分，便于与离线重算对比。 |
| [`frozen.sha256`](frozen.sha256) | 校验冻结的主集输入。在仓库根运行 `sha256sum -c benchmark/results/frozen.sha256`。 |
