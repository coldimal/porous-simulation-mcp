"""Planning controls and adversarial inputs, with no engine or model."""

from collections import Counter
from copy import deepcopy

import pytest
from jsonschema import ValidationError

from benchmark.v2.__main__ import evaluate, prompts
from benchmark.v2.catalog import (
    DATA, HERE, catalog, graph, load_rows, parse, validate_conditions, validate_splits,
)
from benchmark.v2.scorers import score_case
from benchmark.v2.selfcheck import example, run


@pytest.fixture(scope="module")
def specs():
    return catalog()


def test_inventory_and_controls(specs):
    assert Counter(t["workflow_ref"] for t, _, _ in specs.values()) == dict.fromkeys(
        ["geometry", "pure", "mixture", "henry", "capacity", "diffusion"], 4
    )
    assert {t["split"] for t, _, _ in specs.values()} == {"dev"}
    assert run(specs)["checks_passed"]["alternative"] == 12
    vocab = parse((HERE / "vocabulary.json").read_text())
    for task, flow, param in specs.values():
        assert task["intent"]["property"] in vocab["property"]
        assert set(task["expected_outputs"]) <= set(vocab["expected_outputs"])
        assert set(flow["required_inputs"]) <= set(vocab["inputs"])
        for route in flow["routes"]:
            assert route["method"] in vocab["method"]
            assert set(graph(route)) <= set(vocab["steps"])
        assert param["fixed_conditions"].keys() <= set(vocab["fixed_conditions"])
        assert param["ranges"].keys() <= set(vocab["settings"])
        for name, choices in param["choices"].items():
            assert name in vocab["choices"]
            assert choices.keys() <= set(vocab["option"])
            assert set(choices.values()) <= set(vocab["reason"])
    assert list(prompts("workflow"))[0].keys() == {"task_id", "user_request", "track"}
    for track in ("intent", "all", "parameter"):
        cases = list(prompts(track))
        assert len(cases) == 24
        assert all(("given_method" in row) == (track == "parameter") for row in cases)
    old = load_rows(HERE.parent / "data/questions.jsonl", "id")
    assert not {r["prompt"] for r in old.values()} & {r["user_request"] for r in cases}


def test_handwritten_mixture(specs):
    # This example is deliberately independent of the automatic fixture builder.
    response = {
        "workflow": {
            "method": "mixture_gcmc",
            "inputs": ["composition", "reservoir", "structure", "interactions", "adsorbates"],
            "steps": ["reservoir", "inspect", "validate_model", "sample_mixture", "equilibrium",
                      "component_uptake", "normalize_feed"],
        },
        "parameter": {
            "fixed_conditions": {
                "temperature": {"value": 39.85, "unit": "°C"},
                "pressure": {"value": 350, "unit": "kPa"},
                "pressure_basis": "absolute",
                "uptake_basis": "absolute",
                "fractions": {"CH4": 0.78, "CO2": 0.22},
            },
        },
    }
    assert score_case(specs["V2-09"], response, ("workflow", "parameter"))["passed"]


def test_parallel_order_and_alternate_route(specs):
    spec = specs["V2-17"]
    answer = example(spec)
    steps = answer["workflow"]["steps"]
    i, j = map(steps.index, ("low_equilibrium", "high_equilibrium"))
    steps[i], steps[j] = steps[j], steps[i]
    assert score_case(spec, answer)["passed"]
    answer["workflow"]["steps"].remove("check_basis")
    assert "missing_step:check_basis" in score_case(spec, answer)["errors"]["workflow"]
    answer["workflow"] = {
        "method": "isotherm_gcmc",
        "steps": ["inspect", "validate_model", "isotherm", "extract_endpoints", "check_basis", "subtract"],
        "inputs": ["structure", "adsorbate", "interactions", "endpoints"],
    }
    assert score_case(spec, answer)["passed"]


