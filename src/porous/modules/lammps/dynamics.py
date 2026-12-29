"""Generate fixed commands only. Store unwrapped trajectories and physical units."""

import numpy as np

from porous.core.artifacts import read
from porous.core.jobs import plan_job
from porous.modules.engines import require


def prepare(app, a, task):
    m = read(app, a["model_uri"], "lammps_model")
    require(a["reviewed"], "Review force field, mapping, cutoff and charge model.")
    rigid = m["rigid"]
    require(not rigid or m["species"], "A frozen host needs mobile guests.")
    params = dict(a, structure_model_id=m["structure_model_id"], cells=m["cells"])
    if task == "dynamics":
        require(not rigid or len(m["species"]) > 1, "Need at least two mobile particles.")
        require(
            (a["ensemble"] == "npt") == ("pressure_atm" in a)
            and not (rigid and a["ensemble"] == "npt"),
            "Pressure is only for NPT with a flexible host.",
        )
        require(
            a["steps"] % a["sample_every"] == 0 and a["equilibration"] % a["sample_every"] == 0,
            "Use whole sampling intervals.",
        )
        require(
            (1 + a["steps"] // a["sample_every"]) * (len(m["species"]) or m["host_atoms"])
            <= 500000,
            "Too many stored coordinates.",
            "RESOURCE_EXHAUSTED",
        )
    elif task == "relaxation":
        require(
            not rigid and (a["cell"] == "fixed") == ("pressure_atm" not in a),
            "Relax a flexible model. Supply pressure only for variable cells.",
        )
    return plan_job(
        app,
        "lammps_" + task,
        params,
        dict(model=m, task=task, args=a),
        [
            "real units, 3D periodic, arithmetic sigma, geometric epsilon",
            "No tail correction. Non-reactive model.",
            m["source"],
        ],
    )


def materialize(app, folder, bundle):
    m, a, task = (bundle[k] for k in ("model", "args", "task"))
    pair = "lj/cut/coul/long" if m["coulomb"] else "lj/cut"
    script = [
        "units real",
        "atom_style full",
        "boundary p p p",
        f"pair_style {pair} {m['cutoff']}",
        "pair_modify mix arithmetic",
        "special_bonds lj/coul 0 0 0.5",
    ]
    script += [f"{k}_style {v}" for k, v in m["styles"].items()]
    script += [
        "read_data model.data",
        "neighbor 2 bin",
        "neigh_modify delay 0 every 1 check yes",
        f"group host id 1:{m['host_atoms']}",
        "group guest subtract all host",
    ]
    if m["rigid"] and not m["coulomb"]:
        script += ["neigh_modify exclude group host host"]
    if m["coulomb"]:
        script += ["kspace_style pppm 1.0e-5"]
    group = "guest" if m["rigid"] else "all"
    if m["rigid"]:
        script += ["fix hold host setforce 0 0 0"]
    script += [
        "compute mobile " + group + " temp",
        "thermo_style custom step temp pe etotal press vol lx ly lz pxx pyy pzz pyz pxz pxy fmax",
        "thermo_modify temp mobile lost error",
        "thermo " + str(a.get("sample_every", 50)),
    ]
    if task == "dynamics":
        temp, dt, e = a["temperature_k"], a["step_fs"], a["ensemble"]
        require(
            group != "guest" or len(m["species"]) > 1,
            "Thermostat requires at least two mobile particles.",
        )
        fix = f"fix integrator {group} {e}"
        if e != "nve":
            fix += f" temp {temp} {temp} {100 * dt}"
        if e == "npt":
            fix += f" iso {a['pressure_atm']} {a['pressure_atm']} {1000 * dt}"
        sample = "guest" if m["species"] else "all"
        script += [
            f"timestep {dt}",
            f"velocity {group} create {temp} {a['seed']} mom yes rot no dist gaussian",
            fix,
            f"run {a['equilibration']}",
            "reset_timestep 0",
            f"dump frames {sample} custom {a['sample_every']} frames.dat id mol type xu yu zu",
            "dump_modify frames sort id",
            f"run {a['steps']}",
        ]
    else:
        if a.get("cell", "fixed") != "fixed":
            script += [f"fix relax all box/relax {a['cell']} {a['pressure_atm']} vmax 0.001"]
        script += [
            "min_style cg",
            f"minimize 0 {a['force_tolerance']} {a['steps']} {10 * a['steps']}",
        ]
    script += ["write_data final.data"]
    (folder / "model.data").write_text(m["data"])
    (folder / "run.in").write_text("\n".join(script) + "\n")
    return ["-in", "run.in", "-log", "none"]


def collect(app, folder, bundle):
    m, a = bundle["model"], bundle["args"]
    log = (folder / "engine.log").read_text()
    rows = []
    for line in log.splitlines():
        if line.strip().startswith("Step "):
            rows = []
        elif len(line.split()) == 16 and line.split()[0].isdigit():
            rows.append(list(map(float, line.split())))
    require(rows and np.isfinite(rows).all(), "Missing finite thermo series.")
    final = (folder / "final.data").read_text()
    header = {
        line.split()[-1]: line.split()
        for line in final.splitlines()
        if line.split() and line.split()[-1] in ("xhi", "yhi", "zhi", "yz")
    }
    cell = np.diag([float(header[k][1]) - float(header[k][0]) for k in ("xhi", "yhi", "zhi")])
    if "yz" in header:
        cell[1, 0], cell[2, 0], cell[2, 1] = map(float, header["yz"][:3])
    out = dict(
        final_cell_A=cell.tolist(),
        thermo_uri=app.save(
            dict(
                kind="thermo",
                columns="step T_K pe_kcal_mol etotal_kcal_mol P_atm V_A3 lx ly lz pxx pyy pzz pyz pxz pxy fmax",
                rows=rows,
                args=a,
            )
        ),
        last=rows[-1],
        final_data_uri=app.save(dict(data=final)),
        warnings=[l for l in log.splitlines() if l.startswith("WARNING")][:8],
    )
    if bundle["task"] != "dynamics":
        criterion = next(
            (l.strip() for l in log.splitlines() if "Stopping criterion" in l), "unknown"
        )
        out.update(
            stopping=criterion,
            force_max_kcal_mol_A=rows[-1][-1],
            force_converged="force tolerance" in criterion.lower()
            and rows[-1][-1] <= a["force_tolerance"],
            pressure_residual_atm=rows[-1][4] - a["pressure_atm"] if "pressure_atm" in a else None,
        )
        if "pressure_atm" in a:
            out["stress_residual_atm"] = [p - a["pressure_atm"] for p in rows[-1][9:12]] + rows[-1][
                12:15
            ]
        if (
            out["force_converged"]
            and min(1 / np.linalg.norm(np.linalg.inv(cell), axis=0)) >= 2 * m["cutoff"]
        ):
            out["relaxed_model_uri"] = app.save(
                dict(
                    m,
                    cell=cell.tolist(),
                    data=final,
                    parent=a["model_uri"],
                    review="Verify stress residuals and retained topology before MD.",
                )
            )
        return out
    frames, ids = [], None
    with (folder / "frames.dat").open() as f:
        while f.readline():
            t = int(f.readline())
            require(t == len(frames) * a["sample_every"], "Missing frames.")
            f.readline()
            n = int(f.readline())
            for _ in range(5):
                f.readline()
            data = [f.readline().split() for _ in range(n)]
            current = [r[:3] for r in data]
            require(ids is None or current == ids, "Particle IDs changed.")
            ids = current
            frames.append([list(map(float, r[3:])) for r in data])
    require(t == a["steps"] and np.isfinite(frames).all(), "Truncated trajectory.")
    out["trajectory_uri"] = app.save(
        dict(
            kind="trajectory",
            frames=frames,
            ids=ids,
            species=m["species"],
            cell=m["cell"],
            args=a,
            rigid=m["rigid"],
            interval_ps=a["sample_every"] * a["step_fs"] / 1000,
        )
    )
    return out
