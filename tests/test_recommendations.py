"""Portable checks independent of external samples, installed engines, or a model key."""

import pytest

from porous.init_mcp import dispatch
from porous.modules.engines import Fault
from porous.modules.raspa3.import_raspa3_output import verify_cutoffs
from porous.modules.util.common import size
from porous.service import App
from porous.workflows.scientific_review import library, review


def test_profile_and_no_writes(tmp_path, monkeypatch):
    plain = App(tmp_path)
    assert len(plain.tools) == 10 and "recommend_workflow" not in plain.tools
    app = App(tmp_path, adsorption=True)
    spec = app.tools["recommend_workflow"]
    assert spec["annotations"]["readOnlyHint"]

    def reject(*args, **kwargs):
        pytest.fail("unexpected side effect")

    for action in ("put", "save"):
        monkeypatch.setattr(app, action, reject)
    app.db.execute("pragma query_only=on")
    for goal in spec["inputSchema"]["properties"]["goal"]["enum"]:
        response = dispatch(
            app, "tools/call", dict(name="recommend_workflow", arguments=dict(goal=goal))
        )
        assert not response["isError"], response
        result = response["structuredContent"]["recommendation"]
        assert not result["authorization"]
        assert all(not x.get("arguments") for x in result["steps"])
        assert size(result) < 262144


def test_library_and_review():
    cards = library()["structures"]
    assert len({s["material"] for s in cards.values()}) == 5
    sid = next(key for key, c in cards.items() if c["model"] == "IRMOF-1")
    params = dict(
        structure_model_id=sid,
        charge_scheme="pseudo_atoms",
        force_field="IRMOF-1",
        conditions=dict(
            temperature_k=294,
            adsorbates=[
                dict(name="methane", mole_fraction=0.75),
                dict(name="CO2", mole_fraction=0.25),
            ],
        ),
        pressure=dict(value=690, unit="kPa"),
    )
    assert review(params)["level"] == "diagnostic"
    assert review(dict(params, pressure=dict(value=1, unit="bar")))["level"] == "exploratory"
    assert review(dict(params, structure_model_id="unknown"))["level"] == "exploratory"


def test_conflicting_cutoff():
    complete = "\n".join(
        "Cutoff " + key + ": 12 [Å]"
        for key in ("Framework-Molecule VDW", "Molecule-Molecule VDW", "Coulomb")
    )
    verify_cutoffs(complete, 12.0)
    with pytest.raises(Fault):
        verify_cutoffs(complete + "\nCutoff Coulomb: 12.916 [Å]", 12.0)
