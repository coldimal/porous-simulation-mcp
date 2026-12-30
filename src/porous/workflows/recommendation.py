"""Pure planning, static checks and compatible cache lookup. Never call build()."""

import math

from porous.modules import catalog, charges
from porous.modules.raspa3 import diffusion, forcefield, henry, mixture
from porous.modules.engines import Fault, raspa_version, require
from porous.modules.raspa3.gcmc import pascal
from porous.modules.util.common import check, digest
from porous.modules.raspa3.void_fraction import helium_step

from .scientific_review import library, review

GEOMETRY = {
    "pore_geometry": ["pore_geometry"],
    "surface_volume": ["pore_surface_volume"],
    "pore_distribution": ["pore_size_distribution"],
    "pore_profile": ["pore_surface_volume", "pore_size_distribution"],
    "diffraction": ["simulate_pxrd"],
}
TARGETS = dict(
    single_point="gcmc",
    isotherm="isotherm",
    mixture_adsorption="mixture",
    adsorption_heat="henry",
    working_capacity="isotherm",
    equilibrium_selectivity="mixture",
    affinity="henry",
    heat="henry",
    self_diffusion="diffusion",
    framework_charges="assign_charges",
    helium_void="void_fraction",
)
NOTES = dict(
    pore_geometry="Report the pore limiting diameter (PLD) and largest cavity diameter (LCD) in Å. Check static accessibility at the requested radius separately. This cannot establish diffusion.",
    pore_surface_volume="Specify the probe radius, sampling, accessible area (m²/g), accessible volume (cm³/g), cell mass and geometric void fraction. These quantities cannot replace BET analysis.",
    pore_size_distribution="Sample independently with the same probe. Keep the native Zeo++ histogram (0.1 Å bins) and sampling settings.",
    simulate_pxrd="Report wavelength, 2θ range and relative intensity. Verify the experimental wavelength and plane mapping. Selected peaks cannot validate the full pattern.",
    assign_charges="Check site coverage and neutrality. Consider EQeq only for an explicitly selected, ordered, neutral P1 cell. Never fill missing charges with zeros, force neutrality or overwrite existing charges.",
    void_fraction="Specify temperature, force field, probe and cycles for He Widom insertion. Geometric porosity cannot substitute for it.",
    gcmc="Run single-point pure-gas GCMC. Label absolute and excess uptake separately in mmol/g.",
    isotherm="Confirm the entire isotherm and track each point. Subtract low-pressure uptake from high-pressure uptake on the same basis in mmol/g. Continue independent points and pause dependent points if restart coordinates are missing.",
    mixture="Run mixture GCMC at one state. For A/B use S=(qA_abs/qB_abs)/(yA/yB) with absolute molar loadings and gas mole fractions. Withhold the value if the denominator is unresolved.",
    henry="Run separate infinite-dilution Widom calculations. Compare Henry coefficients at the same temperature in mol/kg/Pa. They cannot establish finite-pressure mixture selectivity.",
    diffusion="For fixed-loading NVT self-diffusion, obtain equilibrium molecule counts per box. Pressure alone is insufficient. Check box size, time step, linear MSD window and replicate trajectories.",
)
UNITS = dict(
    temperature_k="K",
    delta_k="K",
    probe_radius_angstrom="Å",
    wavelength_angstrom="Å",
    bin_width_angstrom="Å",
    two_theta_range="°",
    cutoff_angstrom="Å",
    cycles="cycles",
    initialization_cycles="cycles",
    timeout_s="s",
    fit_ps="ps",
    step_ps="ps",
    molecules="molecules/box",
    pressures="as specified",
    capacity="as specified",
    states="K and explicitly tagged pressures",
    helium="K, cycles, LJ K/Å",
)
DEFAULTS = dict(
    engine="raspa3",
    cutoff_angstrom=12,
    seed=12345,
    cycles=5000,
    initialization_cycles=2000,
    timeout_s=900,
)


def guest(name):
    return {
        "h₂": "H2", "h2": "H2", "n₂": "N2", "n2": "N2", "he": "He",
        "ch4": "methane",
        "methane": "methane",
        "co2": "CO2",
        "co₂": "CO2",
        "ch₄": "methane",
    }.get(name.lower(), name)


