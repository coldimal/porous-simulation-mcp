# Engine comparisons

This separate, historical L3 track checks reproducibility of calculations through
MCP against direct runs. **It has no unaided language model arm.** Its 32 cases
are independent of the 32 scored test items in the paired suite.

- [cases.csv](cases.csv) contains English translations of the original prompts, materials, stages, matched groups,
  charged runs and seconds, including failures. The English labels and prompts preserve the archived calculations. M0 is P1-IRMOF-1 and C0 is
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

## File guide

| File or directory | Purpose |
| --- | --- |
| [`cases.csv`](cases.csv) | Track the conditions, status and resource use of every engine case, including failures. |
| [`values.csv`](values.csv) | List per-seed values, interval half widths and agreement flags for a subset of completed cases. |
