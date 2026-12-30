# Service and verification scripts

Run commands from the repository root. Start a service with `bash scripts/serve.sh`. Check recorded results with [offline scoring](../benchmark/README.md) without running a simulation.

On Windows, run `.\start.ps1 -Adsorption -Analysis` from PowerShell. Set `POROUS_WORKSPACE` to change the workspace. For a client configuration using WSL directly, replace the working directory below.

```json
{
  "mcpServers": {
    "porous": {
      "command": "wsl.exe",
      "args": ["-d", "Ubuntu", "--cd", "C:\\path\\to\\porous-simulation-mcp", "--", "bash", "scripts/serve.sh"]
    }
  }
}
```

## Rebuild the environment

Tested on Ubuntu WSL using Python 3.12.15 and the [Python dependency snapshot](../requirements.lock). Prepare Git, a C++ toolchain, Zeo++ and an isolated MOFChecker environment first. Installation on a clean machine has not been independently verified.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
bash scripts/build_mofid.sh
bash scripts/verify.sh
```

- Zeo++ discovery uses PATH or installed package metadata, tested with zeopp-lsmo 0.4.7. Set `ZEO_NETWORK` for an alternate binary and `ZEO_VERSION` when conda metadata is missing.
- Set `MOFCHECKER_PYTHON` to the isolated interpreter or use package discovery. MOFChecker 0.9.6 was tested. Keep its pymatgen and ASE dependencies separate. The lock excludes the two micromamba environments.
- `POROUS_DEPS` defaults to `~/.local/share/porous-mcp` for MOFid, Open Babel and build tools. jdk4py provides Java. The build script patches fresh sources only. Downloads and initial tokenizer setup require network access. Local calculations require no remote compute.

Use `python scripts/export_release.py --output dist/release` to build separate project and benchmark archives. See [integration checks](../tests/integrate_test/README.md).

## File guide

| File or directory | Purpose |
| --- | --- |
| [`serve.sh`](serve.sh) | Select Python and the workspace, forward profile flags and start the stdio server. |
| [`build_mofid.sh`](build_mofid.sh) | Download and build MOFid and its dependencies with a local compiler. |
| [`verify.sh`](verify.sh) | Run the isolated service, reference structures, ADK checks and pytest in a fresh evidence directory. |
| [`export_release.py`](export_release.py) | Export reviewed project and benchmark archives with secret checks and SHA-256 manifests. |
| [`check_docs.py`](check_docs.py) | Check English READMEs, file coverage and links. |