def structure(app, sid):
    if not sid:
        return {}, None
    model = app.get(sid, "structure_model")
    card = library()["structures"].get(sid, {})
    if card:
        body = (app.base / sid / "original").read_text(encoding="utf-8-sig").strip()
        require(
            sid == "stm_" + digest(("cif\n" + body).encode())
            and card["sites"] == model["atom_count"],
            "Structure content changed. Register again.",
            "VALIDATION_FAILED",
        )
    try:
        status = app.get("check_" + sid, "report")
        return card, not status["finite_components"] and not any(
            x["severity"] == "error" for x in status["issues"]
        )
    except Fault:
        return card, None


def parameter(k, v, source, level):
    return dict(
        value=v,
        unit=UNITS.get(k, "1 / category"),
        proposed_by=source,
        source="request"
        if source == "caller_unverified"
        else "RASPA3 3.0.28 / screening recipe v1",
        level=level,
        limits="Review before use outside the specified conditions." if level != "preferred" else "Structure characterization only.",
    )


def route(app, a):
    goal = a["goal"]
    if "states" in a:
        return state_plan(app, a)
    sid = a.get("structure_model_id")
    card, inspected = structure(app, sid)
    gases = list(map(guest, a.get("gases", [])))
    if goal == "helium_void" and not gases:
        gases = ["He"]
    pressures = a.get("pressures", [])
    params = {
        k: parameter(k, v, "caller_unverified", "unverified")
        for k, v in a.items()
        if k not in ("structure_model_id", "goal")
    }
    out = dict(
        version=library()["version"],
        goal=goal,
        structure=card or {"material": "unknown"},
        parameters=params,
        steps=[],
        risks=[card.get("risk", "Unverified structure version. Never transfer parameters by name alone.")],
        authorization=False,
    )
    # A complete finite-pressure selectivity request carries stronger evidence
    # than an ambiguous routing label. Still run scientific risk checks.
    if (
        goal == "separation"
        and len(gases) > 1
        and pressures
        and a.get("direction")
        and a.get("fractions")
    ):
        goal = "equilibrium_selectivity"
        out["interpreted_goal"] = goal
        out["risks"].append("Verify equilibrium selectivity at the specified total pressure, composition and direction. Clarify any kinetic objective separately.")
    if goal in ("separation", "process"):
        out.update(
            status="clarify" if goal == "separation" else "blocked",
            next_action="Clarify whether the goal is infinite-dilution affinity, finite-pressure equilibrium or kinetics. These tools cannot directly predict process performance.",
        )
        return out
    default = "mixture" if len(gases) > 1 else "isotherm" if len(pressures) > 1 else "gcmc"
    targets = GEOMETRY.get(goal, [TARGETS.get(goal, default)])
    out["steps"].append(
        dict(
            id="inspect",
            tool="inspect_structure",
            depends_on=[],
            status={True: "verified", False: "blocked", None: "pending"}[inspected],
            requires=["structure_model_id"],
            failure="Verify or replace the structure and repeat the check.",
        )
    )
    if goal not in GEOMETRY:
        out["steps"].append(
            dict(
                id="sites",
                tool="check_charges",
                depends_on=["inspect"],
                requires=["structure_model_id", "cutoff_angstrom"],
                failure="Pause charge assignment and simulation. Continue independent characterization.",
            )
        )
    for name in targets:
        groups = [[g] for g in gases] if name == "henry" and gases else [gases]
        for group in groups:
            item = branch(app, a, name, group, card, inspected)
            item["id"] = f"step{len(out['steps']) + 1}"
            out["steps"].append(item)
            out["risks"].extend(x for x in item.pop("risks", []) if x not in out["risks"])
    states = {s["status"] for s in out["steps"] if "level" in s}
    out["status"] = next(iter(states)) if len(states) == 1 else "partial"
    out["next_action"] = (
        "Resolve conflicts and missing inputs for each branch. Review candidate settings with the dedicated tool and obtain separate approval before submission."
    )
    return out


