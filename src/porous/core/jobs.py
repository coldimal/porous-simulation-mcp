"""Bind only allowlisted local calculations to the existing confirmation gate."""

from porous.core.capabilities import capability, executable, fingerprint
from porous.core.registry import AI
from porous.modules.engines import Fault, require
from porous.modules.util.common import digest, dump

LOCAL = {
    **{name + "_generate": name for name in AI},
    "lammps_minimize": "lammps",
    "lammps_relaxation": "lammps",
    "lammps_dynamics": "lammps",
    "bader_partition": "bader",
}


def review(plan):
    if plan["task"] in LOCAL:
        return dict(
            status="exploratory",
            limits=plan["limits"],
            warning="Verify model applicability and convergence independently.",
        )
    from porous.workflows.scientific_review import review_plan

    return review_plan(plan)


def plan_job(app, task, parameters, bundle, limits):
    from porous.modules.util.comm import prepare

    name = LOCAL[task]
    info = capability(name)
    require(info["execute"], info.get("reason", "Engine unavailable"), "CAPABILITY_UNAVAILABLE")
    plan = dict(
        engine=dict(name=name, version=info["version"]),
        parameters=parameters,
        input_uri=app.save(bundle),
        executable_sha256=fingerprint(name),
        template=None,
        unit_cells=parameters.get("cells", [1, 1, 1]),
        limits=limits,
        budget=dict(max_engine_seconds=parameters.get("timeout_s", 90), processes=1),
        stages=[dict(id="local", method=task, depends_on=[])],
    )
    return prepare(app, {}, task, (plan, {}))


def execute(app, jid, plan, bundle):
    from porous.modules.util.worker import persist, run_cli

    name = LOCAL[plan["task"]]
    require(
        name == plan["engine"]["name"]
        and fingerprint(name) == plan["executable_sha256"]
        and digest(dump(bundle).encode()) == plan["input_uri"].split("/")[-1],
        "Prepared files or executable changed.",
    )
    folder = app.base / jid
    folder.mkdir()
    result = app.get("result_" + jid, "result")
    step = result["steps"][0]
    step.update(state="running")
    if not persist(app, jid, result, "Preparing " + name, 0.1):
        return
    try:
        if name in AI:
            from porous.modules.design.inference import collect, materialize
        elif name == "lammps":
            from porous.modules.lammps.dynamics import collect, materialize
        else:
            from porous.modules.bader.partition import collect, materialize
        args = materialize(app, folder, bundle)
        require(app.get(jid, "job")["state"] == "running", "Job cancelled.")
        command = args if name in AI else [executable(name), *args]
        try:
            run_cli(app, jid, folder, plan["budget"]["max_engine_seconds"], command)
        except Fault as exc:
            if name not in AI or exc.data["code"] not in ("ENGINE_FAILED", "ENGINE_TIMEOUT"):
                raise
            # Recover completed samples without changing the failed job's state.
            step.update(state="failed", reason=str(exc)[:300], result=collect(app, folder, bundle))
        else:
            step.update(result=collect(app, folder, bundle), state="succeeded")
            if name in AI and step["result"]["failed"]:
                step.update(
                    state="failed", reason="Incomplete batch. Inspect samples_uri for per-sample results."
                )
    except Exception as exc:
        step.update(state="failed", reason=str(exc)[:300])
    log = folder / "engine.log"
    if log.exists():
        step["raw_uri"] = app.save(dict(log=log.read_text(errors="replace")[-65536:]))
    persist(app, jid, result, "Finished", 1, final=True)
