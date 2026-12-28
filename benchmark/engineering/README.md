# Engine comparisons · 引擎复算

[English](#english) · [中文](#中文) · [File guide](#file-guide)

## English

This separate, historical L3 track checks reproducibility of calculations through
MCP against direct runs. **It has no unaided language model arm.** Its 32 cases
are independent of the 32 scored test items in the paired suite.

- [cases.csv](cases.csv) contains all Chinese prompts, materials, stages, matched groups,
  charged runs and seconds, including failures. M0 is P1-IRMOF-1 and C0 is
  CURATED-COFs 05001N2. A and B are RASPA3 example Cu-BTC and IRMOF-1, respectively.
- [values.csv](values.csv) retains the available numerical extract of 248 rows
  across 19 cases. Columns give case, material, conditions, quantity/unit,
  seed or base seed, estimate, interval half width if available, and match flag.
  It is a subset of successful comparisons. Use cases.csv for denominators.
  Raw job directories, private logs and machine-specific paths are excluded.
- Local CPU, Ubuntu under WSL. Zeo++ 0.4.7, pymatgen, Open Babel EQeq
  and RASPA3 3.0.28. RASPA runs used rigid frameworks, 12 Å cutoffs and Ewald.
  Distinct seeds and direct reruns check implementation consistency. Both paths
  can share a model bias. Simulation observations are not experimental labels.

Of 32 cases across 11 modules, 25 matched fully. L303 and L304 had accessible-area
differences of +0.253% and −1.002% relative to direct runs. L305 had a matching
pore-size mode but 16 differing histogram rows. L318 timed out at 5 bar in
three sequential runs per path, blocking higher pressures. L330–L332 never
started. The budget charged 326 engine executions and 42,156.26 engine seconds,
including 4,500.05 seconds flagged as failed. Remaining time was below the next
2,700-second reservation. No reruns or revised tolerances were used to improve
these counts. No claim of full physical accuracy or human acceptance is made.

Run the paired scorer for reproducible **model** results. This archive is
descriptive and does not provide a turnkey recreation of the 326 engine runs.

## 中文

L3 历史记录对照 MCP 与直接调用引擎的结果。这里没有无工具语言模型组，32 个案例独立于模型主测试。

M0 是 P1-IRMOF-1，C0 是 CURATED-COFs 05001N2，A、B 分别为 RASPA3 自带的 Cu-BTC 和 IRMOF-1。统计完成情况使用全部案例。抽取的 248 行数值只覆盖 19 个案例。原始作业目录、私有日志和本机路径已排除。

实验使用 Ubuntu WSL 本地 CPU、Zeo++ 0.4.7、pymatgen、Open Babel EQeq 和 RASPA3 3.0.28。RASPA 采用刚性框架、12 Å 截断和 Ewald。多种子与直接复算检查实现一致性，两条路径可能共享模型偏差。模拟结果不能作为实验标签。

11 个模块共 32 题，25 题完全一致。L303、L304 可及面积相对直接复算分别差 +0.253% 和 −1.002%。L305 孔径众数相同，直方图有 16 行差异。L318 两种路径各三次顺序计算均在 5 bar 超时，更高压力点被阻断。L330–L332 未启动。

共计 326 次引擎执行、42,156.26 引擎秒，含失败的 4,500.05 秒。剩余时间不足以下一次预留的 2,700 秒。没有用重跑或调整容差提高成绩。记录不能证明物理准确性或人工验收。模型结果可以离线评分，本页无法一键重现全部引擎运行。

## File guide

| File or directory | Purpose |
| --- | --- |
| [`cases.csv`](cases.csv) | Track the conditions, status and resource use of every engine case, including failures. |
| [`values.csv`](values.csv) | List per-seed values, interval half widths and agreement flags for a subset of completed cases. |