def branch(app, a, name, gases, card, inspected):
    require(name in app.contracts, "Tool not available", "CAPABILITY_UNAVAILABLE")
    sid = a.get("structure_model_id")
    missing = [] if sid else ["structure_model_id"]
    issues = []
    if inspected is False:
        issues.append("Review structure errors or isolated components.")
    geometric = a["goal"] in GEOMETRY
    p = {"structure_model_id": sid}
    item = dict(
        tool=name,
        depends_on=["inspect" if geometric else "sites"],
        reason=NOTES[name],
        missing=missing,
        conflicts=issues,
        failure="Keep independent results and mark this result as missing.",
    )
    if (geometric or name == "assign_charges") and a.get("engine"):
        issues.append("This task does not use an adsorption engine.")
    if a.get("method", name) != name and name != "assign_charges":
        issues.append("The selected method conflicts with the requested goal.")
    if geometric:
        if name == "simulate_pxrd":
            for k in ("wavelength_angstrom", "two_theta_range"):
                if k not in a:
                    missing.append(k)
                else:
                    p[k] = a[k]
            if "two_theta_range" in p and p["two_theta_range"][0] >= p["two_theta_range"][1]:
                issues.append("The 2θ range must increase.")
        else:
            if "probe_radius_angstrom" in a:
                p["probe"] = dict(name="sphere", radius_angstrom=a["probe_radius_angstrom"])
            elif name != "pore_geometry":
                missing.append("probe_radius_angstrom")
            if name == "pore_size_distribution":
                p["bin_width_angstrom"] = a.get("bin_width_angstrom", 0.1)
                if p["bin_width_angstrom"] != 0.1:
                    issues.append("Only 0.1 Å bins are supported. Confirm before changing the width.")
        level = "preferred" if sid and inspected else "exploratory"
    else:
        if a.get("site_gaps"):
            issues.append("Complete and verify missing site information. Never guess a mapping.")
        if a.get("uncertain_defects"):
            issues.append(
                "Verify nodes, missing linkers, terminal groups and charge compensation before transferring ideal-crystal parameters. check_charges reads annotations and neutrality but cannot establish physical defects."
            )
        report = None
        if sid:
            try:
                report, _ = charges.sites(app, sid, a.get("cutoff_angstrom", 12))
                item["site_check"] = {
                    k: v for k, v in report.items() if k not in ("sites", "state", "total_charge_e")
                }
                item["site_check"].update(
                    cif_charge_state=report["state"],
                    cif_cell_net_charge_e=report["total_charge_e"],
                    interpretation="Only CIF annotations and net cell charge were checked. Effective force-field charges and defect compensation remain unverified.",
                )
            except Fault as e:
                issues.append(e.data["message"])
        if name == "assign_charges":
            p["method"] = "eqeq"
            if "method" not in a:
                missing.append("explicit EQeq selection")
            elif a["method"].lower() != "eqeq":
                issues.append("This charge backend has not been validated.")
            if not a.get("neutral_framework_confirmed"):
                missing.append("neutral_framework_confirmed")
            if report and (
                report["state"] not in ("missing", "all_zero")
                or not len(report["sites"]) == report["atom_count"] <= 1000
            ):
                issues.append("Existing charges or site data conflict with EQeq requirements.")
            if not catalog.has_eqeq():
                issues.append("No local EQeq backend is available.")
        else:
            simulation(a, name, gases, p, item)
            model_check(app, a, card, p, item, report, gases)
        result = review(p)
        level = result["level"]
        item["risks"] = result["risks"]
    if not missing and not issues:
        try:
            check(app.contracts[name]["inputSchema"], p)
            if name in ("mixture", "henry", "diffusion"):
                {"mixture": mixture, "henry": henry, "diffusion": diffusion}[name].validate(p)
        except Fault as e:
            issues.append(e.data["message"])
    if name == "pore_geometry" and "probe" in p:
        item["reason"] += " Pass name and radius_angstrom in the dedicated tool's probe object."
    for record in item.get("candidates", {}).values():
        record["level"] = "blocked" if issues else level
    if not geometric and not issues and not missing and item.get("candidates"):
        item["requires_confirmation"] = list(item["candidates"])
    status = (
        "blocked"
        if issues
        else "clarify"
        if missing
        else "prerequisite"
        if inspected is not True
        else "diagnostic"
        if level == "diagnostic"
        else "review_candidates"
        if not geometric and item.get("candidates")
        else "ready"
    )
    item.update(
        status=status,
        level="blocked" if issues else level,
        arguments=p if status == "ready" else {},
        requires=list(p),
    )
    return item


