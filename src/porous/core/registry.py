"""One public name per tool. Stored plans always use their original identifiers."""

import re
from copy import deepcopy

RENAMES = {
    k: "raspa3_" + k
    for k in "diffusion henry gcmc isotherm mixture void_fraction validate_inputs forcefield".split()
}
RENAMES.update(import_raspa3_output="raspa3_import_output", simulate_pxrd="pymatgen_simulate_pxrd")
RENAMES.update(
    {k: "zeopp_" + k for k in ("pore_geometry", "pore_surface_volume", "pore_size_distribution")}
)
DESIGN = ("mofun", "autografs", "pormake", "mofflow2", "mofdiff")
AI = ("mofflow2", "mofdiff")
PACKAGES = ("lammps", "vasp", "bader", *DESIGN)
JOBS = {"submit_job", "get_job_status", "cancel_job", "get_job_result"}


def configure(app, compat, packages):
    app.packages = packages
    app.modern = compat != "legacy" and not app.testing
    app.contracts = app.tools.copy()
    app.names = {}
    for key, schema in app.contracts.items():
        name = RENAMES.get(key, key) if app.modern else key
        if name in app.names:
            raise ValueError(name)
        app.names[name] = key
    if app.modern:
        app.tools = {
            name: dict(deepcopy(app.contracts[key]), name=name) for name, key in app.names.items()
        }


def translate(app, key, result):
    if app.modern and key in ("recommend_workflow", "catalog"):

        def visit(obj):
            if isinstance(obj, dict):
                for field, val in obj.items():
                    if field == "tool" and isinstance(val, str):
                        obj[field] = RENAMES.get(val, val)
                    elif (
                        field in ("supported", "workflow")
                        and isinstance(val, list)
                        and all(isinstance(x, str) for x in val)
                    ):
                        obj[field] = [RENAMES.get(x, x) for x in val]
                    else:
                        visit(val)
            elif isinstance(obj, list):
                for x in obj:
                    visit(x)

        visit(result)
    return result


def install(app):
    from importlib import import_module

    from porous.modules.engines import require
    from porous.modules.registry import TOOLS
    from porous.workflows.multiengine import extend

    enabled = set(app.packages)
    require(
        app.modern and enabled <= set(PACKAGES),
        "Select new engines only in modern mode.",
    )
    common = {"catalog", "recommend_workflow", "convert_structure", "visualize"}
    if enabled & {"lammps", "bader", *AI}:
        common |= JOBS
    for key in sorted(common):
        app.names[key] = key
        app.tools.setdefault(key, deepcopy(TOOLS[key]))
    if enabled.intersection(DESIGN):
        from porous.modules.design.library import install as install_blocks

        install_blocks(app)
    for package in app.packages:
        import_module("porous.modules." + package).install(app)
    for schema in app.tools.values():
        defs = schema["outputSchema"]["$defs"]
        if "job" in defs:
            defs["job"]["properties"]["engine"]["enum"] += ["lammps", "bader", *AI]
    extend(app.tools["recommend_workflow"]["inputSchema"]["properties"])


def prompt(app, text):
    if not app.modern:
        return text
    return re.sub(
        r"(?<![a-zA-Z0-9_])(" + "|".join(RENAMES) + r")(?![a-zA-Z0-9_])",
        lambda m: RENAMES[m[1]],
        text,
    )
