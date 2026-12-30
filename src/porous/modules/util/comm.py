"""Persistent confirmation gate. All state transitions serialize through SQLite."""

import json
import subprocess
import sys
import threading
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from porous import __version__
from porous.modules.catalog import available, binary
from porous.modules.engines import Fault, require
from porous.modules.util.common import digest, dump, iso, newid, token

ACTIVE = {"queued", "running"}
TERMINAL = {"succeeded", "failed", "cancelled", "expired"}


@contextmanager
def lock(app):
    app.db.execute("begin immediate")
    try:
        yield
        app.db.commit()
    except BaseException:
        app.db.rollback()
        raise


def save(app, j, state, message, progress=0):
    j.update(state=state, updated_at=app.now(), progress=dict(message=message, fraction=progress))
    app.put(j["job_id"], "job", j)
    cal = app.get(j["calculation_id"], "calculation")
    cal["status"] = "cancelled" if state == "expired" else state
    if state in TERMINAL:
        cal["finished_at"] = app.now()
    app.put(j["calculation_id"], "calculation", cal)


def refresh(app, j):
    now = app.clock()
    if j["state"] == "prepared" and now >= datetime.fromisoformat(j["expires_at"]).timestamp():
        save(app, j, "expired", "Prepare a new job. Approval expired.")
    elif j["state"] in ACTIVE and now - datetime.fromisoformat(j["updated_at"]).timestamp() > 120:
        save(app, j, "failed", "Worker heartbeat lost. Inspect the run before preparing again.")
    return j


def snapshot(j, plan):
    return token(
        [j["job_id"], j["calculation_id"], j["expires_at"], j["confirmation"]["summary"], plan]
    )


def prepare(app, args, task, prepared):
    plan, cache = prepared
    plan.update(task=task, protocol_version="0.3")
    from porous.core.jobs import LOCAL
    from porous.core.jobs import review as review_plan

    plan["scientific_review"] = review_plan(plan)
    key = token(plan)
    with lock(app):
        if "replace_job_id" in args:
            old = refresh(app, app.get(args["replace_job_id"], "job"))
            require(
                old.get("engine", "raspa3") == LOCAL.get(task, "raspa3"),
                "Different engine profile.",
                "CONFLICT",
            )
            require(old["state"] == "prepared", "Only prepared jobs can be replaced.", "CONFLICT")
            save(app, old, "cancelled", "Superseded by revised parameters.")
        row = app.db.execute(
            "select data from objects where kind='job' and json_extract(data,'$.idempotency_key')=? order by rowid desc limit 1",
            (key,),
        ).fetchone()
        if row:
            old = refresh(app, json.loads(row[0]))
            if old["state"] in {"prepared", *ACTIVE}:
                return dict(job=old, plan=plan, confirmation_token=snapshot(old, plan))
        now = app.clock()
        jid, cid = newid("job"), newid("cal")
        p = plan["parameters"]
        summary = dump(
            dict(
                scientific_review=plan["scientific_review"],
                parameters=p,
                budget=plan["budget"],
                inputs=plan["input_uri"],
                engine=plan["engine"],
                cells=plan["unit_cells"],
                template=plan["template"],
            )
        )
        j = dict(
            job_id=jid,
            calculation_id=cid,
            **({} if task == "assign_charges" else dict(engine=LOCAL.get(task, "raspa3"))),
            state="prepared",
            prepared_at=iso(now),
            created_at=iso(now),
            updated_at=iso(now),
            expires_at=iso(now + 86400),
            idempotency_key=key,
            resources=plan.get("resources", dict(backend="local_cpu", gpu_required=False)),
            confirmation=dict(required=True, confirmed=False, summary=summary),
        )
        proof = snapshot(j, plan)
        meta = dict(plan=plan, cache=cache, confirmation_token=proof)
        app.put("plan_" + jid, "plan", meta)
        app.put(jid, "job", j)
        provenance = dict(
            engine=plan["engine"],
            profile=LOCAL.get(task, "adsorption"),
            parameters=plan,
            input_hashes=[
                "sha256:" + plan["input_uri"].split("/")[-1],
                *(["sha256:" + p["structure_model_id"][4:]] if "structure_model_id" in p else []),
            ],
            created_at=iso(now),
            server_version=__version__,
            protocol_version="0.3",
        )
        if plan["template"]:
            provenance["template"] = plan["template"]
        app.put(
            cid,
            "calculation",
            dict(
                calculation_id=cid,
                calculation_type="structure_generation" if task in ("mofflow2_generate","mofdiff_generate") else task,
                **({"structure_model_id": p["structure_model_id"]} if "structure_model_id" in p else {}),
                status="prepared",
                created_at=iso(now),
                provenance=provenance,
            ),
        )
        steps = [dict(**s, state="pending") for s in plan["stages"]]
        app.put("result_" + jid, "result", dict(steps=steps, provenance=provenance))
        return dict(job=j, plan=plan, confirmation_token=proof)


