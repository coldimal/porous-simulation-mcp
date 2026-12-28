#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -n "${POROUS_VENV:-}" ]]; then
  source "$POROUS_VENV/bin/activate"
elif [[ -z "${VIRTUAL_ENV:-}" && -f .venv/bin/activate ]]; then
  source .venv/bin/activate
elif [[ -z "${VIRTUAL_ENV:-}" && -f "$HOME/.venvs/porous-mcp/bin/activate" ]]; then
  source "$HOME/.venvs/porous-mcp/bin/activate"
fi
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
export POROUS_RUN="rerun-$(date +%Y%m%d-%H%M%S)-$$"
out="evidence/$POROUS_RUN"
mkdir -p "$out"
printf 'Output: %s\n' "$out"
python tests/integrate_test/guards.py "$out/guards.json"
python tests/integrate_test/reference_run.py "$POROUS_RUN" 2>&1 | tee "$out/stdio.log"
python examples/google-adk/checkresult.py "$out/adk.json" 2>&1 | tee "$out/adk-all.log"
status=0
python -m pytest -q tests --tb=short --junitxml="$out/tests.xml" 2>&1 | tee "$out/tests.log" || status=$?
python tests/integrate_test/index_run.py "$out"
exit "$status"
