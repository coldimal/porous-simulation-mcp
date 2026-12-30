# Integration checks

From the project root in WSL, run `bash scripts/verify.sh` after installing dependencies. It creates a fresh output directory and checks the isolated service, real structures and ADK. Plain pytest skips tests that depend on those records.

The [schema](../fixtures/mcp-schema.json) comes from [MCP 2026-07-28](https://github.com/modelcontextprotocol/modelcontextprotocol/tree/main/schema/2026-07-28) with its [license](../fixtures/MCP-LICENSE). Values in the examples are illustrative.

[Adsorption tests](../test_adsorption.py) check errors, approvals, concurrency, prerequisites, parsing and limits with a controlled executor. Standard verification launches no adsorption jobs. The separate [ADK example](../../examples/google-adk/README.md) requires `--confirm-example` for real runs. Git ignores `evidence/`.

## Opt-in engine verification

Install RASPA3 3.0.28, Zeo++, Open Babel EQeq and Matplotlib. The first command explicitly authorizes fixed CPU checks including two MD trajectories of 150,000 steps each. Pass the printed directory to the second command. Agent jobs still require separate approval.

```bash
python tests/integrate_test/verify_simulations.py --confirm-examples
python tests/integrate_test/check_simulations.py evidence/simulation-YYYYMMDD-HHMMSS
```

The run uses Cu-BTC and IRMOF-1 from RASPA3 and the bundled COF. Unique row labels and EQeq charges are applied to a derived COF. UFF and methane sites test the workflow only. No model service is needed. The second command verifies selectivity, Henry coefficients, heat differences, two plots and MSD slopes without new jobs.

Retain failed runs, inspect the reasons and leave unresolved values missing. See [ADK questions](../../examples/google-adk/README.md) for manual review.

## File guide

| File | Purpose |
| --- | --- |
| [`guards.py`](guards.py) | Exercise confirmation, duplicate submission, expiration and reconnection on the isolated service. |
| [`reference_run.py`](reference_run.py) | Copy reference CIFs to a test workspace and record real stdio responses and timings. |
| [`index_run.py`](index_run.py) | Index an existing run, including its environment, results, inputs and hashes. |
| [`verify_simulations.py`](verify_simulations.py) | Run real CPU simulations, including adsorption and MD, after explicit confirmation. |
| [`check_simulations.py`](check_simulations.py) | Check raw engine output and MSD tables without launching the engine again. |
