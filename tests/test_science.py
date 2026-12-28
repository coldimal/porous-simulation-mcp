"""Check structural transformations, material identity and saved integration results.

Protocol examples supply test fixtures only. Structure checks use the reference CIFs.
"""

import json, math, base64, sys
import pytest
from porous.service import App, Fault, eng
from porous.contracts import ROOT, CORE, TOOLS
from jsonschema import Draft202012Validator as V

COF = (ROOT / "references/cof.cif").read_text()
import os

E = ROOT / "evidence" / os.getenv("POROUS_RUN", "local")


def call(app, n, error=None, **kw):
    r = app.call(n, kw)
    d = r["structuredContent"]
    assert d.get("code") == error, r
    V(TOOLS[n]["outputSchema"]).validate(d)
    return d


def insert(app, data, name="a.cif", family="cof"):
    src = dict(kind="content", content_base64=base64.b64encode(data.encode()).decode())
    m = call(app, "register_structure", name=name, source=src, material_class_hint=family)[
        "structure_model"
    ]
    return m["structure_model_id"]


@pytest.mark.parametrize(
    "fmt,name,data",
    [
        ("xyz", "a.xyz", '2\nLattice="6 0 0 0 6 0 0 0 6" pbc="T T T"\nC 0 0 0\nO 1.2 0 0\n'),
        (
            "poscar",
            "POSCAR",
            "fixture\n1.0\n6 0 0\n0 6 0\n0 0 6\nC O\n1 1\nDirect\n0 0 0\n0.2 0 0\n",
        ),
        (
            "lammps_data",
            "a.data",
            "fixture\n\n2 atoms\n2 atom types\n\n0 6 xlo xhi\n0 6 ylo yhi\n0 6 zlo zhi\n\nMasses\n\n1 12.011\n2 15.999\n\nAtoms # atomic\n\n1 1 0 0 0\n2 2 1.2 0 0\n",
        ),
        ("cif", "example.cif", COF),
    ],
)
def test_formats(tmp_path, fmt, name, data):
    app = App(tmp_path)
    sid = insert(app, data, name)
    assert app.get(sid, "structure_model")["format"] == fmt
    assert app.resource("pore://structures/" + sid + "/file") == data.encode()
    (tmp_path / name).write_text(data)
    record = call(app, "register_structure", source=dict(kind="path", path=name))
    assert record["structure_model"]["structure_model_id"] == sid
    assert call(app, "list_objects", object_type="structure_model")["total_count"] == 1


def test_bad_data(tmp_path):
    app = App(tmp_path)
    for raw in [b"2\nsimple XYZ\nC 0 0 0\nC 1 0 0", b"not a cif"]:
        call(
            app,
            "register_structure",
            "VALIDATION_FAILED",
            source=dict(kind="content", content_base64=base64.b64encode(raw).decode()),
        )
    call(
        app,
        "register_structure",
        "INVALID_ARGUMENT",
        source=dict(kind="content", content_base64="@@@"),
    )
    call(
        app,
        "register_structure",
        "RESOURCE_EXHAUSTED",
        source=dict(kind="content", content_base64="a" * 11184813),
    )


def test_guest_repair(tmp_path):
    app = App(tmp_path)
    # Synthetic disconnected helium, no physical claim.
    raw = COF + "\nHe1 He 0.0 0.0 0.50\n"
    sid = insert(app, raw)
    report = call(app, "inspect_structure", structure_model_id=sid)["report"]
    assert len(report["finite_components"]) == 1, report
    call(app, "pore_geometry", "VALIDATION_FAILED", structure_model_id=sid)
    call(
        app,
        "curate_structure",
        "VALIDATION_FAILED",
        structure_model_id=sid,
        operations=[dict(operation="remove_solvent", indices=[12])],
    )
    args = dict(
        structure_model_id=sid,
        operations=[dict(operation="remove_solvent", indices=report["finite_components"][0])],
    )
    r = call(app, "curate_structure", **args)
    m = r["structure_model"]
    assert (
        m["parent_structure_model_id"] == sid
        and m["atom_count"] == 192
        and not r["report"]["finite_components"]
    )
    assert app.resource("pore://structures/" + sid + "/file") == raw.encode()
    assert call(app, "curate_structure", **args)["structure_model"] == m
    assert call(app, "pore_geometry", structure_model_id=sid, structure_policy="as_is")[
        "properties"
    ][0]["warnings"]