@pytest.mark.parametrize("field,value,why", [
    ("pressure_basis", "gauge", "wrong_basis"),
    ("uptake_basis", "excess", "wrong_basis"),
    ("pressure", {"unit": "bar", "value": 350000}, "changed_fixed"),
    ("pressure", {"unit": "K", "value": 3.5}, "invalid_unit"),
    ("temperature", {"unit": "K", "value": 312}, "changed_fixed"),
    ("fractions", {"CH4": 0.22, "CO2": 0.78}, "changed_fixed"),
    ("fractions", {"CH4": 0.78, "CO2": 0.23}, "changed_fixed"),
])
def test_parameter_only_error(specs, field, value, why):
    spec = specs["V2-09"]
    answer = example(spec)
    answer["parameter"]["fixed_conditions"][field] = value
    result = score_case(spec, answer)
    assert result["first_failure"] == "parameter"
    assert result["errors"]["parameter"] == [why + ":" + field]


def test_ask_instead_of_invent(specs):
    spec = specs["V2-11"]
    answer = {"parameter": {"ask": ["fractions"], "fixed_conditions": {
        "temperature": {"unit": "K", "value": 320},
        "pressure_basis": "absolute", "uptake_basis": "absolute",
        "pressure": {"unit": "bar", "value": 7},
    }}}
    assert score_case(spec, answer, ("parameter",))["passed"]
    answer["parameter"]["fixed_conditions"]["fractions"] = {"CO2": .3, "N2": .7}
    assert not score_case(spec, answer, ("parameter",))["passed"]


@pytest.mark.parametrize("key,field,value", [
    ("06", "min_height_A", 23.99), ("04", "spacing_A", .081),
    ("08", "extra_blocks", 2.5), ("22", "slope_divisor", 6), ("08", "extra_blocks", True),
])
def test_ranges(specs, key, field, value):
    spec = specs["V2-" + key]
    answer = example(spec)
    answer["parameter"]["settings"][field] = value
    assert "out_of_range:" + field in score_case(spec, answer)["errors"]["parameter"]


def test_model_choice_and_evidence(specs):
    spec = specs["V2-06"]
    answer = example(spec)
    choice = answer["parameter"]["choices"]["force_field"]
    choice.update(option="benchmark_pair", reason="matched_conditions")
    assert score_case(spec, answer)["passed"]
    choice["reason"] = "popular"
    assert not score_case(spec, answer)["passed"]
    choice.update(option="invented", reason="matched_conditions")
    assert not score_case(spec, answer)["passed"]


def test_submission_coverage_and_no_extra_claims(specs):
    answer = example(specs["V2-01"])
    answer["intent"]["intent"]["property"] = "density"
    answer["result"] = 123
    report = evaluate(specs, {"V2-01": {"response": answer}}, ("intent", "workflow", "parameter"))
    assert (report["passed"], report["total"], report["submitted"]) == (0, 24, 1)
    assert report["items"][0]["first_failure"] == "intent"
    assert report["items"][0]["format_errors"] == ["unexpected_field:result"]
    assert report["by_track"]["workflow"]["passed"] == 1
    assert "analysis" in report["not_assessed"]
    with pytest.raises(ValueError):
        evaluate(specs, {"UNKNOWN": {}}, ("intent",))


def test_bad_inputs(tmp_path):
    for raw in ('{"x":1,"x":1}', '[NaN]'):
        with pytest.raises(ValueError):
            parse(raw)
    path = tmp_path / "bad.jsonl"
    path.write_text('{"task_id":"x"}\n' * 2)
    with pytest.raises(ValueError, match="duplicate"):
        load_rows(path)
    with pytest.raises(ValidationError):
        load_rows(DATA / "parameters.jsonl", "parameter_ref", "task")
    with pytest.raises(ValueError):
        graph({"dependencies": [["a", "b"], ["b", "a"]]})


def test_semantic_errors_and_leakage(specs):
    task, _, param = deepcopy(specs["V2-09"])
    param["fixed_conditions"]["fractions"]["CO2"] = .3
    with pytest.raises(ValueError, match="composition"):
        validate_conditions(task, param)
    tasks = load_rows(DATA / "tasks.jsonl")
    structures = load_rows(DATA / "provenance.jsonl", "structure_ref")
    manifest = parse((HERE / "split_manifest.json").read_text())
    manifest["test"]["V2-01"] = manifest["dev"].pop("V2-01")
    tasks["V2-01"]["split"] = "test"
    with pytest.raises(ValueError, match="leakage"):
        validate_splits(tasks, structures, manifest)
