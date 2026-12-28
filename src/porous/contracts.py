"""Tool contracts. Shared object schemas are embedded as local $defs."""

import json
from copy import deepcopy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = {
    p.stem: json.loads(p.read_text()) for p in (Path(__file__).parent / "schemas").glob("*.json")
}


def obj(fields, required=(), desc=None):
    s = dict(type="object", properties=fields, required=list(required), additionalProperties=False)
    if desc:
        s["description"] = desc
    return s


def text(d, *options):
    return dict(
        type="string", description=d, **({"enum": list(options)} if options else {"minLength": 1})
    )


def num(d, lo, hi, kind="number"):
    return dict(type=kind, minimum=lo, maximum=hi, description=d)


def arr(elem, d="Items"):
    return dict(type="array", items=elem, description=d)


def ref(n):
    return {"$ref": "#/$defs/" + n}


def wrap(fields, req):
    success = obj(fields, req)
    result = {"type": "object", "anyOf": [success, ref("error")], "$defs": {}}

    def read_refs(node):
        if isinstance(node, dict):
            if "$ref" in node:
                n = node["$ref"].split("/")[-1].removesuffix(".json")
                node.update(ref(n))
                if n not in result["$defs"]:
                    sub = deepcopy(SCHEMAS[n])
                    for k in ("$schema", "$id"):
                        sub.pop(k, None)
                    result["$defs"][n] = sub
                    read_refs(sub)
            else:
                for val in node.values():
                    read_refs(val)
        if isinstance(node, list):
            for val in node:
                read_refs(val)

    read_refs(result["anyOf"])
    return result


SID = text("Registered structure ID returned by register_structure.")
STRING = {"type": "string"}
BOOLEAN = {"type": "boolean"}
NUMBER = {"type": "number"}
OBJECT = {"type": "object"}
PAGE = dict(
    truncated=BOOLEAN,
    total_count={"type": "integer"},
    returned_count={"type": "integer"},
    next_cursor={"type": ["string", "null"]},
    resource_uri=STRING,
)
PROBE = obj(
    {"name": text("Probe label"), "radius_angstrom": num("Probe radius in Å", 1e-6, 100)},
    ["name", "radius_angstrom"],
    "Probe for accessibility, not a diameter.",
)
SOURCE = obj(
    {
        "kind": text("File source", "path", "content"),
        "path": text("Workspace-relative path"),
        "content_base64": text("Base64-encoded structural file"),
    },
    ["kind"],
    "Use exactly one matching source.",
)
POINT = arr(num("Fractional coordinate", -1e4, 1e4), "Three fractional components")
POINT.update(minItems=3, maxItems=3)
INDEX = num("Zero-based atom index in the current structure", 0, 10**7, "integer")
OP = obj(
    dict(
        operation=text("Explicit repair", "remove_solvent", "add_hydrogen", "resolve_disorder"),
        indices=arr(INDEX, "All sites of disconnected guests or selected disordered sites"),
        species=text("Occupant to retain at the selected sites"),
        fractional=POINT,
    ),
    ["operation"],
    "Guest removal by site, H insertion at a supplied position, or explicit occupancy choice.",
)
GEOM = dict(
    structure_policy=text(
        "Strict by default. as_is explicitly retains disconnected guests.", "strict", "as_is"
    ),
    probe=PROBE,
    engine=text("Geometry backend", "zeopp", "poreblazer", "mofstructure"),
    engine_options=obj(
        {
            "zeopp": obj(
                {"sampling_points": num("Monte Carlo samples", 10, 1000000, "integer")},
                desc="Zeo++ sampling options",
            )
        },
        desc="Whitelisted settings.",
    ),
)
PROPS = arr(ref("property"))
TOOLS = {}


def tool(n, d, fields, required, output, req, ro=True):
    TOOLS[n] = dict(
        name=n,
        description=d,
        inputSchema=obj(fields, required),
        outputSchema=wrap(output, req),
        annotations=dict(
            readOnlyHint=ro, idempotentHint=True, destructiveHint=False, openWorldHint=False
        ),
    )


tool(
    "health_check",
    "Check runtime installation and engine availability. For GPU requests also inspect catalog for supported workflows and limits.",
    {},
    [],
    dict(
        server_version=STRING,
        protocol_version=STRING,
        mcp_spec_version=STRING,
        engines=arr(OBJECT),
        profiles_enabled=arr(STRING),
        capabilities=OBJECT,
    ),
    [
        "server_version",
        "protocol_version",
        "mcp_spec_version",
        "engines",
        "profiles_enabled",
        "capabilities",
    ],
)
tool(
    "list_objects",
    "Look up existing IDs instead of registering again. Returns a stable page of summaries, not full files.",
    dict(
        object_type=text(
            "Object collection",
            "material",
            "structure_model",
            "job",
            "isotherm_dataset",
            "property",
            "calculation",
        ),
        cursor=text("Opaque cursor from the preceding response"),
        limit=num("Maximum page length", 1, 200, "integer"),
        filter=obj(
            {
                "material_class": text("Exact material class"),
                "material_id": text("Exact material ID"),
                "state": text("Job state"),
            },
            desc="Exact matches",
        ),
    ),
    ["object_type"],
    dict(objects=arr(OBJECT), **PAGE),
    ["objects", "next_cursor", "truncated", "total_count", "returned_count"],
)
tool(
    "register_structure",
    "Register CIF, POSCAR, XYZ or LAMMPS data once. Reuse IDs later. Returns material, model and parsing warnings.",
    dict(
        source=SOURCE,
        material_class_hint=text(
            "Optional material family", *SCHEMAS["material"]["properties"]["material_class"]["enum"]
        ),
        name=text("Label, optionally with format extension"),
    ),
    ["source"],
    dict(material=ref("material"), structure_model=ref("structure_model"), warnings=arr(STRING)),
    ["material", "structure_model", "warnings"],
    False,
)