def test_add_h(tmp_path):
    app = App(tmp_path)
    sid = insert(app, COF)
    call(app, "inspect_structure", structure_model_id=sid)
    call(
        app,
        "curate_structure",
        "VALIDATION_FAILED",
        structure_model_id=sid,
        operations=[dict(operation="add_hydrogen", fractional=[0.10820, 0.55142, 0.25])],
    )
    # Restore the position of a deliberately omitted atom.
    h = next(l for l in COF.splitlines() if l.startswith("H "))
    sid = insert(app, COF.replace(h + "\n", "", 1))
    call(app, "inspect_structure", structure_model_id=sid)
    c = call(
        app,
        "curate_structure",
        structure_model_id=sid,
        operations=[dict(operation="add_hydrogen", fractional=list(map(float, h.split()[-3:])))],
    )
    assert c["structure_model"]["atom_count"] == 192


def test_disorder(tmp_path):
    app = App(tmp_path)
    rows = COF.replace(
        "_atom_site_fract_z", "_atom_site_fract_z\n_atom_site_occupancy"
    ).splitlines()
    atoms = [
        i
        for i, r in enumerate(rows)
        if len(r.split()) == 5 and r.split()[0] in ["B", "C", "H", "O"]
    ]
    for i in atoms:
        rows[i] += " 1"
    i = atoms[0]
    rows[i] = rows[i][:-1] + "0.6"
    sid = insert(app, "\n".join(rows))
    r = call(app, "inspect_structure", structure_model_id=sid)["report"]
    ids = next(t["sites"] for t in r["issues"] if t["code"] == "DISORDER")
    call(app, "pore_geometry", "VALIDATION_FAILED", structure_model_id=sid)
    new = call(
        app,
        "curate_structure",
        structure_model_id=sid,
        operations=[dict(operation="resolve_disorder", indices=ids, species="B")],
    )
    assert not any(t["code"] == "DISORDER" for t in new["report"]["issues"])


def test_shifted_layer(tmp_path):
    rows = COF.splitlines()
    for i, r in enumerate(rows):
        fields = r.split()
        if len(fields) == 5 and fields[-1] == "0.75000":
            fields[2] = str((float(fields[2]) + 0.08) % 1)
            rows[i] = " ".join(fields)
    assert "\n".join(rows) != COF.strip()
    app = App(tmp_path)
    sid = insert(app, "\n".join(rows))
    call(app, "inspect_structure", structure_model_id=sid)
    resp = call(app, "identify_material", structure_model_id=sid)
    assert resp["identification"]["stacking"] == "undetermined"
    assert (
        not resp["identification"]["complete"]
        and resp["material"]["identifiers"]["topology_rcsr"] == "hcb"
    )


def test_guard_and_missing_tool(tmp_path, monkeypatch):
    app = App(tmp_path)
    sid = insert(app, COF)
    call(app, "inspect_structure", structure_model_id=sid)
    call(app, "pore_surface_volume", "INVALID_ARGUMENT", structure_model_id=sid)
    call(
        app, "pore_geometry", "CAPABILITY_UNAVAILABLE", structure_model_id=sid, engine="poreblazer"
    )
    call(
        app,
        "simulate_pxrd",
        "INVALID_ARGUMENT",
        structure_model_id=sid,
        wavelength_angstrom=1.5,
        two_theta_range=[90, 10],
    )
    call(
        app,
        "pore_size_distribution",
        "INVALID_ARGUMENT",
        structure_model_id=sid,
        probe={"name": "ball", "radius_angstrom": 1},
        bin_width_angstrom=0.5,
    )
    monkeypatch.setattr(eng, "ZEO", tmp_path / "absent")
    call(app, "pore_geometry", "CAPABILITY_UNAVAILABLE", structure_model_id=sid)
    assert call(app, "health_check")["engines"][0]["available"] == False
    with pytest.raises(Fault, match="Missing Zeo"):
        eng.number("not a valid output", "ASA_m^2/g")
    with pytest.raises(Fault, match="time limit"):
        eng.execute([sys.executable, "-c", "import time;time.sleep(1)"], tmp_path, timeout=0.02)


