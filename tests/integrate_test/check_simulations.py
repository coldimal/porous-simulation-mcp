"""Check a verify_simulations run directly against RASPA text and self MSD tables."""

import argparse
import hashlib
import json
import math
import re
import statistics
import xml.etree.ElementTree as ET
from pathlib import Path


def check(root):
    def read(name):
        return json.loads((root / (name + ".json")).read_text())

    def folder(job, step):
        return root / ".porous" / job["job"]["calculation_id"] / step["id"]

    def output(job, step):
        assert step["state"] == "succeeded", step
        (f,) = list((folder(job, step) / "output").glob("output*.txt"))
        raw = f.read_bytes()
        assert hashlib.sha256(raw).hexdigest() == step["sha256"]
        return raw.decode()

    report = {}
    charges = read("assign_charges")["steps"][0]["result"]
    assert charges["sites"] == 192 and abs(charges["total_charge_e"]) < charges["tolerance_e"]
    report["charge_e"] = charges["total_charge_e"]
    for name in ("gcmc", "cof_result"):
        job = read(name)
        values = []
        for step in job["steps"]:
            raw = output(job, step)
            (line,) = [
                l
                for l in raw.splitlines()
                if "Abs. loading average" in l and "[mol/kg-framework]" in l
            ]
            values.append(float(line.split()[3]))
        assert values == [p["loading"] for p in job["datasets"][0]["points"]]
        report[name + "_mmol_g"] = values
    for name in ("mixture", "reversed"):
        job = read(name)
        (step,) = job["steps"]
        raw = output(job, step)
        q = {}
        for line in raw.splitlines():
            gas = re.fullmatch(r"Component [0-9]+ \((.*)\)", line)
            if gas:
                species = gas[1]
            if "Abs. loading average" in line and "[mol/kg-framework]" in line:
                assert species not in q
                q[species] = float(line.split()[3])
        ratio = 3 * q["CO2"] / q["methane"]
        assert math.isclose(ratio, step["result"]["selectivity"]["value"], rel_tol=1e-10)
        report[name] = dict(loadings_mmol_g=q, selectivity=ratio)
    job = read("henry")
    k = {}
    for step in job["steps"]:
        raw = output(job, step)
        (value,) = [
            l.split()[3]
            for l in raw.splitlines()
            if "Average Henry coefficient:" in l and "[mol/kg/Pa]" in l
        ]
        k[step["id"]] = float(value)
        assert k[step["id"]] == step["result"]["henry"]["value"]
    qst = 8.314462618e-3 * (math.log(k["cold"]) - math.log(k["hot"])) / (1 / 285 - 1 / 315)
    assert math.isclose(qst, job["steps"][0]["result"]["qst_zero"]["value"], rel_tol=1e-8)
    report.update(henry_mol_kg_Pa=k, heat_kJ_mol=qst)
    for kind in ("psd", "iso"):
        ET.parse(root / (kind + ".svg"))
        table = read(kind + "-table")["rows"]
        if kind == "iso":
            assert [row[1] for row in table] == report["cof_result_mmol_g"]
        else:
            source = next((root / ".porous").glob("cal_*/out.psd"))
            rows = [
                line.split()
                for line in source.read_text().split("Derivative_dist")[1].splitlines()
                if line.strip()
            ]
            assert [(float(x[0]), float(x[3])) for x in rows] == [(x[0], x[1]) for x in table]
        report[kind + "_points"] = len(table)
    md = read("diffusion")
    ds = []
    for step in md["steps"]:
        output(md, step)
        path = folder(md, step)
        (f,) = list((path / "msd").glob("msd_self_*.txt"))
        data = [
            line.split() for line in f.read_text().splitlines() if line and not line.startswith("#")
        ]
        pairs = [
            (float(v[0]), float(v[1]))
            for v in data
            if 5 <= float(v[0]) <= 20 and int(v[-1][:-1]) >= 30
        ]
        d = statistics.linear_regression(*zip(*pairs)).slope / 6 * 1e-8
        assert math.isclose(d, step["result"]["diffusion"]["value"], rel_tol=1e-10)
        assert (path / "movies/movie.s0.pdb").stat().st_size > 0
        ds.append(d)
    assert len(ds) == 2
    agg = md["steps"][0]["result"]["aggregate"]
    assert math.isclose(agg["standard_error"], statistics.stdev(ds) / math.sqrt(2), rel_tol=1e-9)
    report.update(diffusion_replicas_m2_s=ds, aggregate=agg)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("run", type=Path)
    root = ap.parse_args().run
    print(json.dumps(check(root), indent=2))
