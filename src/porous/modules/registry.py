"""Opt-in MCP contracts. Never register these tools on the counter-only service."""

from porous.contracts import (
    BOOLEAN,
    OBJECT,
    PAGE,
    SID,
    STRING,
    arr,
    num,
    obj,
    ref,
    text,
    wrap,
)

from .raspa3 import diffusion, henry, mixture
from .recommend_workflow import fields as recommendation_fields, recommend

CYCLES = num("Production cycles, at least five blocks", 10, 10**8, "integer")
PRESSURE = obj(
    dict(
        value=num("Positive pressure", 1e-12, 1e12),
        unit=text("Pressure unit", "Pa", "kPa", "bar", "atm", "Torr"),
    ),
    ["value", "unit"],
)
TEMP = num("Temperature in K", 1e-6, 10000)
GAS = obj(
    dict(name=text("Molecule definition stem"), mole_fraction={"type": "number", "const": 1}),
    ["name", "mole_fraction"],
)
HE = obj(
    dict(temperature_k=TEMP, cycles=CYCLES, probe=text("LJ 10.9 K / 2.64 Å", "He-10.9-2.64")),
    ["temperature_k", "cycles", "probe"],
)
CUSTOM = dict(
    force_field_file=text("Relative force_field.json path"),
    molecule_file=text("Relative molecule JSON path"),
    source=text("Model citation"),
    version=text("Model version"),
    units=text("Native units", "K,angstrom,e,amu,Pa"),
)
PARAMS = dict(
    structure_model_id=SID,
    engine=text("Select a backend explicitly", "raspa3", "graspa"),
    conditions=obj(
        dict(temperature_k=TEMP, adsorbates=dict(type="array", items=GAS, minItems=1, maxItems=1)),
        ["temperature_k", "adsorbates"],
    ),
    pressures=dict(type="array", items=PRESSURE, minItems=1, maxItems=100),
    force_field={
        "anyOf": [
            text("Installed example model", "Cu-BTC", "IRMOF-1"),
            obj(CUSTOM, CUSTOM),
            obj(
                {
                    **{k: v for k, v in CUSTOM.items() if k != "molecule_file"},
                    "molecule_files": {"type": "object", "additionalProperties": STRING},
                },
                ["force_field_file", "molecule_files", "source", "version", "units"],
            ),
        ]
    },
    charge_scheme=text("Framework charges with Ewald", "cif", "pseudo_atoms"),
    cycles=CYCLES,
    initialization_cycles=num("Initialization cycles", 0, 10**8, "integer"),
    cutoff_angstrom=num("VDW and Coulomb cutoff, Å", 1, 50),
    seed=num("Base seed. Each pressure uses a distinct seed.", 1, 2**31 - 1, "integer"),
    mode=text("Order of pressure points", "independent", "sequential"),
    loading_kind=text(
        "Use helium for excess or both. Omit helium for absolute only.",
        "absolute",
        "excess",
        "both",
    ),
    helium=HE,
    timeout_s=num("Wall clock limit per simulation in seconds", 1, 86400, "integer"),
    capacity=dict(
        type="array",
        items=PRESSURE,
        minItems=2,
        maxItems=2,
        description="Low and high pressure for working capacity, in this order.",
    ),
)
TEMPLATE = obj(
    dict(
        name=text("Template name"),
        version=text("Version"),
        parameters=dict(
            type="object",
            description="Defaults using the same keys as the explicit calculation parameters.",
        ),
    ),
    ["name", "version", "parameters"],
)
PREP = dict(
    **PARAMS,
    template=TEMPLATE,
    replace_job_id=text("Invalidate this unsubmitted job when revising"),
)
JOB = dict(
    job_id=dict(type="string", pattern="^job_[A-Za-z0-9]{8,}$", description="Existing job ID")
)
PREPARED = dict(job=ref("job"), plan=OBJECT, confirmation_token=STRING)
STATUS = dict(job=ref("job"), steps=arr(OBJECT))
RESULT = dict(
    **PAGE,
    job=ref("job"),
    steps=arr(OBJECT),
    datasets=arr(ref("isotherm_dataset")),
    capacity=OBJECT,
    properties=arr(ref("property")),
    provenance=ref("provenance"),
)
TOOLS = {}


def add(name, description, fields, required, outputs, mandatory=(), write=False):
    TOOLS[name] = dict(
        name=name,
        description=description,
        inputSchema=obj(fields, required),
        outputSchema=wrap(outputs, mandatory),
        annotations=dict(
            readOnlyHint=not write,
            destructiveHint=name == "cancel_job",
            idempotentHint=name != "cancel_job",
            openWorldHint=False,
        ),
    )