def structure(n, d, fields, out, req, extra=(), ro=True):
    tool(n, d, dict(structure_model_id=SID, **fields), ["structure_model_id", *extra], out, req, ro)


structure(
    "inspect_structure",
    "Check structure before analysis. Returns composition, periodicity, charge coverage and ranked issues. Never repairs.",
    dict(rule_set=text("Additional checks", "auto", "generic", "mofchecker")),
    dict(report=OBJECT, properties=PROPS),
    ["report", "properties"],
)
structure(
    "curate_structure",
    "Explicitly repair selected sites after inspection. Not an optimizer. Returns a derived model, parent history and a recheck.",
    dict(
        operations={
            **arr(OP, "Ordered operations on successive site indices."),
            "minItems": 1,
            "maxItems": 100,
        }
    ),
    dict(structure_model=ref("structure_model"), report=OBJECT),
    ["structure_model", "report"],
    ["operations"],
    False,
)
structure(
    "identify_material",
    "Identify an inspected MOF via MOFid or layered COF by topology and stacking. Not a geometry calculation. Returns identifiers and evidence.",
    dict(
        method=text(
            "Use mofid for MOFs and cof_stacking for COFs. IZA reserved.",
            "auto",
            "mofid",
            "cof_stacking",
            "rcsr",
            "iza",
        )
    ),
    dict(material=ref("material"), identification=OBJECT, warnings=arr(STRING)),
    ["material", "identification", "warnings"],
)
for n, d in [
    (
        "pore_geometry",
        "Global PLD/LCD and optional probe channels. Supply radius, not diameter. No sampling options.",
    ),
    (
        "pore_surface_volume",
        "Measure probe-accessible area, volume and void fraction. Returns geometric quantities, never BET. Supply a probe.",
    ),
    (
        "pore_size_distribution",
        "Sample a geometric pore size histogram. Zeo++ only supports native 0.1 Å bins. Never substitute another width without user approval.",
    ),
]:
    fields = GEOM.copy()
    if n == "pore_geometry":
        fields.pop("engine_options")
    if n == "pore_size_distribution":
        fields["bin_width_angstrom"] = num("Requested bin width in Å. Unsupported widths are rejected, never rounded.", 0.1, 100)
    structure(
        n,
        d,
        fields,
        dict(properties=PROPS, channels=OBJECT, **PAGE),
        ["properties"] + (["resource_uri"] if n == "pore_size_distribution" else []),
    )
structure(
    "simulate_pxrd",
    "Simulate diffraction from a model. Supply wavelength and angle range. Returns peaks and a spectrum URI, not an experimental assignment.",
    dict(
        wavelength_angstrom=num("Wavelength in Å", 0.01, 100),
        two_theta_range={
            **arr(num("2θ in degrees", 0, 180), "Increasing [low, high] in degrees"),
            "minItems": 2,
            "maxItems": 2,
        },
    ),
    dict(peaks=arr(OBJECT), conditions=OBJECT, provenance=ref("provenance"), **PAGE),
    ["peaks", "conditions", "resource_uri", "provenance"],
)
CORE = tuple(TOOLS)
tool(
    "prepare_calculation",
    "Isolated validation service only. Prepare a synthetic non-isotherm check. Never executes an engine.",
    dict(
        engine=text("Simulated engine", "graspa", "raspa3"),
        structure_model_id=SID,
        calculation_type=text("Test type", "widom_henry"),
        conditions=obj(
            dict(
                temperature_k=num("Temperature K", 0.01, 1e5),
                adsorbates=arr(obj({"name": text("Adsorbate")}, ["name"], "Species"), "Species"),
            ),
            ["temperature_k", "adsorbates"],
            "Test conditions",
        ),
        force_field=text("Force field"),
        charge_scheme=text("Charges"),
        cycles=num("Cycles", 1, 10**9, "integer"),
    ),
    [
        "engine",
        "structure_model_id",
        "calculation_type",
        "conditions",
        "force_field",
        "charge_scheme",
        "cycles",
    ],
    {"job": ref("job")},
    ["job"],
    False,
)
tool(
    "submit_job",
    "Test service only. Confirm a prepared job once. Returns original job on repeats. Counts executions without launching calculations.",
    dict(job_id=text("Job ID"), confirmed={"type": "boolean", "description": "User confirmation"}),
    ["job_id"],
    dict(job=ref("job"), already_submitted=BOOLEAN),
    ["job", "already_submitted"],
    False,
)
