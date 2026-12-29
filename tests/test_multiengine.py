"""Engine-independent interface, physics and refusal checks for opt-in packages."""

import json
from pathlib import Path

import numpy as np
import pytest
from jsonschema import Draft202012Validator

from porous.core.registry import RENAMES
from porous.init_mcp import dispatch
from porous.modules.bader.analysis import parse as acf
from porous.modules.engines import Fault
from porous.modules.lammps.import_model import parse
from porous.modules.lammps.mechanical import fit
from porous.service import App

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def app(tmp_path):
    return App(tmp_path, packages=("vasp", "lammps", "bader"), adsorption=True, analysis=True)


def test_profiles(app, monkeypatch):
    old = App(app.root, adsorption=True, analysis=True)
    assert len(old.tools) == 34 and len(app.tools) == 53
    for k, v in RENAMES.items():
        assert k in old.tools and k not in app.tools and v in app.tools and v not in old.tools
        res = dispatch(app, "resources/read", dict(uri="pore://tools/" + v))
        assert json.loads(res["contents"][0]["text"])["name"] == v
    for tool in app.tools.values():
        Draft202012Validator.check_schema(tool["inputSchema"])
    monkeypatch.setenv("RASPA3_BIN", "/missing-raspa3")
    args = next(
        c["input"]
        for c in map(json.loads, (ROOT / "quick_start/cases.jsonl").read_text().splitlines())
        if c["tool"] == "diffusion"
    )
    for server, tool in [(old, "diffusion"), (app, "raspa3_diffusion")]:
        assert server.call(tool, args)["structuredContent"]["code"] == "CAPABILITY_UNAVAILABLE"
    assert "submit_job" not in App(app.root, packages=("vasp",)).tools
    with pytest.raises(Fault):
        App(app.root, packages=("lammps",), compat="legacy")
    assert "raspa3_diffusion" in app.run("catalog", {})["guide"]["supported"]
    assert not app.call("recommend_workflow", dict(goal="pore_geometry"))["isError"]


@pytest.mark.parametrize("family", ["mof", "cof"])
def test_periodic_roundtrip(app, family, monkeypatch):
    from ase.data import atomic_masses, atomic_numbers

    from porous.core.artifacts import crystal

    (app.root / "x.cif").write_bytes((ROOT / "references" / (family + ".cif")).read_bytes())
    sid = app.run(
        "register_structure",
        dict(source=dict(kind="path", path="x.cif"), material_class_hint=family),
    )["structure_model"]["structure_model_id"]
    s = crystal(app, sid)
    types = {
        e.symbol: dict(
            element=e.symbol,
            mass=float(atomic_masses[atomic_numbers[e.symbol]]),
            epsilon=0.03,
            sigma=2.5,
            charge=0,
        )
        for e in s.composition.elements
    }
    types["guest"] = dict(element="C", mass=16.0, epsilon=0.3, sigma=3.7, charge=0)
    a = dict(structure_model_id=sid, cells=[1, 1, 1], rigid=True, source="test only", cutoff=3)

    def build(**kw):
        return app.run(
            "lammps_prepare",
            dict(a, types=types, guest=dict(type="guest", molecules=2, seed=1234, **kw)),
        )["result"]

    with pytest.raises(Fault):
        build(mean_absolute_per_box=2.1)
    model = build()
    (app.root / "in.data").write_text(app.resource(model["model_uri"])["data"])
    b = app.run(
        "lammps_import_model",
        dict(a, file="in.data", styles={}, units="real", special_bonds="0 0 0.5", mixing="LB"),
    )["result"]
    assert b["host_atoms"] == len(s) and b["guest_count"] == 2
    monkeypatch.setenv("LAMMPS_BIN", "/missing-lmp")
    with pytest.raises(Fault, match="LAMMPS_BIN"):
        app.run(
            "lammps_minimize",
            dict(
                model_uri=model["model_uri"],
                reviewed=True,
                steps=10,
                timeout_s=1,
                force_tolerance=0.1,
            ),
        )
    common = dict(
        action="prepare",
        structure_model_id=sid,
        mesh=[1, 1, 1],
        encut_ev=520,
        spin=1,
        sigma_ev=0.05,
        ivdw=12,
        potentials={e.symbol: e.symbol for e in s.composition.elements},
        ediff_ev=1e-6,
    )
    for name, args in dict(
        static={},
        relaxation=dict(isif=2, nsw=100, force_ev_A=0.01),
        dos=dict(nedos=500),
        band=dict(path=[[0, 0, 0], [0.5, 0, 0]], points=20),
        charge_density=dict(grid=[80] * 3),
    ).items():
        r = app.call("vasp_" + name, dict(common, **args))["structuredContent"]
        assert r["result"]["status"] == "external_only"
        assert set(app.resource(r["result"]["input_uri"])["files"]) == {
            "POSCAR",
            "INCAR",
            "KPOINTS",
        }
    assert app.db.execute("select count(*) from objects where kind='job'").fetchone()[0] == 0