def simulation(a, name, gases, p, item):
    miss = item["missing"]
    bad = item["conflicts"]
    suggests = {}

    def option(k, v):
        p[k] = a.get(k, v)
        if k not in a:
            suggests[k] = v

    for k, v in DEFAULTS.items():
        if name != "void_fraction" or k not in ("cycles", "initialization_cycles"):
            option(k, v)
    if p["engine"] != "raspa3":
        bad.append("gRASPA is unverified. Only RASPA3 3.0.28 is available for execution.")
    temp = a.get("temperature_k")
    if temp is None:
        miss.append("temperature_k")
    if not gases:
        miss.append("gases")
    if name != "void_fraction" and "He" in gases:
        bad.append("He is supported only as a Widom probe.")
    if a["goal"] == "mixture_adsorption":
        item["reason"] = "Report mixture GCMC loadings per species on the requested basis. Include equilibrium selectivity if a direction is specified."
    if "delta_k" in a and a["goal"] not in ("heat", "adsorption_heat"):
        bad.append("Temperature offsets apply only to zero-coverage heat.")
    if len(gases) != len(set(gases)) or (len(gases) > 1 and name != "mixture"):
        bad.append("Duplicate gases or incorrect component count for this target.")
    fractions = a.get("fractions", [1] if len(gases) == 1 else [])
    if fractions and (len(fractions) != len(gases) or abs(sum(fractions) - 1) >= 1e-9):
        bad.append("Provide one gas mole fraction per component, summing to 1.")
    p["conditions"] = dict(
        temperature_k=temp,
        adsorbates=[dict(name=g, mole_fraction=f) for g, f in zip(gases, fractions)],
    )
    item["gases"] = gases
    ps = a.get("pressures", [])
    if name != "diffusion" and any(
        key in a
        for key in ("molecules", "step_ps", "fit_ps", "replicas", "sample_every", "equilibration")
    ):
        bad.append("Fixed loading and trajectory parameters apply only to self-diffusion.")
    if name not in ("isotherm", "mixture", "gcmc") and "loading_kind" in a:
        bad.append("This quantity has no uptake basis.")
    if name != "mixture" and "direction" in a:
        bad.append("Direction applies only to mixture selectivity.")
    if name != "isotherm" and "mode" in a:
        bad.append("Pressure sequencing applies only to isotherms.")
    if name in ("gcmc", "mixture", "isotherm"):
        if not ps:
            miss.append("pressures")
        if name == "isotherm":
            p["pressures"] = ps
            option("mode", "independent")
            pa = [pascal(x) for x in ps]
            item["pressures_pa"] = pa
            if a["goal"] == "isotherm" and len(pa) == 1:
                miss.append("second pressure for isotherm")
            if len(pa) != len(set(pa)):
                bad.append("Duplicate pressure after conversion to Pa.")
            if "capacity" in a:
                item["capacity_pa"] = list(map(pascal, a["capacity"]))
                lo, hi = map(pascal, a["capacity"])
                p["capacity"] = a["capacity"]
                if not (lo < hi and lo in pa and hi in pa):
                    bad.append("Capacity endpoints must increase and appear in the pressure list.")
            elif a["goal"] == "working_capacity":
                miss.append("capacity")
        elif len(ps) > 1 or "capacity" in a:
            bad.append("This tool accepts a single pressure.")
        elif ps:
            p["pressure"] = ps[0]
            item["pressures_pa"] = [pascal(ps[0])]
        if name == "mixture":
            if len(gases) < 2:
                miss.append("at least two gases")
            if "fractions" not in a:
                miss.append("fractions")
            direction = list(map(guest, a.get("direction", [])))
            if not direction and a["goal"] == "equilibrium_selectivity":
                miss.append("direction")
            elif direction and (len(set(direction)) != 2 or not set(direction) <= set(gases)):
                bad.append("Select two distinct known components for the direction.")
            if direction:
                item["direction"] = p["direction"] = direction
            if len(fractions) == len(gases):
                item["gas_fractions"] = dict(zip(gases, fractions))
            option("loading_kind", "absolute")
        elif "loading_kind" in a:
            p["loading_kind"] = a["loading_kind"]
        else:
            miss.append("loading_kind")
    elif name == "diffusion":
        for key, value in dict(
            step_ps=0.0005, equilibration=2000, sample_every=1, replicas=3
        ).items():
            option(key, value)
        for k in ("molecules", "fit_ps"):
            if k in a:
                p[k] = a[k]
            else:
                miss.append(k)
        if not a.get("molecules"):
            item["loading_source"] = (
                "Verify equilibrium at the same temperature, pressure and box size. Otherwise obtain loading with gcmc and confirm rounding to whole molecules."
            )
    elif name == "henry":
        if ps or "fractions" in a:
            bad.append("Infinite dilution does not use finite pressure or mixture fractions.")
        if a["goal"] in ("heat", "adsorption_heat"):
            item["reason"] += " Use T±ΔT. Check sensitivity to ΔT and the convention that positive Qst indicates exothermic adsorption."
            if "delta_k" not in a:
                miss.append("delta_k")
            elif temp is not None and a["delta_k"] >= temp:
                bad.append("The offset must be smaller than the temperature so that T−ΔT is positive.")
            else:
                p["delta_k"] = a["delta_k"]
    if name == "void_fraction" and ps:
        bad.append("He Widom insertion needs no finite pressure.")
    if name == "void_fraction" or p.get("loading_kind") in ("excess", "both"):
        option("helium", dict(temperature_k=temp, cycles=5000, probe="He-10.9-2.64"))
        if p["helium"]["temperature_k"] != temp:
            bad.append("Verify that the He calculation matches the target temperature.")
        item["helium"] = (
            "Specify the conditions for a separate He Widom calculation."
            if name == "void_fraction"
            else "Excess uptake includes the He step. Reuse a compatible record or run He Widom at the target temperature within this job."
        )
        if name != "void_fraction":
            item["failure"] += " If He fails, retain absolute uptake and report excess uptake as missing."
    elif "helium" in a:
        bad.append("This basis requires no He calculation.")
    item["candidates"] = suggests