def launch(app, jid):
    package_root = Path(__file__).resolve().parents[3]
    cmd = [
        sys.executable,
        "-c",
        "import sys; sys.path.insert(0,sys.argv[1]); from porous.modules.util.worker import main; main(*sys.argv[2:])",
        str(package_root),
        str(app.root),
        jid,
    ]
    with (app.base / (jid + ".log")).open("xb") as log:
        child = subprocess.Popen(
            cmd,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=log,
            start_new_session=True,
            close_fds=True,
        )
    threading.Thread(target=child.wait, daemon=True).start()


def manage(app, name, args):
    jid = args["job_id"]
    with lock(app):
        j = refresh(app, app.get(jid, "job"))
        engine = j.get("engine", "raspa3")
        require(
            engine in app.packages or (engine == "raspa3" and app.adsorption),
            "Enable the original job profile.",
            "CAPABILITY_UNAVAILABLE",
        )
        result = app.get("result_" + jid, "result")
        if name == "get_job_status":
            return dict(
                job=j,
                steps=[{k: v for k, v in s.items() if k != "result"} for s in result["steps"]],
            )
        if name == "get_job_result":
            if "direction" in args:
                from ..raspa3.mixture import selectivity

                steps = [
                    step
                    for step in result["steps"]
                    if "components" in step.get("result", {})
                    and step.get("state") in ("succeeded", "partial")
                ]
                require(len(steps) == 1, "Need one verified mixture point.", "VALIDATION_FAILED")
                step = steps[0]
                values = step["result"]["components"]
                require(
                    set(args["direction"]) <= values.keys(), "Unknown gas in requested direction."
                )
                # Recompute only in the response. Preserve the original job and its requested ratio.
                step["result"]["selectivity"] = dict(
                    selectivity(values, args["direction"]),
                    source_job_id=jid,
                    resource_uri=step["raw_uri"],
                )
            return dict(job=j, **result)
        if name == "cancel_job":
            require(
                j["state"] in ACTIVE | {"prepared"}, "Terminal job cannot be cancelled.", "CONFLICT"
            )
            for step in result["steps"]:
                if step["state"] in ("running", "pending"):
                    step.update(state="cancelled", reason="Cancelled by client.")
            app.put("result_" + jid, "result", result)
            save(app, j, "cancelled", "Cancellation requested. No more steps will start.")
            return dict(job=j)
        if j["state"] != "expired":
            meta = app.get("plan_" + jid, "plan")
            plan = meta["plan"]
            require(
                args["confirmed"]
                and args["confirmation_token"] == meta["confirmation_token"] == snapshot(j, plan)
                and token(plan) == j["idempotency_key"],
                "Confirm this exact prepared plan.",
                "CONFIRMATION_REQUIRED",
                "Review the parameters and budget, then submit the matching token.",
            )
            if j["state"] != "prepared":
                require(j["confirmation"]["confirmed"], "Prepare a new job.", "CONFLICT")
                return dict(job=j, already_submitted=True)
            require(
                plan.get("protocol_version") == "0.3",
                "Prepare again using protocol 0.3.",
                "CONFIRMATION_REQUIRED",
            )
            from porous.core.jobs import LOCAL
            from porous.core.jobs import review as review_plan

            require(
                plan.get("scientific_review") == review_plan(plan),
                "Scientific review changed or missing. Prepare again.",
                "CONFIRMATION_REQUIRED",
            )
            from porous.core.capabilities import fingerprint

            from ..charges import eqeq_info

            require(LOCAL.get(plan["task"], "raspa3") == engine, "Unexpected job type.")
            current = (
                fingerprint(engine)
                if engine in LOCAL.values()
                else (
                    eqeq_info()[1]
                    if plan["task"] == "assign_charges"
                    else (available() and digest(binary().read_bytes()))
                )
            )
            require(
                current == plan["executable_sha256"],
                "Backend unavailable or changed. Prepare again.",
                "CAPABILITY_UNAVAILABLE",
            )
            require(
                digest(dump(app.resource(plan["input_uri"])).encode())
                == plan["input_uri"].split("/")[-1],
                "Prepared inputs changed.",
                "CONFIRMATION_REQUIRED",
            )
            app.db.execute("insert into executions values(?)", (jid,))
            j["confirmation"]["confirmed"] = True
            save(app, j, "queued", "Waiting for local worker")
    if j["state"] == "expired":
        raise Fault("JOB_EXPIRED", "Prepare again. The 24 hour approval window expired.")
    try:
        launch(app, jid)
    except OSError:
        with lock(app):
            j = app.get(jid, "job")
            if j["state"] == "queued":
                save(app, j, "failed", "Cannot launch the local worker.")
    return dict(job=j, already_submitted=False)
