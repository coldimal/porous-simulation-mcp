"""Numerical contracts, genuine stdio replay and paired score integrity."""

import json
import math

import pytest

from benchmark.reference import DATA, HERE, read, reference
from benchmark.run import OriginalTools, digest, schedule, server
from benchmark.score import exact, score, stats
from porous.service import App, Fault


def test_profiles(tmp_path):
    with pytest.raises(Fault):
        App(tmp_path, testing=True, analysis=True)
    assert len(App(tmp_path).tools) == 10
    a = App(tmp_path, analysis=True)
    assert len(a.tools) == 14
    assert len(App(tmp_path, analysis=True, adsorption=True).tools) == 34
    assert a.call("health_check", {})["structuredContent"]["profiles_enabled"] == [
        "core",
        "analysis",
    ]
    for tool, bad in [
        ("cell_metrics", {"lengths": [3] * 3, "angles": [10, 10, 160]}),
        ("cell_metrics", {"lengths": [3] * 3, "angles": [90] * 3, "hkl": [0] * 3}),
        (
            "binary_selectivity",
            {"fractions": [0.4, 0.6], "loadings": [1, 1], "halfwidths": [0, 0]},
        ),
        (
            "binary_selectivity",
            {
                "species": ["N2", "Ar"],
                "direction": ["Ar", "O2"],
                "fractions": [0.4, 0.6],
                "loadings": [1, 1],
                "halfwidths": [0, 0],
            },
        ),
        (
            "heat_from_henry",
            {"temperatures": [300, 300], "coefficients": [1, 2], "halfwidths": [0, 0]},
        ),
        ("msd_fit", {"times": [1, 2], "msd": [1], "counts": [30]}),
    ]:
        assert a.call(tool, bad)["structuredContent"]["code"] == "INVALID_ARGUMENT"
    value = a.run(
        "cell_metrics",
        {
            "lengths": [12] * 3,
            "angles": [90] * 3,
            "hkl": [9, 9, 9],
            "wavelength": 8,
            "cutoff": 12,
        },
    )["analysis"]
    assert value["repeats"] == [2, 2, 2] and "unavailable" in value


@pytest.mark.parametrize("directory", [DATA, HERE / "followup"])
def test_reference_vs_current_server(directory):
    with server() as c:
        for item in read(directory / "questions.jsonl"):
            p = item["inputs"].copy()
            kind = item["task"]
            if kind == "method":
                continue
            if kind == "selectivity":
                p.update(species=["CO2", "CH4"], direction=p.pop("order").split("/"))
            tool = {
                "heat": "heat_from_henry",
                "diffusion": "msd_fit",
                "selectivity": "binary_selectivity",
            }.get(kind, "cell_metrics")
            field = {
                "volume": "volume_A3",
                "bragg": "two_theta_deg",
                "replication": "repeats",
            }.get(kind, "value")
            out = c.call(tool, p)
            actual = "unavailable" if "unavailable" in out else out[field]
            expected = reference(item)
            if type(expected) is float:
                assert math.isclose(actual, expected, rel_tol=1e-9)
            else:
                assert expected == actual


def compare(a, b):
    if type(b) is float:
        assert math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-14)
    elif type(b) is dict:
        assert a.keys() == b.keys()
        for k in b:
            compare(a[k], b[k])
    elif type(b) is list:
        for x, y in zip(a, b, strict=True):
            compare(x, y)
    else:
        assert a == b


@pytest.mark.parametrize(
    "source,results", [(DATA, HERE / "results"), (HERE / "followup", HERE / "followup")]
)
def test_live_transcripts(source, results):
    rows = read(results / "predictions.jsonl")
    assert score(rows) == json.loads((results / "summary.json").read_text())
    with pytest.raises(ValueError):
        score(rows[:-1] + rows[:1])
    with server() as client:
        if source == DATA:
            client = OriginalTools(client)
        for (q, arm), r in zip(schedule(source), rows, strict=True):
            assert (q["id"], arm) == (r["id"], r["arm"])
            assert digest(client.tools if arm == "mcp" else []) == r["schema_hash"]
            for turn in r["turns"]:
                for call in turn["calls"]:
                    compare(
                        client.call(call["name"], call["arguments"]), call["result"]
                    )


def test_strict_score():
    k = {"answer": 1.0, "rtol": 0.001}
    for s in [
        '{"answer":true}',
        '{"answer":1,"answer":1}',
        '{"answer":"1"}',
        '{"answer":NaN}',
        '{"answer":1,"unit":"a"}',
        None,
    ]:
        assert not exact(s, k)
    assert exact('{"answer":1.0009}', k)
    assert not exact('{"answer":0}', {"answer": 1e-9, "rtol": 0.001})
    assert stats([(True, True)])["exact_p"] == 1


def test_external_submission(tmp_path):
    from benchmark.submission import grade, questions

    predictions = tmp_path / "answers.jsonl"
    keys = {k["id"]: k["answer"] for k in read(DATA / "answers.jsonl")}
    lines = [
        json.dumps({"id": q["id"], "answer": keys[q["id"]]}) for q in questions("test")
    ]
    predictions.write_text("\n".join(lines))
    assert grade(predictions, "test")["correct"] == 32
    for altered in (lines[:-1], lines + lines[:1], lines + ['{"id":"P09","answer":1}']):
        predictions.write_text("\n".join(altered))
        with pytest.raises(ValueError):
            grade(predictions, "test")
