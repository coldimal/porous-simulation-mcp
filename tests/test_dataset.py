"""The published inputs must survive one export from a prepared job."""

import json
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets"
LIB = ROOT / "src/porous/data"
SCRIPT = DATA / "create-data.py"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("example", read(DATA / "dataset.json") + read(DATA / "COF-5.json"))
def test_round_trip(tmp_path, example):
    params = example["input"]
    if example["engine"] == "raspa3":
        system, = params["Systems"]
        filename = system["Name"] + ".cif"
        model = read(LIB / "manifest.json")[example["model"]]
        for name, info in model["files"].items():
            shutil.copyfile(LIB / info["file"], tmp_path / name)
        config = "simulation.json"
    else:
        filename = params[-1]
        config = "zeopp.json"
        assert example["stru"] == (ROOT / "references/cof.cif").read_text().splitlines()
    (tmp_path / filename).write_text("\n".join(example["stru"]) + "\n", encoding="utf-8")
    (tmp_path / config).write_text(json.dumps(params), encoding="utf-8")
    assert list(example)[0] == "description" and example["description"].strip()
    subprocess.run([sys.executable, SCRIPT, "-d", example["description"]], cwd=tmp_path, check=True)
    assert read(tmp_path / f"{tmp_path.name}-data.json") == [example]


def test_automatic_description_and_no_overwrite(tmp_path):
    example = read(DATA / "dataset.json")[1]
    (tmp_path / "IRMOF-1.cif").write_text("\n".join(example["stru"]), encoding="utf-8")
    (tmp_path / "simulation.json").write_text(json.dumps(example["input"]))
    output = tmp_path / "case.json"
    cmd = [sys.executable, SCRIPT, tmp_path, "-o", output]
    subprocess.run(cmd, check=True)
    record, = read(output)
    assert "IRMOF-1" in record["description"] and "CO2/methane" in record["description"]
    assert "model" not in record
    assert subprocess.run(cmd + ["-d", "replacement"], capture_output=True).returncode
    assert read(output) == [record]


def test_zeopp_request(tmp_path):
    shutil.copyfile(ROOT / "references/cof.cif", tmp_path / "input.cif")
    args = {"engine": "zeopp", "structure_model_id": "local-id", "probe": {"radius_angstrom": 1.2}}
    request = {"tool": "pore_surface_volume", "args": args}
    (tmp_path / "request.json").write_text(json.dumps(request))
    subprocess.run([sys.executable, SCRIPT, "-o", "out.json"], cwd=tmp_path, check=True)
    row, = read(tmp_path / "out.json")
    assert row["input"]["args"] == {"probe": args["probe"]}
    assert "pore_surface_volume" in row["description"]