@pytest.mark.parametrize("n", CORE)
def test_reject_unexpected_keys(n, tmp_path):
    call(App(tmp_path), n, "INVALID_ARGUMENT", typo=True)


def test_original_examples_are_negative_controls():
    read = lambda i: json.loads(next((ROOT / "tests/fixtures/invalid").glob(f"{i:02}_*")).read_text())
    assert not V(TOOLS["register_structure"]["inputSchema"]).is_valid(read(1)["request"])
    p = read(2)["response"]["properties"][0]
    assert (
        p["conditions"]["probe"]["radius_angstrom"]
        != p["provenance"]["parameters"]["probe_radius_angstrom"]
    )
    for key in ("provenance", "engine"):
        q = json.loads(json.dumps(p))
        if key == "provenance":
            del q[key]
        else:
            del q["provenance"]["engine"]["version"]
        assert not V(TOOLS["pore_geometry"]["outputSchema"]).is_valid({"properties": [q]})


@pytest.mark.parametrize(
    "family,count,rank,top,peaks", [("mof", 424, 3, "pcu", 43), ("cof", 192, 2, "hcb", 68)]
)
@pytest.mark.skipif(not os.getenv("POROUS_RUN"), reason="Run bash scripts/verify.sh for live integration")
def test_reference_chains(family, count, rank, top, peaks):
    def load(n):
        r = json.loads((E / f"{family}-{n}.json").read_text())
        if n.endswith("-resource"):
            return r
        assert not r["response"]["isError"]
        d = r["response"]["structuredContent"]
        V(TOOLS[n]["outputSchema"]).validate(d)
        return d

    m = load("register_structure")["structure_model"]
    assert m["atom_count"] == count
    check = load("inspect_structure")["report"]
    assert check["connectivity_dimension"] == rank and not [
        i for i in check["issues"] if i["severity"] == "error"
    ]
    ident = load("identify_material")
    ids = ident["material"]["identifiers"]
    e = ident["identification"]
    assert ids["topology_rcsr"] == top and e["complete"]
    if family == "mof":
        expected = json.loads((eng.MID / "Resources/known_mof_info.json").read_text())["P1-IRMOF-1"]
        assert ids["mofid"].split(";")[0] == expected.split(";")[0]
        assert ids["mofkey"] == "Zn.KKEYFWRCBNTPAC.MOFkey-v1.pcu"
        assert not check["mofchecker"]["has_atomic_overlaps"]
    else:
        assert e["stacking"] == "AA" and len(e["pairs"]) == 2
        assert all(abs(x["spacing_angstrom"] - 6.9204 / 2) < 1e-5 for x in e["pairs"])
    for name in ("pore_geometry", "pore_surface_volume", "pore_size_distribution"):
        d = load(name)
        props = d["properties"]
        path = E / ".porous" / props[0]["calculation_id"]
        assert all(
            p["structure_model_id"] == m["structure_model_id"]
            and m["content_hash"] in p["provenance"]["input_hashes"]
            for p in props
        )
        if name == "pore_geometry":
            channel_line = (path / "out.chan").read_text().splitlines()[0]
            raw_dims = list(map(int, channel_line.split("dimensionality", 1)[1].split()))
            assert d["channels"]["dimensions"] == raw_dims
            assert raw_dims == ([3] if family == "mof" else [1])
            raw = list(map(float, (path / "out.res").read_text().split()[1:4]))
            assert [p["value"] for p in props] == [raw[1], raw[0], raw[2]]
            baseline = {"cof": [23.42513, 23.65787], "mof": [7.92585, 15.06697]}[family]
            assert [p["value"] for p in props][:2] == pytest.approx(baseline, abs=1e-4)
            assert all("probe" not in p["conditions"] for p in props)
        else:
            for p in props:
                assert (
                    p["conditions"]["probe"]["radius_angstrom"]
                    == p["provenance"]["parameters"]["probe_radius_angstrom"]
                    == 1.2
                )
            if name == "pore_surface_volume":
                for p, (ext, key) in zip(
                    props,
                    [("sa", "ASA_m^2/g"), ("vol", "AV_cm^3/g"), ("vol", "AV_Volume_fraction")],
                ):
                    assert p["value"] == eng.number((path / ("out." + ext)).read_text(), key)
                assert 0 < props[-1]["value"] < 1 and props[0]["value"] > 0
            else:
                rows = load(name + "-resource")["rows"]
                assert len(rows) == 1000 and [v[3] for v in rows] == props[0]["value"]
                assert all(abs(row[0] - i / 10) < 1e-6 for i, row in enumerate(rows))
    pxrd = load("simulate_pxrd")
    assert pxrd["peaks"] == load("simulate_pxrd-resource")["peaks"]
    assert len(pxrd["peaks"]) == peaks and max(
        x["relative_intensity"] for x in pxrd["peaks"]
    ) == pytest.approx(100)
    for peak in pxrd["peaks"]:
        assert 2 <= peak["two_theta_deg"] <= 40
        assert 2 * peak["d_angstrom"] * math.sin(
            math.radians(peak["two_theta_deg"] / 2)
        ) == pytest.approx(1.5406, abs=1e-6)


