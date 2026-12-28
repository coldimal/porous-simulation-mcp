"""Discover scientific executables and run isolated structure, identity and pore analyses.

Use health_check for availability before requesting an engine-specific operation.
"""

import json
import math
import os
import re
import shutil
import subprocess
import sys
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from porous.env import CHECK, DEP, MID, WORKER, ZEO


def ver(name):
    try:
        return version(name)
    except PackageNotFoundError:
        return "unknown"


class Fault(Exception):
    def __init__(self, code, message, hint="Review the request and health_check.", **details):
        super().__init__(message)
        self.data = dict(
            code=code,
            message=message,
            retryable=code in ("ENGINE_TIMEOUT", "RESOURCE_EXHAUSTED"),
            hint=hint,
            details=details,
        )


def require(ok, message, code="INVALID_ARGUMENT", hint="Correct the supplied fields.", **details):
    if not ok:
        raise Fault(code, message, hint, **details)


def execute(args, wd, body=None, timeout=90, env=None):
    try:
        r = subprocess.run(
            args,
            cwd=wd,
            input=body,
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout,
            env=env,
        )
    except subprocess.TimeoutExpired:
        raise Fault("ENGINE_TIMEOUT", "Engine exceeded time limit")
    except OSError:
        raise Fault("CAPABILITY_UNAVAILABLE", "Engine cannot start")
    (wd / "engine.log").write_text(r.stdout + "\n" + r.stderr)
    require(
        r.returncode == 0,
        "Engine failed: " + r.stderr[-320:],
        "ENGINE_FAILED",
        "Inspect the local engine log.",
    )
    return r.stdout


def worker(wd, action, path, **kw):
    raw = execute(
        [sys.executable, "-I", WORKER], wd, json.dumps(dict(action=action, input=str(path), **kw))
    )
    try:
        data = json.loads(raw.strip().splitlines()[-1])
    except Exception:
        raise Fault("ENGINE_FAILED", "Structure adapter produced no JSON")
    if "error" in data:
        raise Fault("VALIDATION_FAILED", data["error"], "Check structure and requested operation.")
    return data


def java():
    try:
        import jdk4py

        return Path(jdk4py.JAVA)
    except ImportError:
        return Path(shutil.which("java") or "/missing-java")


@lru_cache
def zeoversion():
    files = list((ZEO.parent.parent / "conda-meta").glob("zeopp-lsmo-*.json"))
    return (
        json.loads(files[0].read_text())["version"]
        if files
        else os.getenv("ZEO_VERSION", "unknown")
    )


def raspa_version():
    from porous.modules.catalog import binary

    path = binary()
    if not path:
        return "unknown"
    if os.getenv("RASPA3_VERSION"):
        return os.environ["RASPA3_VERSION"]
    # The CLI may start a simulation when invoked without input, even with --version.
    # Inspect the installed release string without executing the binary.
    return _release(path, path.stat().st_mtime_ns) if path.is_file() else "unknown"


@lru_cache(maxsize=4)
def _release(path, mtime):
    import mmap

    try:
        with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            versions = set(re.findall(rb"\x003\.[0-9]{1,2}\.[0-9]{1,3}\x00", data))
            if len(versions) == 1:
                return versions.pop()[1:-1].decode()
    except (ValueError, OSError):
        pass
    return "unknown"


def inventory(adsorption=False):
    from porous.modules.catalog import binary

    def entry(name, path, v, backend="local_cpu", enabled=True):
        present = path.is_file() and os.access(path, os.X_OK)
        return dict(
            name=name,
            version=v if present else "unknown",
            backend=backend,
            installed=present,
            available=present and enabled,
            **(
                {}
                if present and enabled
                else {
                    "reason": "profile disabled"
                    if present
                    else "executable not configured or missing"
                }
            ),
        )

    check = next(
        (CHECK.parent.parent / "lib").glob("python*/site-packages/mofchecker-*.dist-info"), None
    )
    return [
        entry("zeopp", ZEO, zeoversion()),
        entry(
            "mofid",
            MID / "bin/sbu",
            "1.1.0",
            enabled=java().is_file() and (DEP / "lib/mofid/paths.py").exists(),
        ),
        entry(
            "mofchecker",
            CHECK,
            check.name.split("-")[1].replace(".dist", "") if check else "unknown",
            enabled=bool(check),
        ),
        entry(
            "pymatgen", Path(sys.executable), ver("pymatgen"), enabled=ver("pymatgen") != "unknown"
        ),
        entry("ase", Path(sys.executable), ver("ase"), enabled=ver("ase") != "unknown"),
        entry(
            "graspa",
            Path(os.getenv("GRASPA_BIN", shutil.which("graspa") or "/missing-graspa")),
            os.getenv("GRASPA_VERSION", "unknown"),
            "local_gpu",
            False,
        ),
        entry(
            "raspa3",
            binary() or Path("/missing-raspa3"),
            raspa_version(),
            "local_cpu",
            adsorption and raspa_version() == "3.0.28",
        ),
    ]


def checker(wd, path):
    program = """import json,sys
from mofchecker import MOFChecker
m=MOFChecker.from_cif(sys.argv[1],symprec=0.01)
print(json.dumps({k:bool(getattr(m,k)) for k in ('has_atomic_overlaps','has_carbon','has_metal','has_hydrogen','has_lone_molecule')}))
"""
    raw = execute([CHECK, "-I", "-c", program, path], wd)
    return json.loads(raw.strip().splitlines()[-1])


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


