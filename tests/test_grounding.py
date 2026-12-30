"""No model credentials or inference required."""

import json
import math

import pytest

from benchmark.ground import solve
from benchmark.reference import HERE, read
from benchmark.run import server
from benchmark.verify_ground import check
from porous.grounding import actions, extract, presentation

BINARY = "Species [N2,Ar], mole fractions [0.4,0.6], absolute loadings [0.32,0.96] mmol/g, half widths [0.02,0.04]. Calculate selectivity Ar/N2."
HEAT = "Henry coefficients [1.4e-6, 1.1e-6] mol/kg/Pa at [325, 275] K. 95% half widths [1e-8,2e-8]. Estimate zero-coverage heat in kJ/mol."
CELL = "Cell lengths (Å) [9,10,11] angles (degrees) [90,90,90] cutoff 10 Å. Find supercell repeats."


@pytest.mark.parametrize(
    "prompt",
    [
        "",
        "Run a job",
        "cubic cell edge 10 nm. Find volume",
        "cubic cell edge 3 Å and side 4 Å. Find volume",
        "cell lengths (Å) [2,3,4] angles (degrees) [5,5,170] volume",
        "cell lengths (Å) [2,3,4] angles (degrees) [90,90,90] hkl=[0,0,0] wavelength 1 Å",
        BINARY.replace("Ar/N2", "Ar/CO2"),
        BINARY.replace("Ar/N2", "Ar/Ar"),
        BINARY.replace("0.4,0.6", "0.1,0.1"),
        BINARY.replace("0.32", "NaN"),
        BINARY.replace("0.32", "true"),
        BINARY.replace("mmol/g", "mg/g"),
        BINARY.replace("0.02,0.04", "0.02"),
        HEAT.replace("325", "275"),
        HEAT.replace("mol/kg/Pa", "mol/kg/bar"),
        HEAT.replace("K.", "°C."),
        CELL + " cell volume",
        CELL.replace("10 Å", "-1 Å"),
    ],
)
def test_ambiguous_or_unsafe_inputs(prompt):
    assert not actions(prompt)


def test_other_gases_and_cell():
    with server() as client:
        for q, expected in [
            (CELL, [3, 2, 2]),
            ("Cubic cell edge 7 Å. Find cell volume.", 343),
            (BINARY, 2),
            (BINARY.replace("Ar/N2", "N2/Ar"), 0.5),
            (BINARY.replace("0.02,0.04", "0.32,0.04"), "unavailable"),
        ]:
            (action,) = actions(q).values()
            out = client.call(action.tool, action.arguments)
            rec = presentation(action, out)
            assert rec["value"] == extract(action, out)
            if type(expected) in (int, float):
                assert math.isclose(rec["value"], expected)
            else:
                assert rec["value"] == expected
        (a,) = actions(HEAT).values()
        assert a.arguments["temperatures"] == [275, 325]
        assert a.arguments["coefficients"] == [1.1e-6, 1.4e-6]
        assert a.arguments["halfwidths"] == [2e-8, 1e-8]
        res = presentation(a, client.call(a.tool, a.arguments))
        assert res["unit"] == "kJ/mol" and res["value"] < 0 and "uncertainty" in res


def test_no_free_form_tool_dispatch():
    class NoCalls:
        tools = ()

        def call(self, *args):
            raise AssertionError("unexpected action")

    def fake(payload, *args):
        return (
            {"content": '{"operation":"submit_job"}'},
            {"prompt_tokens": 1, "completion_tokens": 1},
            "stub",
        )

    for prompt in [CELL, "unsupported"]:
        value = solve(NoCalls(), fake, "stub", prompt, "interactive")
        assert value["status"] == "needs_review"
        assert value["delivered_text"] is None


def test_wrong_transcription_kept_separate():
    def fake(payload, case, arm, i):
        return (
            {"content": ['{"operation":"supercell_repeats"}', '{"answer":2}'][i]},
            {"prompt_tokens": 1, "completion_tokens": 1},
            "stub",
        )

    with server() as c:
        result = solve(c, fake, "stub", CELL, "interactive")
    assert json.loads(result["answer_text"])["answer"] == 2
    assert json.loads(result["delivered_text"])["answer"] == [3, 2, 2]


@pytest.mark.parametrize("suite", ["main", "followup"])
def test_recorded_routes_and_results(suite):
    folder = HERE / "grounded"
    pilot = read(folder / f"pilot-{suite}.jsonl")
    with server() as c:
        for name in ["pilot", "deepseek"]:
            path = folder / f"{name}-{suite}.jsonl"
            rows = read(path)
            old = pilot if name == "deepseek" else None
            assert check(rows, c, old) == json.loads(
                path.with_suffix(".json").read_text()
            )
            if name == "deepseek":
                victim = next(r for r in rows if r.get("observation"))
                victim["delivered_text"] = '{"answer":-12345}'
                with pytest.raises(ValueError):
                    check(rows, c, old)


def test_method_remains_suggestion():
    a = actions("Which calculation method is useful?")["affinity"]
    output = presentation(a, {"steps": ["check_charges", "henry"]})
    assert output["value"] == "henry" and output["status"] == "suggested_method"
    assert presentation(a, {"error": "NOT_APPLICABLE"})["status"] == "needs_review"


def test_focus_only_removes_trailing_label_list():
    from benchmark.ground import focused_request

    prompt = "Calculate the low-pressure slope. Which method should I choose?"
    menu = actions(prompt)
    msgs, _ = focused_request(prompt + " Options: diffusion, henry, isotherm.", menu)
    assert msgs[1]["content"] == prompt
    other = prompt + " Options: choose a fit with at least 20 points."
    assert focused_request(other, menu)[0][1]["content"] == other


def test_deepseek_interactive_uses_only_one_request():
    from benchmark.ground import interactive
    from benchmark.run import MODEL

    requests = []

    def fake(payload, case, arm, i):
        requests.append(payload)
        assert payload["model"] == MODEL and i == 0
        return (
            {"content": '{"operation":"supercell_repeats"}'},
            {"prompt_tokens": 1, "completion_tokens": 1},
            MODEL,
        )

    assert interactive(fake, CELL)["value"] == [3, 2, 2]
    assert interactive(fake, "unsupported")["status"] == "needs_review"
    assert len(requests) == 1


def test_bin_width_guard():
    from types import SimpleNamespace

    from porous.adk_guard import protect_resolution

    tool = SimpleNamespace(name="zeopp_pore_size_distribution")
    turn = SimpleNamespace(
        invocation_id="turn",
        state={},
        user_content=SimpleNamespace(parts=[SimpleNamespace(text="Use 0.02 nm bins")]),
    )
    assert protect_resolution(tool, {}, turn)["isError"]
    turn.invocation_id = "confirmed"
    turn.user_content.parts[0].text = "Use a bin width of 0.1 Å"
    assert protect_resolution(tool, {}, turn) is None
