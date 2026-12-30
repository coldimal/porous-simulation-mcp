"""A local worker independent of the stdio session. No shell or caller-supplied command."""

import json
import os
import subprocess
import time
import traceback

from porous.modules.catalog import binary
from porous.modules.engines import Fault
from porous.modules.raspa3.import_raspa3_output import must, parse, verify
from porous.modules.util.comm import ACTIVE, lock, save
from porous.modules.util.common import digest, dump, ensure_finite
from porous.workflows.isotherm import collect


def run_cli(app, jid, path, timeout, command=None):
    with (path / "engine.log").open("xb") as log:
        child = subprocess.Popen(
            command or [binary()],
            cwd=path,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
            env={**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1"},
        )
        start = heartbeat = time.monotonic()
        try:
            (path / "pid").write_text(str(child.pid))
            while child.poll() is None:
                if time.monotonic() - start > timeout:
                    raise Fault("ENGINE_TIMEOUT", "Per-step time limit reached.")
                j = app.get(jid, "job")
                if j["state"] not in ACTIVE:
                    raise Fault("CONFLICT", "Job stopped.")
                if time.monotonic() - heartbeat > 15:
                    with lock(app):
                        j = app.get(jid, "job")
                        if j["state"] in ACTIVE:
                            j["updated_at"] = app.now()
                            app.put(jid, "job", j)
                    heartbeat = time.monotonic()
                time.sleep(0.2)
            if child.returncode:
                raise Fault("ENGINE_FAILED", f"Engine exit {child.returncode}. See engine.log.")
        finally:
            if child.poll() is None:
                if os.name == "posix":
                    import signal
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                else:
                    child.kill()
            child.wait()


def compute(app, jid, path, bundle, sim, step, timeout, previous):
    path.mkdir()
    if "RestartFileName" in sim["Systems"][0]:
        must(previous is not None, "No verified coordinate restart.")
        (path / "previous.json").write_text(dump(previous))
    for filename in ["framework.cif", "force_field.json"] + [
        c["Name"] + ".json" for c in sim["Components"]
    ]:
        data = bundle["files"][filename]
        (path / filename).write_text(data if isinstance(data, str) else dump(data))
    (path / "simulation.json").write_text(dump(sim))
    step["input_uri"] = app.save(sim)
    run_cli(app, jid, path, timeout)
    outputs = list((path / "output").glob("output*.txt"))
    must(len(outputs) == 1, "Missing or ambiguous output")
    raw = outputs[0].read_text()
    step.update(raw_uri=app.save(dict(text=raw)), sha256=digest(raw.encode()))
    from ..registry import ADAPTERS

    if step["method"] in ADAPTERS:
        data = ADAPTERS[step["method"]].parse(raw, sim, path, bundle["options"], app)
    else:
        data = parse(raw)
    verify(raw, data, sim, bundle["site_check"])
    ensure_finite(data)
    step.update(state="succeeded", result=data)
    return data


def coordinates(path, gas, atom_count):
    files = list((path / "output").glob("restart*.json"))
    must(len(files) == 1, "Missing coordinate snapshot")
    coords = json.loads(files[0].read_text())
    ensure_finite(coords)
    must(
        isinstance(coords, dict)
        and set(coords) == {gas}
        and isinstance(coords[gas], list)
        and len(coords[gas]) % atom_count == 0
        and all(
            isinstance(row, list) and len(row) == 3 and all(type(x) in (float, int) for x in row)
            for row in coords[gas]
        ),
        "Invalid final configuration",
    )
    return coords


def persist(app, jid, result, message, fraction, final=False):
    with lock(app):
        j = app.get(jid, "job")
        if j["state"] not in ACTIVE:
            return False
        state = "running"
        if final:
            task = result["provenance"]["parameters"]["task"]
            if task in ("gcmc", "gcmc_isotherm", "void_fraction"):
                collect(app, j, result)
            else:
                from ..registry import ADAPTERS

                for adapter in ADAPTERS.values():
                    if adapter.TASK == task and hasattr(adapter, "finalize"):
                        adapter.finalize(result)
                result["provenance"]["parameters"]["outputs"] = [
                    {
                        k: v
                        for k, v in step.items()
                        if k.endswith("_uri") or k in ("id", "state", "sha256")
                    }
                    for step in result["steps"]
                ]
                cal = app.get(j["calculation_id"], "calculation")
                cal["provenance"] = result["provenance"]
                app.put(j["calculation_id"], "calculation", cal)
            failed = [s["id"] for s in result["steps"] if s["state"] != "succeeded"]
            state = "failed" if failed else "succeeded"
            message = "Incomplete: " + ", ".join(failed) if failed else "All steps verified"
        app.put("result_" + jid, "result", result)
        save(app, j, state, message, fraction)
        return True


def run(app, jid):
    j = app.get(jid, "job")
    if j["state"] != "queued" or not j["confirmation"]["confirmed"]:
        return
    meta = app.get("plan_" + jid, "plan")
    plan = meta["plan"]
    p = plan["parameters"]
    bundle = app.resource(plan["input_uri"])
    from porous.core.jobs import LOCAL, execute
    if plan["task"] in LOCAL:
        return execute(app, jid, plan, bundle)
    if plan["task"] == "assign_charges":
        from ..charges import execute_assignment

        return execute_assignment(app, jid, plan, bundle, app.get("result_" + jid, "result"))
    must(
        digest(dump(bundle).encode()) == plan["input_uri"].split("/")[-1]
        and digest(binary().read_bytes()) == plan["executable_sha256"],
        "Bundle or executable changed",
    )
    result = app.get("result_" + jid, "result")
    root = app.base / j["calculation_id"]
    root.mkdir()
    previous = helium = None
    steps = result["steps"]
    for index, (step, spec) in enumerate(zip(steps, bundle["steps"], strict=True)):
        step["state"] = "running"
        if not persist(app, jid, result, step["id"], index / len(steps)):
            return
        sim = spec["simulation"]
        folder = root / step["id"]
        if "cached" in spec:
            helium = spec["cached"]
            step.update(
                state="succeeded",
                result=helium["result"],
                raw_uri=helium["raw_uri"],
                source_job_id=helium["job_id"],
                input_uri=helium["input_uri"],
                sha256=helium["sha256"],
            )
            continue
        if step["depends_on"] and previous is None:
            step.update(
                state="blocked", reason="No verified configuration from " + step["depends_on"][0]
            )
            continue
        if helium:
            sim["Systems"][0]["HeliumVoidFraction"] = helium["value"]
        start = time.monotonic()
        try:
            data = compute(app, jid, folder, bundle, sim, step, p["timeout_s"], previous)
            if step["id"] == "he":
                helium = dict(
                    value=data["helium"]["value"],
                    result=data,
                    raw_uri=step["raw_uri"],
                    job_id=jid,
                    input_uri=step["input_uri"],
                    sha256=step["sha256"],
                )
                app.put(meta["cache"], "helium", helium)
                continue
            from ..registry import ADAPTERS

            if step["method"] in ADAPTERS:
                if p.get("loading_kind") in ("excess", "both") and not helium:
                    step.update(state="partial", reason="Helium failed. Absolute results only.")
                continue
            if not helium or p["loading_kind"] == "absolute":
                data.pop("excess", None)
                data.pop("helium_fraction", None)
                if p["loading_kind"] != "absolute":
                    step.update(
                        state="partial",
                        reason="Helium estimate failed. Only absolute loading verified.",
                    )
            elif p["loading_kind"] == "excess":
                data.pop("absolute", None)
            if p["mode"] == "sequential" and index + 1 < len(steps):
                gas = sim["Components"][0]["Name"]
                previous = None
                previous = coordinates(
                    folder, gas, len(bundle["files"][gas + ".json"]["pseudoAtoms"])
                )
                step["restart_uri"] = app.save(previous)
        except (Fault, ValueError, KeyError, TypeError, OSError) as exc:
            previous = None
            step.update(
                state="failed",
                reason=str(exc)[:350],
                code=exc.data["code"] if isinstance(exc, Fault) else "ENGINE_FAILED",
            )
            if (folder / "engine.log").is_file():
                step["log_uri"] = app.save(
                    dict(text=(folder / "engine.log").read_text(errors="replace")[-4000:])
                )
        finally:
            step["elapsed_s"] = time.monotonic() - start
    persist(app, jid, result, "", 1, final=True)


def main(workspace, jid):
    from porous.service import App

    app = App(workspace, adsorption=True)
    try:
        run(app, jid)
    except Exception as exc:
        traceback.print_exc()
        with lock(app):
            j = app.get(jid, "job")
            if j["state"] in ACTIVE:
                save(app, j, "failed", "Worker failure: " + str(exc)[:220])