def number(raw, key):
    m = re.search(r"(?:^|\s)" + re.escape(key) + r":\s*(\S+)", raw)
    if not m:
        raise Fault("ENGINE_FAILED", "Missing Zeo++ field " + key)
    try:
        x = float(m[1])
    except ValueError:
        raise Fault("ENGINE_FAILED", "Malformed Zeo++ field " + key)
    if not math.isfinite(x):
        raise Fault("ENGINE_FAILED", "Nonfinite field " + key)
    return x


def geometry(wd, path, tool, args):
    require(
        args.get("engine", "zeopp") == "zeopp" and ZEO.is_file(),
        "Selected backend unavailable",
        "CAPABILITY_UNAVAILABLE",
        "Select configured zeopp explicitly.",
    )
    probe = args.get("probe")
    opts = args.get("engine_options", {}).get("zeopp", {})
    n = opts.get("sampling_points", 10000)
    cmd = [str(ZEO)]
    if probe:
        r = str(probe["radius_angstrom"])
    if tool == "pore_geometry":
        require(not opts, "Sampling not used for global geometry.")
        cmd += ["-ha", "-res", "out.res"]
    else:
        require(probe, "A probe name and radius in Å are required")
        if tool == "pore_surface_volume":
            cmd += ["-ha", "-sa", r, r, str(n), "out.sa", "-vol", r, r, str(n), "out.vol"]
        else:
            require(
                args.get("bin_width_angstrom", 0.1) == 0.1,
                "Zeo++ 0.4.7 supports native bins of 0.1 Å. No silent rebinning.",
                hint="Stop and ask for approval before changing the requested bin width.",
            )
            cmd += ["-ha", "-psd", r, r, str(n), "out.psd"]
    shutil.copyfile(path, wd / "input.cif")
    cmd += ["input.cif"]
    execute(cmd, wd, timeout=180)
    params = dict(arguments=cmd[1:], radii="Zeo++ built-in", high_accuracy=True)
    if probe and tool != "pore_geometry":
        params.update(
            probe_radius_angstrom=float(r), channel_radius_angstrom=float(r), sampling_points=n
        )

    def read(ext):
        p = wd / ("out." + ext)
        require(p.exists() and p.stat().st_size, "Missing output: " + ext, "ENGINE_FAILED")
        return p.read_text()

    if tool == "pore_geometry":
        try:
            lcd, pld, dif = map(float, read("res").split()[1:4])
        except ValueError:
            raise Fault("ENGINE_FAILED", "Malformed Zeo++ diameters")
        require(
            all(math.isfinite(v) and v >= 0 for v in [lcd, pld, dif]) and lcd >= pld,
            "Invalid pore diameters",
            "ENGINE_FAILED",
        )
        channels = None
        if probe:
            # The channel graph is distinct from global high-accuracy diameters.
            chan = ["-chan", r, "out.chan", "input.cif"]
            (wd / "engine.log").rename(wd / "res.log")
            execute([ZEO, *chan], wd, timeout=180)
            first = read("chan").splitlines()[0]
            m = re.search(r"(\d+) channels? identified", first)
            require(m, "Malformed channel file", "ENGINE_FAILED")
            dims = list(map(int, re.findall(r"\d+", first.partition("dimensionality")[2])))
            require(len(dims) == int(m[1]), "Inconsistent channel count", "ENGINE_FAILED")
            channels = dict(
                count=len(dims), dimensions=dims, probe=probe, arguments=chan, high_accuracy=False
            )
        return (
            params,
            [
                ("pore_limiting_diameter", pld, "angstrom"),
                ("largest_cavity_diameter", lcd, "angstrom"),
                ("largest_included_sphere_along_free_path", dif, "angstrom"),
            ],
            channels,
        )
    if tool == "pore_surface_volume":
        sa, vol = read("sa"), read("vol")
        return (
            params,
            [
                ("accessible_surface_area", number(sa, "ASA_m^2/g"), "m2/g"),
                ("accessible_pore_volume", number(vol, "AV_cm^3/g"), "cm3/g"),
                ("accessible_void_fraction", number(vol, "AV_Volume_fraction"), "1"),
            ],
            None,
        )
    table = read("psd")
    try:
        rows = [
            list(map(float, x.split()))
            for x in table.split("Derivative_dist", 1)[1].splitlines()
            if x.strip()
        ]
    except (IndexError, ValueError):
        raise Fault("ENGINE_FAILED", "Malformed Zeo++ distribution")
    require(
        len(rows) == int(number(table, "Number of bins"))
        and bool(rows)
        and all(len(v) == 4 and all(map(math.isfinite, v)) and v[1] >= 0 for v in rows)
        and all(b[0] > a[0] for a, b in zip(rows, rows[1:])),
        "Incomplete or invalid PSD",
        "ENGINE_FAILED",
    )
    width = number(table, "Bin size (A)")
    require(
        width > 0
        and all(math.isclose(b[0] - a[0], width, abs_tol=1e-5) for a, b in zip(rows, rows[1:])),
        "Inconsistent PSD grid",
        "ENGINE_FAILED",
    )
    params.update(
        bin_width_angstrom=width,
        bins=len(rows),
        column="Derivative_dist",
        normalization="native Zeo++ derivative per angstrom",
    )
    return params, [("geometric_pore_size_distribution", [x[3] for x in rows], "1/angstrom")], rows
