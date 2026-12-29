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
    pore_geometry="PLD 为孔限制直径，LCD 为最大空腔直径，单位 Å，指定半径另查静态可达通道，不推断扩散。",
    pore_surface_volume="指定探针半径，报告采样、可达面积 m²/g 与可达体积 cm³/g、晶胞质量及几何空隙，不能代替 BET。",
    pore_size_distribution="同探针独立采样，Zeo++ 原生分箱 0.1 Å，保留直方图和采样条件。",
    simulate_pxrd="注明波长、2θ 角区间、相对强度。核实实验波长和晶胞晶面映射，特征峰初筛不足以验证全谱。",
    assign_charges="核查位点覆盖和中性。仅明确选择的有序、中性 P1 可考虑 EQeq，禁止填零、强制中和或覆盖现有电荷。",
    void_fraction="He Widom，明确温度、力场、探针和周期。几何空隙不能代替。",
    gcmc="纯气单点 GCMC，分别标明绝对或过量 mmol/g。",
    isotherm="等温线整条确认，逐点记录状态。容量按同口径高压减低压，单位 mmol/g。独立点继续，顺序点缺前态坐标则暂停依赖点。",
    mixture="单点混合 GCMC。按指定 A/B 方向，S=(qA_abs/qB_abs)/(yA/yB)，使用绝对摩尔量及气相摩尔分数。分母未分辨则不报数值。",
    henry="每种气体独立做无限稀释 Widom，按同温、同单位 mol/kg/Pa 比较 Henry 系数。不能替代有限压力混合选择性。",
    diffusion="固定装载 NVT 自扩散，压力不能代替每盒分子数。先取得可信平衡装载，核对盒子大小、时间步、MSD 线性拟合窗口及重复轨迹。",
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
        limits="仅当前条件，需复核" if level != "preferred" else "仅结构表征",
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
        risks=[card.get("risk", "结构版本未核实，禁止按名称套用参数。")],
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
        out["risks"].append("按给定总压、组成及方向核查混合平衡选择性，若研究动力学须另行澄清。")
    if goal in ("separation", "process"):
        out.update(
            status="clarify" if goal == "separation" else "blocked",
            next_action="先区分无限稀释亲和力、有限压力混合平衡和动力学。当前工具不能直接预测工艺表现。",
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
            failure="核实结构或更换版本后重查",
        )
    )
    if goal not in GEOMETRY:
        out["steps"].append(
            dict(
                id="sites",
                tool="check_charges",
                depends_on=["inspect"],
                requires=["structure_model_id", "cutoff_angstrom"],
                failure="暂停电荷与模拟，独立结构表征可继续",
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
        "先处理各分支的冲突和缺项。候选仅供评估，确认实际参数后由专用工具重新校验，作业另行授权。"
    )
    return out


def branch(app, a, name, gases, card, inspected):
    require(name in app.contracts, "Tool not available", "CAPABILITY_UNAVAILABLE")
    sid = a.get("structure_model_id")
    missing = [] if sid else ["structure_model_id"]
    issues = []
    if inspected is False:
        issues.append("结构检查存在错误或孤立组分，需审查。")
    geometric = a["goal"] in GEOMETRY
    p = {"structure_model_id": sid}
    item = dict(
        tool=name,
        depends_on=["inspect" if geometric else "sites"],
        reason=NOTES[name],
        missing=missing,
        conflicts=issues,
        failure="保留其他独立分支，当前结果标记缺失。",
    )
    if (geometric or name == "assign_charges") and a.get("engine"):
        issues.append("此任务不使用吸附计算引擎。")
    if a.get("method", name) != name and name != "assign_charges":
        issues.append("指定方法与目标不一致。")
    if geometric:
        if name == "simulate_pxrd":
            for k in ("wavelength_angstrom", "two_theta_range"):
                if k not in a:
                    missing.append(k)
                else:
                    p[k] = a[k]
            if "two_theta_range" in p and p["two_theta_range"][0] >= p["two_theta_range"][1]:
                issues.append("2θ 区间应递增。")
        else:
            if "probe_radius_angstrom" in a:
                p["probe"] = dict(name="sphere", radius_angstrom=a["probe_radius_angstrom"])
            elif name != "pore_geometry":
                missing.append("probe_radius_angstrom")
            if name == "pore_size_distribution":
                p["bin_width_angstrom"] = a.get("bin_width_angstrom", 0.1)
                if p["bin_width_angstrom"] != 0.1:
                    issues.append("仅支持 0.1 Å，须确认后修改。")
        level = "preferred" if sid and inspected else "exploratory"
    else:
        if a.get("site_gaps"):
            issues.append("缺少位点信息，先补齐并逐一核对，禁止猜测映射。")
        if a.get("uncertain_defects"):
            issues.append(
                "先独立核实节点、缺失配体、端基及电荷补偿，禁止直接迁移理想参数。check_charges 只能检查文件标注和中性，不能确定真实缺陷。"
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
                    interpretation="这里只核对 CIF 标注及晶胞净电荷。尚未确认有效力场电荷或真实的缺陷补偿。",
                )
            except Fault as e:
                issues.append(e.data["message"])
        if name == "assign_charges":
            p["method"] = "eqeq"
            if "method" not in a:
                missing.append("explicit EQeq selection")
            elif a["method"].lower() != "eqeq":
                issues.append("该赋值后端尚未验证。")
            if not a.get("neutral_framework_confirmed"):
                missing.append("neutral_framework_confirmed")
            if report and (
                report["state"] not in ("missing", "all_zero")
                or not len(report["sites"]) == report["atom_count"] <= 1000
            ):
                issues.append("现有电荷或位点与 EQeq 条件不符。")
            if not catalog.has_eqeq():
                issues.append("本地缺少可用 EQeq 后端。")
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
        item["reason"] += " 专用工具以 probe 对象传入 name 和 radius_angstrom。"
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
        bad.append("gRASPA 尚未验证，当前执行端仅 RASPA3 3.0.28。")
    temp = a.get("temperature_k")
    if temp is None:
        miss.append("temperature_k")
    if not gases:
        miss.append("gases")
    if name != "void_fraction" and "He" in gases:
        bad.append("He 仅作为 Widom 探针。")
    if a["goal"] == "mixture_adsorption":
        item["reason"] = "混合气 GCMC，逐组分报告指定口径吸附量。指定方向时另报平衡选择性。"
    if "delta_k" in a and a["goal"] not in ("heat", "adsorption_heat"):
        bad.append("温差仅用于零覆盖吸附热。")
    if len(gases) != len(set(gases)) or (len(gases) > 1 and name != "mixture"):
        bad.append("气体重复或与目标组分数不符。")
    fractions = a.get("fractions", [1] if len(gases) == 1 else [])
    if fractions and (len(fractions) != len(gases) or abs(sum(fractions) - 1) >= 1e-9):
        bad.append("气相摩尔分数必须逐一对应且总和为 1。")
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
        bad.append("固定装载和轨迹设置仅适用于自扩散。")
    if name not in ("isotherm", "mixture", "gcmc") and "loading_kind" in a:
        bad.append("本物理量不使用吸附量口径。")
    if name != "mixture" and "direction" in a:
        bad.append("方向仅适用于混合选择性。")
    if name != "isotherm" and "mode" in a:
        bad.append("压力点模式只适用于等温线。")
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
                bad.append("换算 Pa 后压力重复。")
            if "capacity" in a:
                item["capacity_pa"] = list(map(pascal, a["capacity"]))
                lo, hi = map(pascal, a["capacity"])
                p["capacity"] = a["capacity"]
                if not (lo < hi and lo in pa and hi in pa):
                    bad.append("工作容量端点应递增且存在于压力列表。")
            elif a["goal"] == "working_capacity":
                miss.append("capacity")
        elif len(ps) > 1 or "capacity" in a:
            bad.append("此工具仅支持一个压力点。")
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
                bad.append("方向须由两个已知的不同组分组成。")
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
                "核对同温压和同盒子的平衡记录，否则先用 gcmc 获得装载并确认整数化。"
            )
    elif name == "henry":
        if ps or "fractions" in a:
            bad.append("无限稀释不使用有限压力或混合气组成。")
        if a["goal"] in ("heat", "adsorption_heat"):
            item["reason"] += " 温差采用 T±ΔT，核对 Qst 正值放热约定及温差敏感性。"
            if "delta_k" not in a:
                miss.append("delta_k")
            elif temp is not None and a["delta_k"] >= temp:
                bad.append("温差必须小于目标温度，确保 T−ΔT 为正。")
            else:
                p["delta_k"] = a["delta_k"]
    if name == "void_fraction" and ps:
        bad.append("He Widom 不需要有限压力。")
    if name == "void_fraction" or p.get("loading_kind") in ("excess", "both"):
        option("helium", dict(temperature_k=temp, cycles=5000, probe="He-10.9-2.64"))
        if p["helium"]["temperature_k"] != temp:
            bad.append("本推荐策略要求 He 与目标温度一致，需重新核查。")
        item["helium"] = (
            "独立 He Widom 任务，明确指定计算条件。"
            if name == "void_fraction"
            else "过量吸附的前置步骤内置于当前作业。相容缓存命中则复用，未命中时自动进行同温 He Widom，无需另建作业。"
        )
        if name != "void_fraction":
            item["failure"] += " He 失败保留可用绝对量，过量标为缺失。"
    elif "helium" in a:
        bad.append("当前口径不需要 He。")
    item["candidates"] = suggests


