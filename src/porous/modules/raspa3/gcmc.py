"""Build an immutable, reviewable input bundle before starting any simulation."""

import math

from porous.contracts import obj
from porous.modules.catalog import EXAMPLES, HE_SOURCE, available, binary
from porous.modules.charges import sites
from porous.modules.engines import Fault, raspa_version, require
from porous.modules.raspa3.forcefield import load
from porous.modules.registry import PARAMS
from porous.modules.util.common import check, digest, dump

SCALE = dict(Pa=1.0, kPa=1e3, bar=1e5, atm=101325.0, Torr=101325.0 / 760)


def pascal(p):
    return p["value"] * SCALE[p["unit"]]


def expand(args, probe, adapter=None):
    template = args.get("template", {})
    check(obj(PARAMS), template.get("parameters", {}))
    params = {**template.get("parameters", {}), **{k: v for k, v in args.items() if k in PARAMS}}
    required = [
        "structure_model_id",
        "engine",
        "conditions",
        "force_field",
        "charge_scheme",
        "cutoff_angstrom",
        "seed",
        "timeout_s",
    ]
    if adapter:
        required += ["cycles", "initialization_cycles"]
    elif not probe:
        required += ["pressures", "cycles", "initialization_cycles", "loading_kind", "mode"]
    if probe or params.get("loading_kind") in ("excess", "both"):
        required += ["helium"]
    missing = sorted(set(required) - params.keys())
    require(
        not missing,
        "Missing: " + ", ".join(missing),
        "INVALID_ARGUMENT",
        "Supply explicit values or a versioned template.",
        missing=missing,
    )
    if "helium" in params:
        require(params["helium"]["temperature_k"] == params["conditions"]["temperature_k"],
                "He and target temperatures must match.")
    if probe:
        params = {k: params[k] for k in required}
    require(
        params["engine"] == "raspa3",
        "gRASPA execution is not verified.",
        "CAPABILITY_UNAVAILABLE",
        "Select raspa3 explicitly and prepare again.",
    )
    require(
        available(),
        "RASPA3 CLI not available.",
        "CAPABILITY_UNAVAILABLE",
        "Install RASPA3 or configure RASPA3_BIN.",
    )
    require(
        raspa_version() == "3.0.28",
        "This adapter requires verified RASPA3 3.0.28 output.",
        "CAPABILITY_UNAVAILABLE",
        "Check the installed CLI version or configure RASPA3_BIN.",
    )
    require(
        probe or adapter or params["loading_kind"] != "absolute" or "helium" not in params,
        "Remove the helium step for absolute-only results.",
    )
    pressures = list(map(pascal, params.get("pressures", [])))
    require(len(set(pressures)) == len(pressures), "Duplicate pressures after conversion to Pa.")
    if "capacity" in params:
        low, high = map(pascal, params["capacity"])
        require(
            low < high and low in pressures and high in pressures,
            "Request two distinct simulated pressures in low-to-high order.",
        )
    return params, {k: "explicit" if k in args else "template" for k in params}


