"""Trusted executable discovery, separate from input and analysis capabilities."""

import os
import shutil
import subprocess
from pathlib import Path

from porous.modules.engines import require
from porous.modules.util.common import digest


def executable(name):
    default = {"lammps": "lmp", "bader": "bader"}[name]
    path = shutil.which(os.getenv(name.upper() + "_BIN", default))
    require(path, "Configure " + name.upper() + "_BIN.", "CAPABILITY_UNAVAILABLE")
    return Path(path).resolve()


def fingerprint(name):
    from .registry import AI
    if name in AI:
        from porous.modules.design.inference import identity
        return identity(name)["fingerprint"]
    return digest(executable(name).read_bytes())


def capability(name):
    from .registry import DESIGN
    if name in DESIGN:
        from porous.modules.design import capability as probe
        return probe(name)
    info = dict(
        name=name,
        available=True,
        installed=False,
        prepare=True,
        import_results=True,
        postprocess=True,
        execute=False,
        version=None,
    )
    if name == "vasp":
        return dict(
            info, installed=None, reason="Files only. No VASP executable discovery or submission."
        )
    try:
        program = executable(name)
        info["installed"] = True
        if name == "lammps":
            result = subprocess.run(
                [program, "-help"],
                cwd=program.parent,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                timeout=8,
                check=True,
            )
            info["version"] = result.stdout.strip().splitlines()[0]
            require("Large-scale Atomic" in result.stdout, "Unrecognized LAMMPS binary")
        else:
            info["version"] = "sha256:" + fingerprint(name)
        info["execute"] = True
    except Exception as exc:
        info.update(reason=str(exc), setup="Set " + name.upper() + "_BIN")
    return info
