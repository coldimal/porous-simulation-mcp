# Quick start and sample requests

The [sample requests](cases.jsonl) cover 41 legacy cases and 19 modern cases. Use `--compat legacy` for the ADK demo and legacy cases. Enable the corresponding software switches for `profile=modern`. Replace example parameters with reviewed values before any run.

Install the `verify` extra in Ubuntu WSL, then run this from the repository root in PowerShell.

```powershell
wsl.exe -d Ubuntu -- bash quick_start/quick_start.sh
```

ADK starts a temporary service, lists ten tools, checks health and disconnects without a model key. For persistent connections see the [main guide](../README.md).

Pass an existing directory to `toolset(workspace)` and call `await client.close()` when finished. Configure models and install external engines separately.

Run `python -m pytest -q tests/test_research.py` with pytest installed. This checks every [example](cases.jsonl), prepares plans for two MOFs and round-trips COF-5 without submitting simulations. Each line maps a request to an input and an expected response key. Apply `invalid` as a shallow override to reproduce `INVALID_ARGUMENT`. Workflow rows also list the expected tools after inspection and site checks.

The examples are independent. Replace sample IDs, files and confirmation tokens with local results. For a safe first task, call `binary_selectivity` with its example input under `--analysis`. Expect N₂/H₂ = 2 and no numerical uncertainty. Never replay submission or cancellation examples without authorization.

## File guide

| File or directory | Purpose |
| --- | --- |
| [`quick_start.sh`](quick_start.sh) | Select a Python environment and run the ADK connection check. |
| [`cases.jsonl`](cases.jsonl) | Map research requests to MCP arguments, expected response fields, workflow steps and invalid overrides. |
| [`agent.py`](agent.py) | Create a temporary workspace and an MCP toolset, list core tools and call `health_check`. |