add(
    "catalog",
    "Check workflow support and backend restrictions. For GPU, use with health_check and provide point_count.",
    dict(point_count=num("Planned points", 1, 100, "integer")),
    [],
    dict(guide=OBJECT),
    ["guide"],
)
add(
    "check_charges",
    "Verify original CIF site mapping, charge coverage, neutrality and cell counts. Required before advising on missing charges.",
    dict(structure_model_id=SID, cutoff_angstrom=PARAMS["cutoff_angstrom"]),
    ["structure_model_id", "cutoff_angstrom"],
    dict(report=OBJECT, **PAGE),
    ["report"],
)
add(
    "assign_charges",
    "Prepare EQeq for an ordered neutral P1 cell. Confirm before execution.",
    dict(structure_model_id=SID, method=text("Requested backend", "raspa3", "eqeq", "ddec")),
    ["structure_model_id", "method"],
    PREPARED,
    PREPARED,
    True,
)
SINGLE = {k: v for k, v in PREP.items() if k not in ("pressures", "mode", "capacity", "template")}
SINGLE["pressure"] = PRESSURE
add(
    "gcmc",
    "Prepare one single-gas pressure point. Review plan before submit_job.",
    SINGLE,
    ["pressure"],
    PREPARED,
    PREPARED,
    True,
)
add(
    "isotherm",
    "Prepare single-gas GCMC. Preview inputs via plan.input_uri. Confirm the entire plan before submit.",
    PREP,
    [],
    PREPARED,
    ["job", "plan", "confirmation_token"],
    True,
)
PROBE_FIELD = {k: v for k, v in CUSTOM.items() if k != "molecule_file"}
add(
    "void_fraction",
    "Prepare Widom void fraction. Use He as sole adsorbate for a standalone probe or the target gas for compatible reuse.",
    {
        **{k: v for k, v in PREP.items()
           if k not in ("pressures", "capacity", "cycles", "mode", "loading_kind", "initialization_cycles")},
        "force_field": {"anyOf": [*PARAMS["force_field"]["anyOf"], obj(PROBE_FIELD, PROBE_FIELD)]},
    },
    [],
    PREPARED,
    ["job", "plan", "confirmation_token"],
    True,
)
add(
    "validate_inputs",
    "Call inspect_structure first. Validate a complete GCMC input bundle without creating or submitting a job.",
    dict(
        **PARAMS,
        template=TEMPLATE,
        calculation_type=text("Supported non-specialized task", "validate_inputs"),
    ),
    ["calculation_type"],
    dict(plan=OBJECT),
    ["plan"],
)
add(
    "submit_job",
    "Submit an explicitly approved plan. A retry with the same job ID and token returns the same job without restarting.",
    dict(**JOB, confirmed=BOOLEAN, confirmation_token=text("Digest of reviewed plan")),
    ["job_id", "confirmed", "confirmation_token"],
    dict(job=ref("job"), already_submitted=BOOLEAN),
    ["job", "already_submitted"],
    True,
)
TOOLS_DIRECTION = dict(arr(STRING, "Optional mixture selectivity numerator then denominator"),
                       minItems=2, maxItems=2, uniqueItems=True)
for name, desc in [
    ("get_job_status", "Read state and per-point progress."),
    ("get_job_result", "Read verified results, errors, units and raw data links."),
    ("cancel_job", "Cancel this queued or running job."),
]:
    add(
        name,
        desc,
        dict(JOB, direction=TOOLS_DIRECTION) if name == "get_job_result" else JOB,
        ["job_id"],
        RESULT if name == "get_job_result" else STATUS,
        ["job"],
        name == "cancel_job",
    )
add(
    "import_raspa3_output",
    "Read a single completed RASPA3 framework text output. No simulation or merging.",
    dict(path=text("Workspace-relative output .txt")),
    ["path"],
    dict(result=OBJECT, source=OBJECT),
    ["result", "source"],
)


ADAPTERS = {"mixture": mixture, "henry": henry, "diffusion": diffusion}


def multi_conditions():
    comp = obj(
        dict(name=GAS["properties"]["name"], mole_fraction=num("Gas mole fraction", 1e-12, 1)),
        ["name", "mole_fraction"],
    )
    return obj(
        dict(temperature_k=TEMP, adsorbates=dict(type="array", items=comp, minItems=2)),
        ["temperature_k", "adsorbates"],
    )


BASE = {
    k: v
    for k, v in SINGLE.items()
    if k not in ("pressure", "helium", "loading_kind", "replace_job_id")
}
for tool_name, adapter in ADAPTERS.items():
    fields, required = adapter.inputs(BASE)
    add(tool_name, adapter.DESCRIPTION, fields, required, PREPARED, PREPARED, True)