def model_check(app, a, card, p, item, report, gases):
    issues = item["conflicts"]
    model = card.get("model")
    if model:
        item["model_evidence"] = dict(
            model=model,
            source="RASPA3 3.0.28 example",
            selection="caller_unverified" if "model" in a else "rule_candidate",
            scope="仅证明文件对应，不能认定用户已选或科学验证通过。",
        )
    if not model:
        issues.append("缺少逐位点验证的配套力场和分子文件。可先做独立结构检查。")
    elif (
        a.get("model", model) != model
        or a.get("charge_scheme", card["charge_scheme"]) != card["charge_scheme"]
    ):
        issues.append("所选力场或电荷来源与结构依据冲突。")
    else:
        for key, value in dict(force_field=model, charge_scheme=card["charge_scheme"]).items():
            p[key] = value
            if ("model" if key == "force_field" else key) not in a:
                item["candidates"][key] = value
        if report and gases:
            try:
                if p["charge_scheme"] == "cif" and report["state"] != "neutral":
                    issues.append("CIF 电荷覆盖或中性检查失败。")
                elif math.prod(report["unit_cells"]) * report["atom_count"] > 200000:
                    issues.append("超胞超过本地上限。")
                else:
                    for gas in gases:
                        ff, _ = forcefield.load(app, p, gas, report, probe=item["tool"] == "void_fraction")
                    count = sum(
                        row["count"] for row in report["sites"] if row["effective_charge"] != 0
                    )
                    source = (
                        "力场 pseudo_atoms" if report["charge_source"] == "force_field" else "CIF"
                    )
                    item["site_check"].update(
                        effective_all_zero=report["effective_all_zero"],
                        charge_source=report["charge_source"],
                        effective_cell_net_charge_e=report["effective_charge_e"],
                        nonzero_sites=count,
                        interpretation=f"候选方案实际电荷取自{source}，展开后 {count} 个位点带非零电荷。晶胞净电荷为零仅表示电中性，不能推断各位点电荷为零。",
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
        issues.append("本地 RASPA3 执行端不可用，需配置 3.0.28 后重新准备。")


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
        item["helium"] += " 指定记录与当前条件不匹配，拒绝复用该记录。"
    if value is not None:
        item["helium"] += " 存在相容记录，按相同条件复用。"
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
            reason="吸附端减脱附端，分口径计算 mmol/g。端点缺失时不插值。",
        ))
    return dict(plan, goal=a["goal"], steps=steps, risks=risks,
                status=next(iter(statuses)) if len(statuses) == 1 else "partial",
                parameters={k: parameter(k, v, "caller_unverified", "unverified")
                            for k, v in a.items() if k not in ("goal", "structure_model_id")})