def test_two_probes_and_topology(tmp_path):
    app = App(tmp_path)
    sid = insert(app, COF)
    kw = dict(structure_model_id=sid)
    call(app, "inspect_structure", **kw)
    ident = call(app, "identify_material", method="rcsr", **kw)
    assert ident["material"]["identifiers"]["topology_rcsr"] == "hcb"
    assert (
        app.resource("pore://materials/" + ident["material"]["material_id"])["identifiers"][
            "topology_rcsr"
        ]
        == "hcb"
    )
    call(
        app, "pore_surface_volume", "INVALID_ARGUMENT", probe={"name": "x", "radius_nm": 0.12}, **kw
    )

    def measure(radius):
        return call(
            app,
            "pore_surface_volume",
            probe={"name": "sphere", "radius_angstrom": radius},
            engine_options={"zeopp": {"sampling_points": 1000}},
            **kw,
        )["properties"]

    small = measure(1.2)
    large = measure(15.0)
    assert small[0]["calculation_id"] != large[0]["calculation_id"]
    assert all(p["value"] > 0 for p in small)
    assert all(p["value"] == 0 for p in large)
    for props, radius in ((small, 1.2), (large, 15.0)):
        assert [p["unit"] for p in props] == ["m2/g", "cm3/g", "1"]
        for p in props:
            assert app.resource("pore://properties/" + p["property_id"]) == p
            prov = app.resource("pore://calculations/" + p["calculation_id"])["provenance"]
            assert (
                prov["parameters"]["probe_radius_angstrom"]
                == p["conditions"]["probe"]["radius_angstrom"]
                == radius
            )


def test_overlap(tmp_path):
    app = App(tmp_path)
    first = next(line for line in COF.splitlines() if line.startswith("H "))
    p = first.split()
    p[1] = "He"
    p[0] = "He99"
    p[2] = str(float(p[2]) + 0.001)
    sid = insert(app, COF + "\n" + " ".join(p) + "\n")
    report = call(app, "inspect_structure", structure_model_id=sid)["report"]
    assert "SHORT_CONTACT" in [x["code"] for x in report["issues"]]
    call(
        app, "pore_geometry", "VALIDATION_FAILED", structure_model_id=sid, structure_policy="as_is"
    )


