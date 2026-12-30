# Porous Simulation MCP

A local MCP server for metal–organic frameworks (MOFs) and covalent organic frameworks (COFs). Connect Google ADK or another stdio client to build MOFs, inspect crystals, analyze pores and plan simulations. The server needs no model key.

## Quick start

Use Python 3.12+ on Linux or Ubuntu WSL. Run from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install .
mkdir -p workspace
porous-mcp --help
```

Configure your client with absolute paths. Keep private files outside the dedicated workspace.

```json
{
  "mcpServers": {
    "porous": {
      "command": "/absolute/path/to/.venv/bin/porous-mcp",
      "args": ["--workspace", "/absolute/path/to/workspace", "--adsorption", "--analysis"]
    }
  }
}
```

| Profile | Tools | Use |
| --- | ---: | --- |
| Default | 10 | Structure checks, identification, pores and diffraction |
| `--analysis` | 14 | Adds cell metrics, selectivity, adsorption heat and MSD fitting |
| `--adsorption` | 30 | Adds conversion, workflow planning, jobs and working capacity |
| Both flags | 34 | Structure, adsorption and analysis |
| Add `--lammps --vasp --bader` to both | 53 | Local dynamics, electronic structure inputs and charge analysis |
| Also add all five design profiles | 67 | Building blocks, editing, assembly and generation |

## Choose software

```bash
porous-mcp --workspace workspace --raspa3 --analysis --lammps --vasp --bader
```

Enable only the software you need. The CLI uses software prefixes by default. Older clients can use `--compat legacy` with the original flags. See the [name mapping](src/porous/modules/README.md#software-profiles).

For [MOF design](src/porous/modules/README.md#designing-a-mof), install `python -m pip install '.[design]'` and enable `--mofun`, `--autografs` or `--pormake`. The GPU profiles `--mofflow2` and `--mofdiff` require separate model environments and weights.

Set `LAMMPS_BIN` or `BADER_BIN` to a trusted executable if it is outside PATH. Inspect `health_check` and `catalog` first. Local jobs require a confirmed plan. VASP support covers local files only. Supply licensed potentials independently. No server submission is provided.

## First calculation

1. Call `health_check` to discover local engines. Copy a [reference CIF](references/README.md) into the workspace.
2. Call `register_structure` with `{"source":{"kind":"path","path":"mof.cif"},"material_class_hint":"mof"}`. Pass the returned `structure_model_id` to `inspect_structure`.
3. Use [pore analysis](src/porous/modules/README.md) or [plan an adsorption job](examples/google-adk/README.md). Check the force field, charges and conditions before approval. Only `submit_job` launches a prepared simulation.

Zeo++ and RASPA3 are separate installations. See [environment setup](scripts/README.md), [ADK quick start](quick_start/README.md) and [prepared cases](datasets/README.md).

## Evaluation

Run `python -m benchmark.score` for offline replay or `python -m benchmark.v2 --check` for [planning checks](benchmark/v2/README.md). See [DeepSeek results](benchmark/RESULTS.md), [direct field delivery](benchmark/grounded/README.md) and [engine comparisons](benchmark/engineering/README.md) for separate evaluation conditions. Live model requests may incur charges.

See the [quick-start cases](quick_start/README.md), [workflow inputs](src/porous/workflows/README.md) for temperature swings and [model limits](src/porous/data/README.md) for H₂ and N₂.

## File guide

| File or directory | Purpose |
| --- | --- |
| [`src/porous/`](src/porous/README.md) | Start here for the Python package, request routing and scientific modules. |
| [`quick_start/`](quick_start/README.md) | Check that Google ADK can connect to MCP without a model key. |
| [`examples/google-adk/`](examples/google-adk/README.md) | Walk through structure registration and adsorption planning with Google ADK. |
| [`datasets/`](datasets/README.md) | Reuse RASPA3 and Zeo++ inputs or export a prepared job. |
| [`references/`](references/README.md) | Inspect the two original CIFs, their provenance and upstream licenses. |
| [`benchmark/`](benchmark/README.md) | Replay DeepSeek results and inspect tool failures. |
| [`benchmark/v2/`](benchmark/v2/README.md) | Grade task understanding, workflow order and parameter choices offline. |
| [`scripts/`](scripts/README.md) | Start the service, build dependencies, run checks and export releases. |
| [`tests/`](tests/README.md) | Choose unit and integration checks for the component you changed. |
| [`server.py`](server.py) | Launch the stdio server from a source checkout through `porous.main`. |
| [`start.ps1`](start.ps1) | Start the server from Windows through Ubuntu WSL and forward profile flags. |
| [`pyproject.toml`](pyproject.toml) | Define Python requirements, optional dependencies, package data and the `porous-mcp` command. |
| [`requirements.lock`](requirements.lock) | Pin Python packages for the verification environment. Install external engines separately. |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Build the wheel, check documentation, replay offline results, run tests and verify exports on pushes and pull requests. |
| [`.gitattributes`](.gitattributes) | Normalize source line endings while preserving the exact bytes of CIF, JSON, JSONL and CSV files. |
| [`.gitignore`](.gitignore) | Exclude credentials, workspaces, ledgers, test evidence and local builds from Git. |
| [`README.md`](README.md) | Install the server, connect a client and find examples. |
| [`CITATION.cff`](CITATION.cff) | Provide GitHub with the software title, version and citation credits. |
| [`LICENSE`](LICENSE) | Set the MIT license terms for the original software. |
| [`THIRD_PARTY.md`](THIRD_PARTY.md) | Identify the licenses for benchmark data, structures, force fields and protocol fixtures. |
