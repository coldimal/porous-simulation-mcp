"""Scientific failure cases independent of the local engine installation."""

import math

import pytest

from porous.init_mcp import dispatch
from porous.modules import catalog, visualize
from porous.modules.raspa3 import diffusion, henry, mixture
from porous.modules.engines import Fault
from porous.service import App


def test_packaged(monkeypatch, tmp_path):
    monkeypatch.setenv("RASPA3_DATA", str(tmp_path))
    models = catalog.manifest()
    assert catalog.packaged("Cu-BTC", "CO2.json") == catalog.packaged("IRMOF-1", "CO2.json")
    for name, m in models.items():
        for f in m["files"]:
            assert catalog.packaged(name, f).is_file()
    assert (
        catalog.packaged("Cu-BTC", "force_field.json").read_bytes()
        != catalog.packaged("IRMOF-1", "force_field.json").read_bytes()
    )
    with pytest.raises(Fault):
        catalog.packaged("Cu-BTC", "methane.json")


def test_profiles(tmp_path):
    app = App(tmp_path, adsorption=True)
    assert {
        "mixture",
        "gcmc",
        "henry",
        "diffusion",
        "assign_charges",
        "forcefield",
        "visualize",
    } <= app.tools.keys()
    prompts = {x["name"] for x in dispatch(app, "prompts/list", {})["prompts"]}
    assert "porous_assistant" in prompts and "porous_assistant_en" not in prompts
    primary = dispatch(app, "prompts/get", {"name": "porous_assistant"})
    assert "approval" in primary["messages"][0]["content"]["text"]
    assert primary == dispatch(app, "prompts/get", {"name": "porous_assistant_en"})
    assert "isotherm" not in App(tmp_path).tools
    assert dispatch(app, "resources/read", {"uri": "pore://tools/mixture"})["contents"]
    assert app.call("mixture", {"pressures": []})["isError"]


def test_mixture_direction():
    def guest(f, q):
        return dict(fraction=f, absolute={"mmol/g": dict(value=q, uncertainty=dict(value=0.01))})

    rows = {"CO2": guest(0.25, 2), "methane": guest(0.75, 3)}
    assert mixture.selectivity(rows, ["CO2", "methane"])["value"] == 2
    assert mixture.selectivity(rows, ["methane", "CO2"])["value"] == 0.5
    rows["methane"] = guest(0.75, 0)
    assert "unavailable" in mixture.selectivity(rows, ["CO2", "methane"])


@pytest.mark.parametrize("gases", [[("A", 0.5), ("A", 0.5)], [("A", 0.2), ("B", 0.5)]])
def test_invalid_fractions(gases):
    a = dict(
        conditions=dict(adsorbates=[dict(name=k, mole_fraction=x) for k, x in gases]),
        direction=["A", "B"],
        force_field="test",
        loading_kind="absolute",
    )
    with pytest.raises(Fault):
        mixture.validate(a)


def test_henry_heat_sign():
    def stage(t):
        return dict(
            result=dict(
                conditions=dict(temperature_k=t),
                henry=dict(value=math.exp(10 / (henry.R * t)), uncertainty=dict(value=0.001)),
            )
        )

    a, b, c = map(stage, [300, 285, 315])
    henry.finalize(dict(steps=[a, b, c]))
    assert a["result"]["qst_zero"]["value"] == pytest.approx(10)
    henry.finalize(dict(steps=[a, b, {}]))
    assert "unavailable" in a["result"]["qst_zero"]
    assert "henry" in a["result"]


def test_msd_units():
    rows = [[t, 6 * t, 2 * t, 2 * t, 2 * t, 100] for t in range(1, 20)]
    assert diffusion.fit(rows, [1, 19])["value"] == pytest.approx(1e-8, abs=1e-15)
    assert "unavailable" in diffusion.fit(rows, [1, 3])
    for row in rows:
        row[1] = row[0] ** 2
    assert "unavailable" in diffusion.fit(rows, [1, 19])


def test_plot_missing(tmp_path):
    app = App(tmp_path)
    app.put(
        "iso_test",
        "isotherm_dataset",
        dict(
            adsorbate="A",
            temperature_k=300,
            loading_kind="absolute",
            pressure_unit="Pa",
            loading_unit="mol/kg",
            points=[dict(pressure=p, loading=4) for p in (1, 3)],
            provenance=dict(parameters=dict(stages=[dict(pressure_pa=x) for x in (1, 2, 3)])),
        ),
    )
    assert visualize.series(app, "iso_test")["rows"][1] == [2, None, None]


def test_time_step_and_radius(tmp_path):
    with pytest.raises(Fault):
        diffusion.validate(dict(step_ps=0.001))
    assert App(tmp_path, adsorption=True).call("gcmc", dict(pressure=dict(unit="bar", value=-1)))[
        "isError"
    ]
