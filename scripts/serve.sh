#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
root="${POROUS_WORKSPACE:-$PWD/workspace}"
mkdir -p -- "$root"
if [[ -z "${POROUS_PYTHON:-}" ]]; then
  for candidate in "${VIRTUAL_ENV:-$PWD/.venv}/bin/python" "$HOME/.venvs/porous-mcp/bin/python" python3; do
    if command -v "$candidate" >/dev/null; then POROUS_PYTHON="$candidate"; break; fi
  done
fi
exec "${POROUS_PYTHON:?Set POROUS_PYTHON to your Python 3.12+ interpreter}" server.py --workspace "$root" "$@"
