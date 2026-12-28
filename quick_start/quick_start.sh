#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -v VIRTUAL_ENV ]]; then
  exec "$VIRTUAL_ENV/bin/python" quick_start/agent.py
fi
for py in .venv/bin/python "$HOME/.venvs/porous-mcp/bin/python" python3; do
  if command -v "$py" >/dev/null; then exec "$py" quick_start/agent.py; fi
done
exit 1
