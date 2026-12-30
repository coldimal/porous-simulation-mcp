"""Read-only goal routing. Steps are proposals and never create jobs."""

from porous.core.capabilities import capability
from porous.modules.engines import require

ROUTES = {
    "self_diffusion": ("lammps", "prepare dynamics diffusion"),
    "thermal_expansion": ("lammps", "import_model relaxation dynamics thermal_expansion"),
    "thermal_stability": ("lammps", "import_model relaxation dynamics thermal_stability"),
    "elasticity": ("lammps", "import_model relaxation mechanical elastic"),
    "adsorption_mechanism": ("vasp", "relaxation static adsorption_energy charge_density"),
    "electronic_structure": ("vasp", "relaxation static dos band"),
    "charge_partition": ("bader", "partition analysis"),
}


def extend(fields):
    from porous.contracts import BOOLEAN, arr, num

    fields["existing_acf"] = BOOLEAN
    fields["temperatures_k"] = dict(
        arr(num("Temperature K", 0.1, 5000)), minItems=1, maxItems=32, uniqueItems=True
    )
    fields["pressure_atm"] = num("External pressure atm", -1e5, 1e5)
    fields["goal"]["enum"].extend(k for k in ROUTES if k not in fields["goal"]["enum"])
    fields["engine"]["enum"].extend(["lammps", "vasp", "bader"])


def route(app, name, a):
    if name == "catalog":
        if app.adsorption:
            from porous.modules.catalog import catalog

            guide = catalog(a.get("point_count", 1))
        else:
            guide = dict(backends={}, supported=[], automatic_fallback=False)
        for package in app.packages:
            info = capability(package)
            guide["backends"][package] = info
            guide["supported"].extend(k for k in app.handlers if k.startswith(package + "_"))
        guide["supported"].extend(k for k in app.handlers if k.startswith("mof_"))
        guide["references"] = {
            "lammps": "https://docs.lammps.org/units.html",
            "vasp": "https://vasp.at/wiki/CHGCAR",
            "bader": "https://henkelmanlab.org/code/bader/",
        }
        return dict(guide=guide)
    goal = a["goal"]
    if goal not in ROUTES or a.get("engine") in ("raspa3", "graspa"):
        require(
            not set(a) & {"temperatures_k", "pressure_atm", "existing_acf"},
            "Choose a matching software profile.",
        )
    if goal not in ROUTES or (
        goal == "self_diffusion"
        and a.get("engine", "raspa3") in ("raspa3", "graspa")
        and app.adsorption
    ):
        require(
            app.adsorption and a.get("engine", "raspa3") in ("raspa3", "graspa"),
            "No route for selected engine.",
            "CAPABILITY_UNAVAILABLE",
        )
        return None
    package, path = ROUTES[goal]
    require(
        a.get("engine", package) == package and package in app.packages,
        "Enable " + package + " explicitly. No fallback.",
        "CAPABILITY_UNAVAILABLE",
    )
    if goal == "charge_partition" and a.get("existing_acf"):
        path = "analysis"
    if "structure_model_id" in a:
        app.get(a["structure_model_id"], "structure_model")
    steps = []

    def add(tool, deps, action):
        require(tool in app.tools, "Unavailable tool: " + tool, "CAPABILITY_UNAVAILABLE")
        steps.append(dict(id=str(len(steps) + 1), tool=tool, depends_on=deps, action=action))
        return steps[-1]["id"]

    last = add("inspect_structure", [], "Verify ordered periodic input and material version.")
    for task in path.split():
        if task in ("charge_density", "band"):
            last = next(x["id"] for x in steps if x["tool"] == "vasp_static")
        note = {
            "prepare": "Verify guest and absolute integer loading per supercell. Pack and equilibrate if no restart.",
            "import_model": "Review bonded force field and atom map.",
            "dynamics": "Use independent seeds and equilibrate each temperature. Preserve failed points.",
            "static": "Prepare inputs or import externally converged files. No VASP submission.",
            "adsorption_energy": "Map relaxed and frozen references independently.",
            "charge_density": "Require matched frozen fragments and grids.",
        }.get(task, "Check inputs and convergence.")
        last = add(package + "_" + task, [last], note)
        if task in ("dynamics", "relaxation", "partition") and package != "vasp":
            for t in ("submit_job", "get_job_status", "get_job_result"):
                last = add(
                    t,
                    [last],
                    "Only with explicit confirmation of prepared plan."
                    if t == "submit_job"
                    else "Verify job state.",
                )
    if goal == "adsorption_mechanism" and "bader" in app.packages:
        add(
            "bader_analysis",
            [next(x["id"] for x in steps if x["tool"] == "vasp_static")],
            "Optional ACF import independent of energy.",
        )
    info = capability(package)
    missing = []
    if not a.get("structure_model_id"):
        missing.append("structure_model_id")
    if goal == "self_diffusion":
        require(
            a.get("loading_kind", "absolute") == "absolute",
            "Excess loading is not a molecule count.",
        )
        missing.extend(k for k in ("temperature_k", "gases") if k not in a)
        missing.extend(["verified_guest_count_and_positions", "reviewed_force_field"])
    if goal.startswith("thermal"):
        missing.extend(k for k in ("temperatures_k", "pressure_atm") if k not in a)
        if goal == "thermal_expansion" and len(a.get("temperatures_k", [])) < 3:
            missing.append("three_equilibrated_temperatures")
    if goal == "adsorption_mechanism":
        missing.append("matched_relaxed_and_frozen_reference_files")
    needs_execution = any(x["tool"] == "submit_job" for x in steps)
    return dict(
        recommendation=dict(
            goal=goal,
            engine=package,
            steps=steps,
            requested=a,
            missing=missing,
            capability=info,
            status="blocked" if needs_execution and not info["execute"] else "review_required",
            authorization=False,
            automatic_fallback=False,
        )
    )