def test_l0_09_arrays(tmp_path, monkeypatch):
    app = App(tmp_path)
    sid = insert(app, COF)
    kw = dict(structure_model_id=sid)
    call(app, "inspect_structure", **kw)
    peaks = [{"two_theta_deg": i / 1000, "relative_intensity": i % 100} for i in range(20000)]
    monkeypatch.setattr(eng, "worker", lambda *a, **k: dict(result=peaks))
    p = call(app, "simulate_pxrd", **kw, wavelength_angstrom=1.5, two_theta_range=[0, 30])
    assert p["truncated"] and p["total_count"] == len(peaks) and p["returned_count"] == 10
    assert p["peaks"] == peaks[:10] and app.resource(p["resource_uri"])["peaks"] == peaks
    values = [i / 70000 for i in range(30000)]
    rows = [[i * 0.1, 1, 0, v] for i, v in enumerate(values)]
    monkeypatch.setattr(
        eng,
        "geometry",
        lambda *a: ({}, [("geometric_pore_size_distribution", values, "1/angstrom")], rows),
    )
    q = call(app, "pore_size_distribution", **kw, probe={"name": "sphere", "radius_angstrom": 1})
    assert q["truncated"] and q["total_count"] == len(rows) and q["returned_count"] == 10
    assert (
        q["properties"][0]["value"] == values[:10]
        and app.resource(q["resource_uri"])["rows"] == rows
    )
    assert app.resource("pore://properties/" + q["properties"][0]["property_id"])["value"] == values


@pytest.mark.skipif(not os.getenv("POROUS_RUN"), reason="Run bash scripts/verify.sh for live integration")
def test_adk_all_core():
    adk = json.loads((E / "adk.json").read_text())
    trace = adk["core"]["trace"]
    assert set(CORE) == {"health_check"} | {entry["tool"] for entry in trace}
    for row in trace:
        n = row["tool"]
        V(TOOLS[n]["inputSchema"]).validate(row["arguments"])
        assert not row["response"]["isError"] and row["response"]["content"][0]["text"]
        V(TOOLS[n]["outputSchema"]).validate(row["response"]["structuredContent"])
    for i, family in enumerate(("mof", "cof")):
        steps = trace[4 * i : 4 * i + 4]
        assert [r["tool"] for r in steps] == [
            "register_structure",
            "inspect_structure",
            "pore_geometry",
            "identify_material",
        ]

        def compare(step):
            row = steps[step]
            ref = json.loads((E / f"{family}-{row['tool']}.json").read_text())
            assert ref["arguments"] == row["arguments"]
            return ref["response"]["structuredContent"], row["response"]["structuredContent"]

        a, b = compare(0)
        assert a["structure_model"]["content_hash"] == b["structure_model"]["content_hash"]
        a, b = compare(1)
        assert a["report"] == b["report"]
        a, b = compare(2)
        assert [(p["value"], p["unit"]) for p in a["properties"]] == [
            (p["value"], p["unit"]) for p in b["properties"]
        ]
        assert a["channels"] == b["channels"]
        a, b = compare(3)
        assert a["material"]["identifiers"] == b["material"]["identifiers"]
        if family == "cof":
            assert a["identification"]["pairs"] == b["identification"]["pairs"]


@pytest.mark.skipif(not os.getenv("POROUS_RUN"), reason="Run bash scripts/verify.sh for live integration")
def test_l0_08_stdio_evidence():
    data = json.loads((E / "guards.json").read_text())
    assert data["executions"] == 1
    assert len(data["events"][1]["response"]["result"]["tools"]) == 12
    codes = [
        x["response"]["result"].get("structuredContent", {}).get("code") for x in data["events"]
    ]
    assert [c for c in codes if c] == [
        "INVALID_ARGUMENT",
        "CONFIRMATION_REQUIRED",
        "CONFIRMATION_REQUIRED",
        "JOB_EXPIRED",
    ]
