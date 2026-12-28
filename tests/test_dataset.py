"""Offline dataset compilation, corruption checks and prepared-job imports."""

from copy import deepcopy
import json
import shutil

import pytest

from datasets.create_data import build, extend, main
from datasets.jobs import collect, digest, raspa, validate_records, zeopp
from datasets.validate_data import ROOT, validate_tree

pytestmark = pytest.mark.filterwarnings("ignore:crystal system .*:UserWarning")


def first(name):
    return json.loads((ROOT / f"datasets/v2/{name}.jsonl").read_text("utf8").splitlines()[0])


def test_rebuild(tmp_path):
    target = tmp_path / "snapshot"
    assert build(target) == 24
    for path in target.rglob("*"):
        if path.is_file():
            assert path.read_bytes() == (ROOT / path.relative_to(target)).read_bytes()
    (target / "references/cof.cif").write_bytes(b"changed")
    with pytest.raises(ValueError, match="inventory"):
        validate_tree(target)


def test_add_reviewed(tmp_path):
    item = {k: first(k) for k in ("tasks", "parameters", "provenance")}
    task = item["tasks"]
    task.update(task_id="V2-25", user_request="MOF, accessible fraction with a 1.3 Å probe.",
                parameter_ref="P25", structure_ref="scenario-25", source="original:V2-25")
    item["parameters"]["parameter_ref"] = "P25"
    item["parameters"]["fixed_conditions"]["probe_radius"]["value"] = 1.3
    item["provenance"].update(structure_ref="scenario-25", source="original:V2-25")
    added = tmp_path / "reviewed.json"
    added.write_text(json.dumps(item))
    assert build(tmp_path / "dev", additions=[added, added]) == 25
    item["tasks"]["user_request"] = "Conflicting prompt"
    added.write_text(json.dumps(item))
    with pytest.raises(ValueError, match="conflicting task_id"):
        build(tmp_path / "conflict", tmp_path / "dev", [added])


@pytest.fixture
def job(tmp_path):
    shutil.copyfile(ROOT / "references/mof.cif", tmp_path / "input.cif")
    return tmp_path


def simulation():
    return {"SimulationType": "MonteCarlo", "NumberOfCycles": 100,
            "Systems": [{"Type": "Framework", "Name": "input", "ExternalTemperature": 294,
                         "ExternalPressure": 62000, "NumberOfUnitCells": [2, 2, 1]}],
            "Components": [{"Name": "CO2", "MolFraction": .5}, {"Name": "methane", "MolFraction": .5}]}


def test_incremental_jobs(job):
    structure = collect(job, "mof", "MOFid", "GPL-2.0")
    original = extend(None, structure)
    assert original["records"][0]["status"] == "unreviewed"
    base = job / "bundle.json"
    base.write_text(json.dumps(original))
    assert extend(base, structure) == original
    (job / "simulation.json").write_text(json.dumps(simulation()))
    row = collect(job, "mof", "example", "local", "binary mixture", "run-001")
    assert row["conditions"]["pressure_Pa"] == 62000
    assert row["conditions"]["mole_fractions"] == [.5, .5]
    bundle = extend(base, row)
    assert validate_records(bundle) == 2
    assert json.loads(base.read_text()) == original
    (job / "force_field.json").write_text("{}")
    assert row["id"] != collect(job, "mof", "example", "local")["id"]
    merged = extend(base, dict(structure, source="other-job", reference_id="ref-2"))
    assert validate_records(merged) == 1
    assert merged["records"][0]["also_from"] == [{"source": "other-job", "reference_id": "ref-2"}]
    with pytest.raises(ValueError, match="conflicting metadata"):
        extend(base, dict(structure, license="conflicting-license"))


def test_corruption(job):
    bundle = extend(None, collect(job, "mof", "example", "local"))
    for key, bad in [("status", "reviewed"), ("conditions", {"pressure_Pa": 42}), ("id", "changed")]:
        corrupt = deepcopy(bundle)
        corrupt["records"][0][key] = bad
        with pytest.raises(ValueError, match="hash"):
            validate_records(corrupt)
        corrupt["sha256"] = digest(corrupt["records"])
        with pytest.raises(ValueError, match="inconsistent"):
            validate_records(corrupt)


@pytest.mark.parametrize("field,value", [("ExternalTemperature", 0), ("ExternalPressure", -1),
                                         ("NumberOfUnitCells", [2, 0, 1]), ("Name", "other")])
def test_invalid_raspa(field, value):
    sim = simulation()
    sim["Systems"][0][field] = value
    with pytest.raises(ValueError):
        raspa(sim, "input")


def test_invalid_fraction():
    sim = simulation()
    sim["Components"][0]["MolFraction"] = .6
    with pytest.raises(ValueError, match="fractions"):
        raspa(sim, "input")


def test_zeopp(job):
    params = ["-ha", "-sa", "1.2", "1.8", "2500", "out.sa", "input.cif"]
    (job / "zeopp.json").write_text(json.dumps({"arguments": params}))
    row = collect(job, "mof", "example", "local")
    sa = row["conditions"]["operations"]["-sa"]
    assert (sa["channel_radius_A"], sa["probe_radius_A"], sa["sampling_points"]) == (1.2, 1.8, 2500)
    (job / "simulation.json").write_text("{}")
    with pytest.raises(ValueError, match="ambiguous"):
        collect(job, "mof", "example", "local")


def test_request(job):
    request = {"tool": "pore_size_distribution", "args": {
        "engine": "zeopp", "probe": {"radius_angstrom": 1.2},
        "engine_options": {"zeopp": {"sampling_points": 5000}}}}
    (job / "request.json").write_text(json.dumps(request))
    row = collect(job, "mof", "example", "local")
    assert row["conditions"]["operations"]["-psd"]["sampling_points"] == 5000


@pytest.mark.parametrize("args", [["-sa", "1", "-1", "5", "out"], ["-bad", "out"], ["-vol", "2"]])
def test_bad_zeopp(args):
    with pytest.raises(ValueError):
        zeopp(args + ["input.cif"], "input.cif")


def test_no_overwrite(job, monkeypatch):
    dest = job / "original.json"
    dest.write_text("preserve")
    monkeypatch.setattr("sys.argv", ["create_data.py", "build", "--output", str(dest)])
    with pytest.raises(ValueError, match="fresh output"):
        main()
    assert dest.read_text() == "preserve"
