import json
import os
import shutil
import sys

from porous.env import DEP, MID

from ..engines import Fault, execute, java, require


def mofid(wd, path):
    env = os.environ.copy()
    env.update(
        PATH=str(java().parent) + ":" + env["PATH"],
        PYTHONPATH=str(DEP / "lib"),
        BABEL_DATADIR=str(MID / "openbabel/data"),
        BABEL_LIBDIR=str(MID / "openbabel/build/lib"),
    )
    program = 'from mofid.run_mofid import cif2mofid;import json;print(json.dumps(cif2mofid("input.cif")))'
    shutil.copyfile(path, wd / "input.cif")
    raw = execute([sys.executable, "-s", "-c", program], wd, env=env)
    try:
        result = json.loads(raw.strip().splitlines()[-1])
    except Exception:
        raise Fault("ENGINE_FAILED", "Invalid MOFid response")
    require(
        result.get("mofid")
        and result.get("mofkey")
        and result.get("topology") not in (None, "NA", "ERROR", "TIMEOUT", "UNKNOWN")
        and not result["mofid"].startswith("*"),
        "MOF topology or fragments unresolved",
        "VALIDATION_FAILED",
    )
    return result
