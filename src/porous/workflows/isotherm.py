"""Aggregate only validated points of one confirmed job, keeping missing values explicit."""

from math import hypot

from porous.modules.gcmc import pascal
from porous.modules.util.common import newid


def capacity(steps, pressures, kind, independent):
    low, high = map(pascal, pressures)
    by_pressure = {s.get("pressure_pa"): s for s in steps}
    a, b = by_pressure[low], by_pressure[high]
    out = dict(
        point_ids=[a["id"], b["id"]],
        pressures_pa=[low, high],
        unit="mmol/g",
        method="high minus low",
        loading_kind=kind,
    )
    if any(kind not in s.get("result", {}) for s in (a, b)):
        return dict(
            **out, unavailable="Required pressure or loading unavailable. No interpolation."
        )
    x, y = [s["result"][kind]["mmol/g"] for s in (a, b)]
    uncertainty = dict(type="unknown", reason="Sequential point covariance unknown.")
    if independent:
        uncertainty = dict(
            type="approximate_ci95",
            value=hypot(x["uncertainty"]["value"], y["uncertainty"]["value"]),
            basis="Independent block estimates, conditional on the same helium input.",
        )
    return dict(
        **out,
        value=y["value"] - x["value"],
        point_values=[x["value"], y["value"]],
        uncertainty=uncertainty,
    )


def collect(app, job, result):
    prov = result["provenance"]
    p = prov["parameters"]["parameters"]
    sid = p["structure_model_id"]
    material = app.get(sid, "structure_model")["material_id"]
    prov["parameters"]["outputs"] = [
        {
            key: s[key]
            for key in (
                "id",
                "input_uri",
                "raw_uri",
                "source_job_id",
                "restart_uri",
                "sha256",
                "state",
            )
            if key in s
        }
        for s in result["steps"]
    ]
    calculation = app.get(job["calculation_id"], "calculation")
    calculation["provenance"] = prov
    app.put(job["calculation_id"], "calculation", calculation)
    result.update(properties=[], datasets=[], capacity={})
    for s in result["steps"]:
        if "result" not in s:
            continue
        data = s["result"]
        conditions = dict(
            temperature_k=data["conditions"]["temperature_k"],
            adsorbates=[dict(name=data["conditions"]["adsorbate"], mole_fraction=1.0)],
        )
        if "pressure_pa" in s:
            conditions["pressure"] = dict(value=s["pressure_pa"], unit="Pa")
        for key, name in [
            ("helium", "helium_void_fraction"),
            ("qst", "isosteric_heat"),
            ("interaction", "framework_molecule_energy_per_simulation_box"),
        ]:
            item = data.get(key, {})
            if "value" not in item:
                continue
            pid = newid("prp")
            prop = dict(
                property_id=pid,
                name=name,
                material_id=material,
                structure_model_id=sid,
                calculation_id=job["calculation_id"],
                method=item.get("method", s["method"]),
                unit=item["unit"],
                value=item["value"],
                uncertainty=item["uncertainty"],
                conditions=conditions,
                provenance=prov,
            )
            result["properties"].append(app.put(pid, "property", prop))
    for kind in ("absolute", "excess"):
        if p.get("loading_kind") not in ("both", kind):
            continue
        if "capacity" in p:
            result["capacity"][kind] = capacity(
                result["steps"], p["capacity"], kind, p["mode"] == "independent"
            )
        points = []
        for s in result["steps"]:
            if kind in s.get("result", {}):
                measurement = s["result"][kind]["mmol/g"]
                points.append(
                    dict(
                        pressure=s["pressure_pa"],
                        loading=measurement["value"],
                        loading_uncertainty=measurement["uncertainty"]["value"],
                    )
                )
        if points:
            key = newid("iso")
            dataset = dict(
                isotherm_dataset_id=key,
                material_id=material,
                structure_model_id=sid,
                source="simulation",
                loading_kind=kind,
                loading_unit="mmol/g",
                pressure_unit="Pa",
                temperature_k=p["conditions"]["temperature_k"],
                adsorbate=p["conditions"]["adsorbates"][0]["name"],
                points=points,
                created_at=app.now(),
                provenance=prov,
            )
            result["datasets"].append(app.put(key, "isotherm_dataset", dataset))


def points(p, cells, gas, void):
    from porous.modules.gcmc import simulation

    steps = []
    for i, pressure in enumerate(map(pascal, p.get("pressures", [])), 1):
        sim = simulation(p, cells, gas, i, pressure, void)
        steps.append(
            dict(
                id=f"p{i}",
                pressure_pa=pressure,
                method="GCMC",
                simulation=sim,
                depends_on=[f"p{i - 1}"] if i > 1 and p["mode"] == "sequential" else [],
                excess_requires="he" if "helium" in p else None,
            )
        )
    return steps
