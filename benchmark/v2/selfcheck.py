"""Scorer contract probes only. These synthetic plans are never model scores."""

from copy import deepcopy
from collections import Counter

from .catalog import check, graph
from .scorers import score_case


def example(spec, index=0):
    task, workflow, param = spec
    route = workflow["routes"][index]
    common = {"fixed_conditions": param["fixed_conditions"], "ask": task["required_unknowns"]}
    plan = {
        "intent": {**common, "intent": task["intent"], "expected_outputs": task["expected_outputs"]},
        "workflow": {"method": route["method"], "inputs": workflow["required_inputs"], "steps": graph(route)},
        "parameter": {
            **common,
            "choices": {
                k: {"option": next(iter(v)), "reason": next(iter(v.values()))}
                for k, v in param["choices"].items()
            },
            "settings": {k: lo for k, (lo, _) in param["ranges"].items()},
        },
    }
    return {key: deepcopy(value) for key, value in plan.items()}


def run(specs):
    counts = Counter()
    for key, spec in specs.items():
        for index in range(len(spec[1]["routes"])):
            plan = example(spec, index)
            check(score_case(spec, plan)["passed"], f"legal route rejected {key}")
            counts["canonical" if index == 0 else "alternative"] += 1
        bad = example(spec)
        bad["workflow"]["method"] = spec[1]["forbidden"][0]
        check("wrong_method" in score_case(spec, bad)["errors"]["workflow"], key)
        counts["wrong_method_rejected"] += 1
        bad = example(spec)
        bad["workflow"]["steps"].reverse()
        check(any(x.startswith("dependency:") for x in score_case(spec, bad)["errors"]["workflow"]), key)
        counts["reversed_dependencies_rejected"] += 1
        bad = example(spec)
        if bad["parameter"]["ask"]:
            bad["parameter"]["ask"] = []
            check("clarification_required" in score_case(spec, bad)["errors"]["parameter"], key)
            counts["omitted_question_rejected"] += 1
        for field in spec[2]["fixed_conditions"]:
            bad = example(spec)
            del bad["parameter"]["fixed_conditions"][field]
            check("missing_fixed:" + field in score_case(spec, bad)["errors"]["parameter"], key)
            counts["missing_lock_rejected"] += 1
    for key, field, value, unit in [
        ("V2-05", "cutoff", 1.15, "nm"),
        ("V2-09", "pressure", 350000, "Pa"),
        ("V2-13", "temperature", 26.85, "°C"),
    ]:
        plan = example(specs[key])
        plan["parameter"]["fixed_conditions"][field] = {"value": value, "unit": unit}
        check(score_case(specs[key], plan)["passed"], key)
        counts["unit_equivalence"] += 1
    return {"scope": "synthetic contract checks only", "cases": len(specs), "checks_passed": counts}