def test_fit_and_intervals(app):
    # Orthogonal particle increments give exactly linear mean square displacement.
    x = np.zeros((41, 40, 3))
    for i in range(40):
        x[i + 1 :, i, 0] = np.sqrt(40)
    uri = app.save(
        dict(
            kind="trajectory",
            species=["A"] * 40,
            cell=np.eye(3).tolist(),
            rigid=True,
            frames=x.tolist(),
            interval_ps=1,
            args=dict(ensemble="nve"),
        )
    )
    for dim, den in [("xyz", 6), ("ab", 4), ("x", 2)]:
        args = dict(trajectory_uri=uri, species="A", fit_ps=[1, 20], direction=dim)
        r = app.run("lammps_diffusion", args)["result"]
        assert r["fit"]["value"] == pytest.approx(1e-8 / den, abs=1e-14)
    assert (
        "unavailable"
        in app.run("lammps_diffusion", dict(args, direction="normal"))["result"]["fit"]
    )
    with pytest.raises((ValueError, Fault)):
        parse("title\ninclude untrusted\n")
    rows = []
    for e in [0.001, 0.002]:
        for col in np.eye(6):
            rows.extend([(col * 100 * e).tolist(), (-col * 100 * e).tolist()])
    assert (
        fit(None, dict(method="static", source="test", stress_gpa=rows, strains=[0.001, 0.002]))[
            "young_GPa"
        ]
        == [100] * 3
    )


def test_npt_screen(app):
    uris = []
    for t in (250, 300, 350):
        rows = [[i, t, 0, 0, 1, 1000 + (t - 300), 10, 10, 10] for i in range(51)]
        uris.append(
            app.save(
                dict(
                    kind="thermo",
                    rows=rows,
                    args=dict(
                        temperature_k=t,
                        model_uri="test",
                        ensemble="npt",
                        pressure_atm=1,
                        equilibration=100,
                    ),
                )
            )
        )
    a = dict(thermo_uris=uris, path="heating")
    assert app.run("lammps_thermal_expansion", a)["result"]["alpha_per_K"][0] == pytest.approx(
        0.001
    )
    d = app.resource(uris[2])
    d["args"]["temperature_k"] = 400
    uris[2] = app.save(d)
    assert "unavailable" in app.run("lammps_thermal_expansion", a)["result"]


def test_energy_roles_and_mapping(app):
    energies = {}
    for role, e in dict(C=-13, H=-7, G=-4, H_star=-6, G_star=-3).items():
        elements = ["C", "H"] if role == "C" else ["C"] if role.startswith("H") else ["H"]
        coords = [[0, 0, 0] if k == "C" else [0.5] * 3 for k in elements]
        energies[role] = app.save(
            dict(
                kind="vasp_static",
                converged=True,
                role=role,
                cell=np.eye(3).tolist(),
                fractional=coords,
                mesh=[1] * 3,
                potentials={k: k for k in elements},
                method="PBE",
                elements=elements,
                toten_ev=e,
            )
        )
    a = dict(energies=energies, field="toten_ev", guests=1, host_indices=[0])
    r = app.run("vasp_adsorption_energy", a)["result"]
    assert (r["relaxed"], r["interaction"], r["deformation"]) == (-2, -4, 2)
    with pytest.raises(Fault):
        app.run("vasp_adsorption_energy", dict(a, host_indices=[1]))
    del energies["H_star"]
    assert app.run("vasp_adsorption_energy", a)["result"]["relaxed"] == -2
    with pytest.raises(Fault):
        acf("1 0 0 0 2 0\nVACUUM CHARGE: 0\nNUMBER OF ELECTRONS: 5")
    assert acf("1 0 0 0 2 0\nNUMBER OF ELECTRONS: 2")["residual_e"] is None


