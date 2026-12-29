"""The RASPA3 CLI and its data installation are independently configurable."""

import os
import re
import shutil
from pathlib import Path

from porous.modules.engines import require

EXAMPLES = {
    "Cu-BTC": "basic/11_mc_adsorption_of_co2_in_cu_btc",
    "IRMOF-1": "non_basic/1_mc_adsorption_binary_mixture_co2_ch4_in_irmof_1",
}
HE_SOURCE = "https://research.tudelft.nl/files/41068069/iRASPA_GPU_accelerated_visualization_software_for_materials_scientists.pdf#page=10"
CHARGE_REASON = (
    "RASPA3 3.0.28 did not assign charges in the reference case. "
    "Choose EQeq explicitly for an ordered P1 cell, or provide verified charges."
)


def binary():
    path = os.getenv("RASPA3_BIN") or shutil.which("raspa3") or shutil.which("raspa3-cli")
    return Path(path).expanduser().resolve() if path else None


def data_root():
    if os.getenv("RASPA3_DATA"):
        return Path(os.environ["RASPA3_DATA"]).expanduser().resolve()
    exe = binary()
    for prefix in ([exe.parent.parent] if exe else []) + [Path("/usr/local"), Path("/usr")]:
        folder = prefix / "share/raspa3"
        if folder.is_dir():
            return folder


def available():
    exe = binary()
    return bool(exe and exe.is_file() and os.access(exe, os.X_OK))


def example(name):
    data = data_root()
    require(
        data and name in EXAMPLES and (data / "examples" / EXAMPLES[name]).is_dir(),
        "Set RASPA3_DATA to the directory containing examples or provide a workspace force field.",
        "CAPABILITY_UNAVAILABLE",
    )
    return data / "examples" / EXAMPLES[name]


def catalog(count):
    from porous.workflows.recommendation import DEFAULTS

    models = manifest()
    for model in models.values():
        model["molecules"] = [Path(k).stem for k in model["files"] if k != "force_field.json"]
    return dict(
        models=models,
        guest_sites=guest_sites(),
        probes=dict(
            helium=dict(probe="He-10.9-2.64", epsilon_over_k=10.9, sigma_angstrom=2.64, source=HE_SOURCE),
            geometry="Specify a spherical probe radius in angstrom for the target accessibility test. LJ sigma is not a radius.",
        ),
        templates=dict(
            sampling=dict(DEFAULTS),
            isotherm=dict(mode="independent", loading_kind="absolute"),
            mixture=dict(loading_kind="absolute", direction="Only for equilibrium selectivity"),
            heat="Use Henry at T and T ± delta_k for zero coverage only. Require 0 < delta_k < T.",
            helium=dict(cycles=5000, probe="He-10.9-2.64"),
            scope="Starting settings for rigid RASPA3 plans. Set gas, T, pressure and charge model explicitly. Test cutoff and sampling convergence.",
            basis="Project exploratory defaults. Minimum perpendicular supercell width is twice the interaction cutoff.",
        ),
        backends=dict(
            raspa3=dict(supported=True, backend="local_cpu", requires="RASPA3 3.0.28"),
            graspa=dict(supported=False, backend="local_gpu", reason="GPU adapter not verified"),
        ),
        automatic_fallback=False,
        supported=[
            "gcmc",
            "isotherm",
            "working_capacity",
            "void_fraction",
            "mixture",
            "henry",
            "diffusion",
            "visualize",
            "import_raspa3_output",
        ],
        workflow=[
            "register_structure",
            "inspect_structure",
            "check_charges",
            "isotherm",
            "submit_job",
            "get_job_status",
            "get_job_result",
        ],
        charge_assignment=dict(raspa3=False, eqeq=has_eqeq(), reason=CHARGE_REASON),
        recommendation=(
            "Many points: gRASPA is not enabled. Do not substitute a CPU run without consent. "
            "This profile only executes the local CPU route."
            if count >= 10
            else "Small scan: one CPU process avoids GPU setup and transfer costs."
        ),
        parameters=dict(
            pressure="Explicit Pa, kPa, bar, atm or Torr. Converted to Pa.",
            cells="ceil(2 × cutoff / perpendicular cell width), separately along each axis.",
            sampling="Set initialization and production cycles separately. Verify convergence with longer independent runs.",
            charges="cif reads _atom_site_charge. pseudo_atoms explicitly selects force-field charges.",
            models="Examples apply only to matching site labels and chemistry. Confirm transferability.",
            helium="Explicit He 10.9 K / 2.64 Å probe, Widom insertion at specified probe temperature.",
            source="RASPA3 3.0.28 examples and commands.md",
            helium_source=HE_SOURCE,
        ),
    )


def workspace_file(app, value, limit=16):
    p = Path(value)
    safe = (
        not p.is_absolute()
        and not re.search(r"[:\\\x00]", value)
        and all(part != ".." and not part.startswith(".porous") for part in p.parts)
        and not any((app.root / part).is_symlink() for part in [p, *p.parents])
    )
    require(safe, "Use a workspace-relative path without symlinks.", "PATH_NOT_ALLOWED")
    path = (app.root / p).resolve()
    require(path.is_relative_to(app.root), "Outside workspace", "PATH_NOT_ALLOWED")
    require(path.is_file(), "Missing workspace file: " + value, "NOT_FOUND")
    require(path.stat().st_size <= limit * 1024**2, f"File exceeds {limit} MiB", "RESOURCE_EXHAUSTED")
    return path


def has_eqeq():
    from .charges import eqeq_info
    from .engines import Fault

    try:
        eqeq_info()
        return True
    except (Fault, ImportError, OSError):
        return False


DATA = Path(__file__).parents[1] / "data"


def manifest():
    import json

    return json.loads((DATA / "manifest.json").read_text())


def packaged(model, filename):
    from .util.common import digest

    entry = manifest().get(model, {})
    record = entry.get("extensions") if filename == "guest_sites.json" else entry.get("files", {}).get(filename)
    require(record, "Model or molecule unavailable: " + filename, "CAPABILITY_UNAVAILABLE")
    path = DATA / record["file"]
    require(
        path.is_file() and digest(path.read_bytes()) == record["sha256"],
        "Bundled file changed: " + filename,
        "VALIDATION_FAILED",
    )
    return path


def guest_sites(model="IRMOF-1"):
    import json

    return json.loads(packaged(model, "guest_sites.json").read_text())
