"""Compare structured plans against offline constraints. No server imports."""

import math
from .catalog import graph

UNITS = {
    "bar": {"bar": (1, 0), "Pa": (1e-5, 0), "kPa": (0.01, 0), "MPa": (10, 0), "atm": (1.01325, 0)},
    "K": {"K": (1, 0), "°C": (1, 273.15), "C": (1, 273.15)},
    "Å": {"Å": (1, 0), "A": (1, 0), "nm": (10, 0), "pm": (0.01, 0)},
}


def number(v):
    return type(v) in (float, int) and abs(v) < 1e100


def names(value):
    return isinstance(value, list) and all(isinstance(x, str) for x in value) and len(value) == len(set(value))


def same(expected, actual):
    if isinstance(expected, dict):
        if not isinstance(actual, dict) or expected.keys() != actual.keys():
            return False
        if "unit" not in expected:
            return all(same(v, actual[k]) for k, v in expected.items())
        unit = actual["unit"]
        if not isinstance(unit, str) or unit not in UNITS[expected["unit"]] or not number(actual["value"]):
            return False
        factor, offset = UNITS[expected["unit"]][unit]
        return same(expected["value"], actual["value"] * factor + offset)
    if number(expected):
        return number(actual) and math.isclose(expected, actual, rel_tol=1e-12, abs_tol=0)
    return expected == actual


def conditions(expected, given):
    if not isinstance(given, dict):
        return ["missing_conditions"]
    errors = []
    for field, value in expected.items():
        if field not in given:
            errors.append("missing_fixed:" + field)
        elif not same(value, given[field]):
            if field.endswith("_basis"):
                reason = "wrong_basis"
            elif isinstance(value, dict) and "unit" in value and (
                not isinstance(given[field], dict) or str(given[field].get("unit")) not in UNITS[value["unit"]]
            ):
                reason = "invalid_unit"
            else:
                reason = "changed_fixed"
            errors.append(f"{reason}:{field}")
    return errors + ["invented_fixed:" + k for k in sorted(given.keys() - expected.keys())]


def questions(task, response):
    fields = response.get("ask", [])
    if not names(fields) or set(fields) != set(task["required_unknowns"]):
        return ["clarification_required" if task["required_unknowns"] else "unnecessary_question"]
    return []


def fields_only(response, allowed):
    return ["unexpected_field:" + key for key in sorted(response.keys() - set(allowed.split()))]


class IntentScorer:
    def score(self, task, workflow, param, response):
        errors = fields_only(response, "intent expected_outputs fixed_conditions ask")
        if task["intent"] != response.get("intent"):
            errors.append("wrong_intent")
        outputs = response.get("expected_outputs")
        if not names(outputs) or set(outputs) != set(task["expected_outputs"]):
            errors.append("wrong_outputs")
        return errors + conditions(param["fixed_conditions"], response.get("fixed_conditions")) + questions(task, response)


class WorkflowScorer:
    def score(self, task, workflow, param, response):
        errors = fields_only(response, "method inputs steps")
        steps = response.get("steps")
        if not names(steps):
            return errors + ["invalid_steps"]
        if any(x in workflow["forbidden"] for x in [response.get("method"), *steps]):
            errors.append("forbidden_method")
        route = next((r for r in workflow["routes"] if r["method"] == response.get("method")), None)
        if route is None:
            return errors + ["wrong_method"]
        inputs = response.get("inputs")
        if not names(inputs) or set(inputs) != set(workflow["required_inputs"]):
            errors.append("wrong_inputs")
        required = set(graph(route))
        order = {name: i for i, name in enumerate(steps)}
        errors += ["missing_step:" + k for k in sorted(required - order.keys())]
        errors += ["unknown_step:" + k for k in sorted(order.keys() - required)]
        for start, end in route["dependencies"]:
            if start in order and end in order and order[start] > order[end]:
                errors.append(f"dependency:{start}>{end}")
        return errors


class ParameterScorer:
    def score(self, task, workflow, param, response):
        errors = fields_only(response, "fixed_conditions choices settings ask")
        errors += conditions(param["fixed_conditions"], response.get("fixed_conditions"))
        errors += questions(task, response)
        for section, rules in (("choices", param["choices"]), ("settings", param["ranges"])):
            values = response.get(section, {})
            if not isinstance(values, dict):
                errors.append("invalid_" + section)
                continue
            errors += ["unsupported_parameter:" + k for k in sorted(values.keys() - rules.keys())]
            for key, rule in rules.items():
                if key not in values:
                    errors.append("missing_parameter:" + key)
                    continue
                value = values[key]
                if section == "choices":
                    if not isinstance(value, dict) or set(value) != {"option", "reason"}:
                        errors.append("invalid_choice:" + key)
                    elif not isinstance(value["option"], str) or value["option"] not in rule:
                        errors.append("unsupported_choice:" + key)
                    elif rule[value["option"]] != value["reason"]:
                        errors.append("unsupported_reason:" + key)
                else:
                    lo, hi = rule
                    if (not number(value) or value < lo or (hi is not None and value > hi)
                            or (key == "extra_blocks" and type(value) is not int)):
                        errors.append("out_of_range:" + key)
        return errors


SCORERS = {"intent": IntentScorer(), "workflow": WorkflowScorer(), "parameter": ParameterScorer()}


def score_case(spec, response, tracks=tuple(SCORERS)):
    errors = {}
    if not isinstance(response, dict):
        response = {}
    for track in tracks:
        part = response.get(track)
        errors[track] = (SCORERS[track].score(*spec, part) if isinstance(part, dict)
                         else ["missing_response"])
    extra = fields_only(response, " ".join(tracks))
    first = next((k for k, issues in errors.items() if issues), "format" if extra else None)
    return {"passed": first is None, "first_failure": first, "errors": errors, "format_errors": extra}