def simulation(p, cells, gas, index, pressure=None, void=None):
    probe = pressure is None
    cycles = p["helium"]["cycles"] if probe else p["cycles"]
    system = dict(
        Type="Framework",
        Name="framework",
        NumberOfUnitCells=cells,
        ExternalTemperature=float(
            p["helium"]["temperature_k"] if probe else p["conditions"]["temperature_k"]
        ),
        ChargeMethod="Ewald",
        UseChargesFrom="CIF_File" if p["charge_scheme"] == "cif" else "PseudoAtoms",
        CutOffVDW=float(p["cutoff_angstrom"]),
        CutOffCoulomb=float(p["cutoff_angstrom"]),
    )
    component = dict(
        Name="He" if probe else gas, IdealGasRosenbluthWeight=1.0, CreateNumberOfMolecules=0
    )
    if probe:
        component["WidomProbability"] = 1.0
    else:
        system["ExternalPressure"] = pressure
        if void is not None:
            system["HeliumVoidFraction"] = void
        if p["mode"] == "sequential" and index > 1:
            system["RestartFileName"] = "previous.json"
        component.update(
            MolFraction=1.0,
            TranslationProbability=0.5,
            RotationProbability=0.5,
            ReinsertionProbability=0.5,
            SwapProbability=1.0,
        )
    return dict(
        SimulationType="MonteCarlo",
        NumberOfCycles=cycles,
        NumberOfInitializationCycles=0 if probe else p["initialization_cycles"],
        PrintEvery=max(1, cycles // 5),
        RandomSeed=p["seed"] + index,
        Systems=[system],
        Components=[component],
    )


def build(app, args, probe=False, adapter=None, options=None):
    p, origins = expand(args, probe, adapter)
    sid = p["structure_model_id"]
    try:
        inspection = app.get("check_" + sid, "report")
    except Fault:
        raise Fault(
            "VALIDATION_FAILED",
            "This structure has not been inspected.",
            "Call inspect_structure first.",
        )
    require(
        not inspection["finite_components"]
        and not any(x["severity"] == "error" for x in inspection["issues"]),
        "Resolve structural errors or isolated components before preparing a simulation.",
        "VALIDATION_FAILED",
    )
    gas = p["conditions"]["adsorbates"][0]["name"]
    report, raw = sites(app, sid, p["cutoff_angstrom"])
    if p["charge_scheme"] == "cif":
        require(
            report["state"] == "neutral",
            "CIF charge state: " + report["state"],
            "VALIDATION_FAILED",
            "Use check_charges. Supply complete, neutral charges or explicitly confirm a validated force-field model.",
        )
    cells = report["unit_cells"]
    require(
        math.prod(cells) * report["atom_count"] <= 200000,
        "Supercell too large for the local adapter.",
        "RESOURCE_EXHAUSTED",
    )
    ff, mol = load(app, p, gas, report, probe=probe)
    files = {"framework.cif": raw.rstrip() + "\n", "force_field.json": ff, gas + ".json": mol}
    for guest in p["conditions"]["adsorbates"][1:]:
        other, definition = load(app, p, guest["name"], report)
        require(other == ff, "Guest force fields differ.")
        files[guest["name"] + ".json"] = definition
    steps = []
    engine = dict(name="raspa3", version=raspa_version())
    exe_hash = digest(binary().read_bytes())
    void = None
    cache_key = None
    if "helium" in p:
        from .void_fraction import helium_step

        step, cache_key, void = helium_step(app, sid, ff, files, p, cells, gas, exe_hash, probe)
        steps.append(step)
    if adapter:
        steps.extend(adapter.stages(p, cells, options))
    elif p.get("pressures"):
        from porous.workflows.isotherm import points

        steps.extend(points(p, cells, gas, void))
    bundle = dict(files=files, steps=steps, site_check=report)
    if adapter:
        bundle["options"] = options
    uri = app.save(bundle)
    actual = [s for s in steps if "cached" not in s]
    meta = dict(
        engine=engine,
        executable_sha256=exe_hash,
        parameters=p,
        parameter_sources=origins,
        cell_rule="ceil(2 × cutoff / perpendicular width)",
        template={k: args["template"][k] for k in ("name", "version")}
        if "template" in args
        else None,
        force_field_source=(
            "RASPA3 examples/" + EXAMPLES[p["force_field"]]
            if isinstance(p["force_field"], str)
            else p["force_field"]["source"]
        ),
        input_uri=uri,
        unit_cells=cells,
        site_count=report["atom_count"],
        charge_e=report["effective_charge_e"],
        budget=dict(
            backend="local_cpu",
            concurrency=1,
            simulations=len(actual),
            max_engine_seconds=len(actual) * p["timeout_s"],
            cycles=sum(
                s["simulation"]["NumberOfCycles"] + s["simulation"]["NumberOfInitializationCycles"]
                for s in actual
            ),
        ),
        execution_settings=dict(
            moves="rigid translation 0.5, rotation 0.5, reinsertion 0.5, swap 1.0 for GCMC",
            charges="Ewald",
            fluid="RASPA3 EOS",
            framework="rigid",
            seed_rule="base seed + point index, helium uses base",
            files={
                name: "sha256:" + digest((data if isinstance(data, str) else dump(data)).encode())
                for name, data in files.items()
            },
        ),
        stages=[
            {k: v for k, v in s.items() if k not in ("simulation", "cached")}
            | {"reused": "cached" in s}
            for s in steps
        ],
        rationale="RASPA3 rigid single-component moves, Ewald, EOS fugacity. Cell widths >= 2 × cutoff. "
        "Seeds increment by pressure index. Validate sampling and model transferability before research use.",
        helium_source=HE_SOURCE if cache_key else None,
        dependency_policy="Inject verified helium fraction before GCMC. If absent keep absolute only. "
        "Sequential points require previous coordinates, never previous statistics.",
    )
    if isinstance(p["force_field"], str):
        from ..catalog import guest_sites, manifest

        meta["model"] = manifest()[p["force_field"]]
        meta["guest_sources"] = {
            name: {key: data[key] for key in ("source", "scope", "eos") if key in data}
            for name, data in guest_sites(p["force_field"]).items() if name + ".json" in files
        }
    if adapter:
        meta["budget"]["cycles"] += sum(
            s["simulation"].get("NumberOfEquilibrationCycles", 0) for s in steps
        )
        meta["parameters"].update(options)
        meta["execution_settings"]["seed_rule"] = "base seed + stage index, see simulation preview"
        meta["parameter_sources"].update({k: "explicit" for k in options})
        meta["execution_settings"].pop("moves")
        meta["execution_settings"]["simulations"] = [s["simulation"] for s in steps]
        meta["rationale"] = adapter.DESCRIPTION
        if adapter.TASK != "mixture_gcmc":
            meta["dependency_policy"] = "Independent runs; preserve each verified statistic."
            meta["execution_settings"]["fluid"] = (
                "Fixed loading NVT" if adapter.TASK == "diffusivity" else "Zero loading Widom"
            )
            meta["execution_settings"]["seed_rule"] = "base seed + zero-based run index"
    meta["parameter_evidence"] = {}

    def record(path, obj, source):
        if isinstance(obj, dict):
            for k, v in obj.items():
                record(f"{path}.{k}", v, source)
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                record(f"{path}[{i}]", v, source)
        else:
            meta["parameter_evidence"][path] = source

    for key, value in p.items():
        record(key, value, origins.get(key, "explicit"))
    meta["parameter_evidence"]["unit_cells"] = "structure+cutoff"
    if cache_key:
        meta["parameter_evidence"]["helium_fraction"] = (
            "cached" if void is not None else "pending Widom"
        )
    return meta, cache_key


def single(app, args):
    args = dict(args)
    args.update(pressures=[args.pop("pressure")], mode="independent")
    plan, cache = build(app, args)
    plan["parameter_sources"]["mode"] = "single point"
    plan["parameter_evidence"]["mode"] = "single point"
    return plan, cache
