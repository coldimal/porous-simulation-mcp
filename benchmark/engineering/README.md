# Engine comparison archive

This separate, historical L3 track checks reproducibility of calculations through
MCP against direct runs. **It has no unaided language model arm.** Its 32 cases
are independent of the 32 scored test items in the paired suite.

| 文件 | 用途 |
| --- | --- |
| [`cases.csv`](cases.csv) | 全部引擎任务的条件、完成状态和资源计数。统计失败率时以此为准。 |
| [`values.csv`](values.csv) | 部分成功任务的逐种子计算量、区间半宽与复算一致性标志。 |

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