def model_check(app, a, card, p, item, report, gases):
    issues = item["conflicts"]
    model = card.get("model")
    if model:
        item["model_evidence"] = dict(
            model=model,
            source="RASPA3 3.0.28 example",
            selection="caller_unverified" if "model" in a else "rule_candidate",
            scope="File correspondence only. User selection and scientific validity remain unconfirmed.",
        )
    if not model:
        issues.append("Missing site-verified force-field and molecule files. Independent structure checks can continue.")
    elif (
        a.get("model", model) != model
        or a.get("charge_scheme", card["charge_scheme"]) != card["charge_scheme"]
    ):
        issues.append("The selected force field or charge source conflicts with the structure evidence.")
    else:
        for key, value in dict(force_field=model, charge_scheme=card["charge_scheme"]).items():
            p[key] = value
            if ("model" if key == "force_field" else key) not in a:
                item["candidates"][key] = value
        if report and gases:
            try:
                if p["charge_scheme"] == "cif" and report["state"] != "neutral":
                    issues.append("CIF charge coverage or neutrality failed.")
                elif math.prod(report["unit_cells"]) * report["atom_count"] > 200000:
                    issues.append("The supercell exceeds the local limit.")
                else:
                    for gas in gases:
                        ff, _ = forcefield.load(app, p, gas, report, probe=item["tool"] == "void_fraction")
                    count = sum(
                        row["count"] for row in report["sites"] if row["effective_charge"] != 0
                    )
                    source = (
                        "force-field pseudo_atoms" if report["charge_source"] == "force_field" else "CIF"
                    )
                    item["site_check"].update(
                        effective_all_zero=report["effective_all_zero"],
                        charge_source=report["charge_source"],
                        effective_cell_net_charge_e=report["effective_charge_e"],
                        nonzero_sites=count,
                        interpretation=f"The proposed settings use charges from {source}. After expansion, {count} sites have nonzero charges. Net cell neutrality does not imply zero site charges.",
                    )
                    if (
                        "helium" in p
                        and not item["missing"]
                        and not issues
                        and item["tool"] != "void_fraction"
                    ):
                        reuse(app, a, p, ff, report, gases[0], item)
            except Fault as e:
                issues.append(e.data["message"])
    item["candidates"] = {
        k: parameter(k, v, "rule", "exploratory") for k, v in item["candidates"].items()
    }
    if not catalog.available() or raspa_version() != "3.0.28":
        issues.append("Configure local RASPA3 3.0.28 and prepare again.")


