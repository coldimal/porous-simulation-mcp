"""Offline joins and scientific invariants for the planning dataset."""

import json
import math
from graphlib import TopologicalSorter
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "datasets/v2"

# An explicitly missing field is part of the task, never a default.
REQUIRED = {
    "geometry": "probe_radius",
    "pure": "temperature pressure pressure_basis uptake_basis",
    "mixture": "temperature pressure pressure_basis uptake_basis fractions",
    "henry": "temperature",
    "capacity": "temperature low_pressure high_pressure pressure_basis uptake_basis",
    "diffusion": "temperature loading dimensions",
}
COMPONENTS = dict(geometry=0, pure=1, mixture=2, henry=2, capacity=1, diffusion=1)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, f"duplicate key {key}")
        result[key] = value
    return result


def parse(text):
    return json.loads(text, object_pairs_hook=unique_object, parse_constant=reject)


def reject(value):
    raise ValueError(f"nonfinite number {value}")


def load_rows(path, key="task_id", schema=None):
    validator = None
    if schema:
        definition = parse((path.parent / "schema" / (schema + ".json")).read_text("utf8"))
        Draft202012Validator.check_schema(definition)
        validator = Draft202012Validator(definition)
    rows = {}
    for line, raw in enumerate(path.read_text("utf8").splitlines(), 1):
        row = parse(raw)
        if validator:
            validator.validate(row)
        check(isinstance(row, dict) and isinstance(row.get(key), str), f"{path}:{line} missing {key}")
        check(row[key] not in rows, f"{path}:{line} duplicate {key}")
        rows[row[key]] = row
    return rows


def graph(route):
    sorter = TopologicalSorter()
    for before, after in route["dependencies"]:
        sorter.add(after, before)
    return list(sorter.static_order())


def validate_conditions(task, param):
    family = task["workflow_ref"]
    gases = task["intent"]["components"]
    check(len(gases) == COMPONENTS[family], "wrong component count")
    locked = param["fixed_conditions"]
    missing = set(task["required_unknowns"])
    required = set(REQUIRED[family].split())
    check(missing == required - locked.keys(), "missing or invented conditions")
    check(locked.keys() <= required | ({"cutoff"} if family == "pure" else set()), "irrelevant condition")
    if "fractions" in locked:
        fractions = locked["fractions"]
        check(set(fractions) == set(gases) and math.isclose(sum(fractions.values()), 1, rel_tol=1e-12),
              "invalid composition")
    if "low_pressure" in locked and "high_pressure" in locked:
        check(locked["low_pressure"]["value"] < locked["high_pressure"]["value"], "reversed endpoints")
    for field, (lo, hi) in param["ranges"].items():
        check(hi is None or lo <= hi, "reversed bounds")
        if field == "min_height_A":
            check(lo >= 2 * locked["cutoff"]["value"], "unsafe minimum height")
        if field == "slope_divisor":
            check(lo == hi == 2 * locked["dimensions"], "incorrect MSD factor")
    level = 3 if param["observations"] else 2 if param["choices"] or param["ranges"] else 1
    check(level == param["level"], "level mismatch")
    if level == 3:
        issue = param["observations"].get("issue")
        check(param["choices"] and all(set(v.values()) == {issue} for v in param["choices"].values()),
              "missing diagnostic rationale")


def validate_splits(tasks, structures, manifest):
    seen, related = set(), {}
    check(set(manifest) == {"version", "train", "dev", "test"} and manifest["version"] == "2.0-dev",
          "unexpected manifest")
    for split in ("train", "dev", "test"):
        for key, group in manifest[split].items():
            check(key in tasks and key not in seen, "invalid split membership")
            seen.add(key)
            t = tasks[key]
            s = structures[t["structure_ref"]]
            check(t["split"] == split and t["group_id"] == group, "split mismatch")
            for link in (s["source"], s["structure_ref"], group, t["workflow_ref"]):
                check(related.setdefault(link, (group, split)) == (group, split), "source or group leakage")
    check(seen == tasks.keys(), "unassigned task")


def catalog(data=DATA, suite=HERE):
    tasks = load_rows(data / "tasks.jsonl", schema="task")
    structures = load_rows(data / "provenance.jsonl", "structure_ref", "structure")
    params = load_rows(data / "parameters.jsonl", "parameter_ref", "parameter")
    workflows = load_rows(data / "workflows.jsonl", "workflow_ref", "workflow")
    cases = load_rows(suite / "cases.jsonl")
    refs = load_rows(suite / "references.jsonl")
    contexts = load_rows(suite / "method_context.jsonl")
    check(tasks.keys() == cases.keys() == refs.keys() == contexts.keys() and tasks, "case/reference mismatch")
    check(len({c["user_request"] for c in cases.values()}) == len(cases), "duplicate request")
    for objects, field in ((structures, "structure_ref"), (params, "parameter_ref"), (workflows, "workflow_ref")):
        check({t[field] for t in tasks.values()} == objects.keys(), f"broken or unused {field}")
    validate_splits(tasks, structures, parse((suite / "split_manifest.json").read_text("utf8")))
    check(workflows.keys() == REQUIRED.keys(), "unexpected workflow inventory")
    for flow in workflows.values():
        methods = set()
        for route in flow["routes"]:
            steps = graph(route)
            method = route["method"]
            check(method not in methods and not set(flow["forbidden"]).intersection([method, *steps]),
                  "conflicting routes")
            methods.add(method)
    joined = {}
    for key, task in tasks.items():
        check(cases[key] == {k: task[k] for k in ("task_id", "user_request")}, "prompt mismatch or key leakage")
        check(refs[key] == {k: task[k] for k in ("task_id", "structure_ref", "workflow_ref", "parameter_ref")},
              "incorrect reference")
        structure = structures[task["structure_ref"]]
        check(all(task[k] == structure[k] for k in ("source", "license", "group_id"))
              and structure["material_class"] == task["intent"]["material_class"], "provenance mismatch")
        param = params[task["parameter_ref"]]
        validate_conditions(task, param)
        workflow = workflows[task["workflow_ref"]]
        check(contexts[key] in [{"task_id": key, "given_method": r["method"]} for r in workflow["routes"]],
              "invalid method context")
        joined[key] = task, workflow, param
    return joined