FIELD = {
    k: PARAMS[k]
    for k in ["structure_model_id", "charge_scheme", "force_field", "conditions", "cutoff_angstrom"]
}
FIELD["conditions"] = {"anyOf": [PARAMS["conditions"], multi_conditions()]}
add(
    "forcefield",
    "Check site types and effective charges. pseudo_atoms reads force-field charges, which may be nonzero.",
    FIELD,
    ["structure_model_id", "charge_scheme", "force_field", "conditions", "cutoff_angstrom"],
    dict(report=OBJECT),
    ["report"],
)

add(
    "visualize",
    "Plot a stored isotherm or PSD with its source table. Never starts a simulation.",
    dict(source_id=STRING, log_x=BOOLEAN),
    ["source_id"],
    dict(source_id=STRING, figure_uri=STRING, table_uri=STRING, points={"type": "integer"}),
    ["source_id", "figure_uri", "table_uri", "points"],
    True,
)


ENDPOINT = obj(dict(dataset_id=text("Stored isotherm_dataset_id"), pressure=PRESSURE),
               ["dataset_id", "pressure"])
add(
    "working_capacity",
    "Subtract desorption from adsorption using two compatible stored points, including temperature swings.",
    dict(adsorption=ENDPOINT, desorption=ENDPOINT),
    ["adsorption", "desorption"], dict(analysis=OBJECT), ["analysis"],
)
add(
    "convert_structure",
    "Convert a registered periodic geometry. Read the converted text from resource_uri. Review metadata losses.",
    dict(structure_model_id=SID, target_format=text("Output format", "cif", "poscar", "xyz", "lammps_data"),
         allow_lossy=dict(BOOLEAN, description="Explicitly allow stripping charges, constraints or topology.")),
    ["structure_model_id", "target_format"], dict(conversion=OBJECT), ["conversion"], True,
)


def dispatch(app, name, args):
    if name == "working_capacity":
        from porous.workflows.isotherm import working_capacity

        return dict(analysis=working_capacity(app, **args))
    if name == "convert_structure":
        return dict(conversion=app.convert(**args))
    if name == "recommend_workflow":
        return dict(recommendation=recommend(app, args))
    if name == "visualize":
        from .visualize import plot

        return plot(app, args["source_id"], args.get("log_x", False))
    from .catalog import catalog
    from .charges import sites
    from .raspa3.gcmc import build, single
    from .raspa3.import_raspa3_output import read_output
    from .util.comm import manage, prepare

    if name in ADAPTERS:
        adapter = ADAPTERS[name]
        adapter.validate(args)
        opts = {k: v for k, v in args.items() if k not in PARAMS and k != "replace_job_id"}
        return prepare(app, args, adapter.TASK, build(app, args, adapter=adapter, options=opts))
    if name == "forcefield":
        from .raspa3.forcefield import load

        report, _ = sites(app, args["structure_model_id"], args["cutoff_angstrom"])
        from .engines import require

        require(
            args["charge_scheme"] != "cif" or report["state"] == "neutral",
            "Invalid CIF charges.",
            "VALIDATION_FAILED",
        )
        guests = args["conditions"]["adsorbates"]
        if len(guests) > 1:
            mixture.validate(
                dict(args, direction=[g["name"] for g in guests[:2]], loading_kind="absolute")
            )
        for gas in guests:
            load(app, args, gas["name"], report, probe=len(guests) == 1 and gas["name"] == "He")
        report.pop("sites")
        return dict(report=report)
    if name == "gcmc":
        return prepare(app, args, "gcmc", single(app, args))
    if name == "catalog":
        return dict(guide=catalog(args.get("point_count", 1)))
    if name == "check_charges":
        data, _ = sites(app, args["structure_model_id"], args["cutoff_angstrom"])
        return dict(report=data)
    if name == "assign_charges":
        from .charges import plan_assignment

        return prepare(app, args, name, plan_assignment(app, args))
    if name == "import_raspa3_output":
        return read_output(app, args["path"])
    if name == "validate_inputs":
        return dict(plan=dict(build(app, args)[0], task="gcmc_isotherm", protocol_version="0.3"))
    if name in ("isotherm", "void_fraction"):
        return prepare(
            app,
            args,
            "void_fraction" if name == "void_fraction" else "gcmc_isotherm",
            build(app, args, name == "void_fraction"),
        )
    return manage(app, name, args)


add(
    "recommend_workflow",
    "Read-only. Map a research goal and known inputs to methods, dependencies, missing data, candidates and scientific risks. Never prepares or authorizes jobs.",
    recommendation_fields(PARAMS),
    ["goal"],
    dict(recommendation=OBJECT),
    ["recommendation"],
)