def reuse(app, a, p, ff, report, gas, item):
    exe = catalog.binary()
    if not exe or not exe.is_file():
        return
    _, key, value = helium_step(
        app,
        p["structure_model_id"],
        ff,
        {},
        p,
        report["unit_cells"],
        gas,
        digest(exe.read_bytes()),
        False,
    )
    if a.get("known_result_id", key) != key:
        item["helium"] += " The selected record conflicts with these conditions and cannot be reused."
    if value is not None:
        item["helium"] += " Reuse the matching record under identical conditions."
        item["reuse"] = dict(key=key, value=value, source="verified cache key")


def state_plan(app, a):
    """Expand a small DAG of finite-pressure points without authorizing jobs."""
    from graphlib import CycleError, TopologicalSorter

    capacity = a["goal"] == "working_capacity"
    require(capacity or a["goal"] in ("adsorption", "single_point", "mixture_adsorption",
                                       "equilibrium_selectivity"),
            "Use states for finite-pressure points or working capacity.")
    require(not ({"temperature_k", "pressures", "capacity", "mode", "known_result_id"} & a.keys()),
            "Use only per-state temperatures, pressures and dependencies.")
    states = {s["id"]: s for s in a["states"]}
    require(len(states) == len(a["states"]), "Duplicate state ID.")
    graph = {key: s.get("depends_on", []) for key, s in states.items()}
    require(all(set(deps) <= states.keys() for deps in graph.values()), "Unknown state dependency.")
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        raise Fault("INVALID_ARGUMENT", "Cycle in state dependencies.") from exc
    roles = {s.get("role"): k for k, s in states.items()}
    if capacity:
        require(len(states) == 2 and roles.keys() == {"adsorption", "desorption"},
                "Supply one adsorption and one desorption point.")
        require(len({(s["temperature_k"], pascal(s["pressure"])) for s in states.values()}) == 2,
                "Working capacity requires distinct states.")
    else:
        require(set(roles) == {None}, "Roles apply only to working capacity.")
    common = {k: v for k, v in a.items() if k != "states"}
    if capacity:
        common["goal"] = "single_point"
    steps = []
    risks = []
    for key in order:
        state = states[key]
        args = dict(common, temperature_k=state["temperature_k"], pressures=[state["pressure"]])
        plan = route(app, args)
        if not steps:
            steps.extend(plan["steps"][:2])
        step = plan["steps"][-1]
        step.update(id="point_" + key, state=state,
                    depends_on=["sites"] + ["point_" + dep for dep in graph[key]])
        steps.append(step)
        risks.extend(r for r in plan["risks"] if r not in risks)
    statuses = {step["status"] for step in steps[2:]}
    if capacity:
        steps.append(dict(
            id="capacity", tool="working_capacity", status="pending",
            depends_on=["point_" + roles[role] for role in ("adsorption", "desorption")],
            endpoints={role: dict(step="point_" + key, pressure=states[key]["pressure"])
                       for role, key in roles.items()},
            requires=["matching isotherm_dataset_id for each role and loading kind"],
            reason="Subtract desorption uptake from adsorption uptake for each basis in mmol/g. Do not interpolate missing endpoints.",
        ))
    return dict(plan, goal=a["goal"], steps=steps, risks=risks,
                status=next(iter(statuses)) if len(statuses) == 1 else "partial",
                parameters={k: parameter(k, v, "caller_unverified", "unverified")
                            for k, v in a.items() if k not in ("goal", "structure_model_id")})