def test_density_and_dos(app):
    from pymatgen.core import Structure
    from pymatgen.io.vasp.outputs import Chgcar

    for name, elements, xyz, ne in [
        ("C", "CH", [[0] * 3, [0.5] * 3], 3),
        ("H", "C", [[0] * 3], 2),
        ("G", "H", [[0.5] * 3], 1),
    ]:
        s = Structure(np.eye(3) * 5, list(elements), xyz)
        Chgcar(s, dict(total=np.ones((4, 4, 4)) * ne)).write_file(str(app.root / name))
    args = dict(
        action="read",
        complex="C",
        host="H",
        gas="G",
        electrons=[3, 2, 1],
        static_confirmed=True,
        host_indices=[0],
    )
    assert (
        abs(app.run("vasp_charge_density", args)["result"]["channels"]["total"]["integral_e"])
        < 1e-9
    )
    with pytest.raises(Fault):
        app.run("vasp_charge_density", dict(args, electrons=[4, 2, 1]))
    (app.root / "DOSCAR").write_text("1 1 1 0\n" * 5 + "3 -3 2 0\n-2 1 1\n2 1 2\n")
    assert (
        app.run("vasp_dos", dict(action="read", file="DOSCAR", static_confirmed=True))["result"][
            "nedos"
        ]
        == 2
    )


def test_multiengine_routes_and_scoring(app, monkeypatch):
    from benchmark.multiengine import DIMENSIONS, cases, evaluate, score

    monkeypatch.setenv("LAMMPS_BIN", "/missing-lmp")
    tasks = cases()
    assert len(tasks) == 12
    assert not any(evaluate([])["passed"].values())
    for task in tasks:
        expected = task["expected"]
        assert all(score(task, expected).values())
        for k in DIMENSIONS:
            assert sum(score(task, dict(expected, **{k: None})).values()) == 5
        engine = expected["tool"].split("_")[0]
        args = dict(goal=expected["intent"], engine=engine)
        if engine == "bader":
            args["existing_acf"] = True
        rec = app.run("recommend_workflow", args)["recommendation"]
        seen = set()
        for step in rec["steps"]:
            assert step["tool"] in app.tools and set(step["depends_on"]) <= seen
            seen.add(step["id"])
        assert [x["tool"] for x in rec["steps"] if x["tool"].startswith(engine + "_")] == expected[
            "workflow"
        ]
        assert not rec["authorization"]
        if engine == "lammps":
            assert rec["status"] == "blocked"
    with pytest.raises(Fault):
        app.run("recommend_workflow", dict(goal="thermal_expansion", engine="vasp"))
    assert not app.db.execute("select * from executions").fetchall()


def test_local_job_gate_and_legacy_isolation(app, monkeypatch):
    from porous.core import capabilities, jobs
    from porous.modules.util import comm

    exe = app.root / "fake"
    exe.write_bytes(b"stub")
    monkeypatch.setattr(jobs, "capability", lambda name: dict(execute=True, version="test"))
    monkeypatch.setattr(capabilities, "executable", lambda name: exe)
    launches = []
    monkeypatch.setattr(comm, "launch", lambda app, jid: launches.append(jid))
    p = jobs.plan_job(
        app, "lammps_minimize", dict(structure_model_id="stm_" + "3" * 64), {}, ["synthetic"]
    )
    jid = p["job"]["job_id"]
    request = dict(job_id=jid, confirmed=True, confirmation_token=p["confirmation_token"])
    with pytest.raises(Fault):
        App(app.root, adsorption=True).run("submit_job", request)
    with pytest.raises(Fault):
        app.run("submit_job", dict(request, confirmed=False))
    exe.write_bytes(b"changed")
    with pytest.raises(Fault):
        app.run("submit_job", request)
    assert not launches
    exe.write_bytes(b"stub")
    for _ in range(2):
        assert app.call("submit_job", request)["structuredContent"]["job"]["state"] == "queued"
    assert launches == [jid]
    assert app.run("cancel_job", dict(job_id=jid))["job"]["state"] == "cancelled"
