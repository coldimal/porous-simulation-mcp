"""Use explicit configuration first and installed tools second."""

import os
import shutil
import sys
from pathlib import Path

HOME = Path.home()
DEP = Path(os.getenv("POROUS_DEPS", HOME / ".local/share/porous-mcp")).expanduser()
MID = DEP / "mofid"
WORKER = Path(__file__).parent / "modules/structure_worker.py"


def find_executable(setting, package, command):
    if os.getenv(setting):
        return Path(os.environ[setting]).expanduser().resolve()
    if package == "zeopp-lsmo" and shutil.which(command):
        return Path(shutil.which(command)).resolve()
    candidates = [Path(sys.prefix)]
    for root in (HOME / "micromamba/envs", HOME / ".conda/envs", HOME / ".venvs"):
        if root.is_dir():
            candidates.extend(sorted(root.iterdir()))
    for prefix in candidates:
        if not (prefix / "bin" / command).is_file():
            continue
        if any(prefix.glob("conda-meta/" + package + "-*.json")) or any(
            prefix.glob("lib/python*/site-packages/" + package + "-*.dist-info")
        ):
            return prefix / "bin" / command
    return DEP / "bin" / command


ZEO = find_executable("ZEO_NETWORK", "zeopp-lsmo", "network")
CHECK = find_executable("MOFCHECKER_PYTHON", "mofchecker", "python")
