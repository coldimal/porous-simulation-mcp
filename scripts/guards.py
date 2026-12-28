"""Exercise validation-only over stdio. The frozen clock lives only in this fixture."""

import json
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = Path(sys.argv[1])
events = []
prep = dict(
    engine="raspa3",
    structure_model_id="stm_Example01",
    calculation_type="widom_henry",
    conditions=dict(temperature_k=300, adsorbates=[{"name": "test"}]),
    cycles=10,
    force_field="fixture",
    charge_scheme="fixture",
)
child = """import sys,json
from pathlib import Path
sys.path.insert(0,"src")
from porous.init_mcp import handle
from porous.service import App,dump
app=App(sys.argv[1],testing=True,clock=lambda:float(Path(sys.argv[1],"clock").read_text()))
for line in sys.stdin:
    print(dump(handle(app,json.loads(line))),flush=True)
"""


def start(frozen=False):
    argv = (
        ["-c", child, d]
        if frozen
        else ["server.py", "--workspace", d, "--validation-only"]
    )
    return subprocess.Popen(
        [sys.executable, *argv], cwd=root, text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    )


def close():
    proc.stdin.close()
    assert proc.wait(timeout=20) == 0


def rpc(method, **params):
    req = dict(jsonrpc="2.0", method=method, id=len(events) + 1, params=params)
    proc.stdin.write(json.dumps(req) + "\n")
    proc.stdin.flush()
    resp = json.loads(proc.stdout.readline())
    events.append(dict(request=req, response=resp))
    assert resp["id"] == req["id"]
    return resp["result"]


def call(n, expected=None, **kwargs):
    res = rpc("tools/call", name=n, arguments=kwargs)
    x = res["structuredContent"]
    assert x.get("code") == expected and res["isError"] == bool(expected), x
    return x


with tempfile.TemporaryDirectory() as d:
    proc = start()
    try:
        rpc(
            "initialize",
            protocolVersion="2025-11-25",
            capabilities={},
            clientInfo={"name": "guard-test", "version": "1"},
        )
        assert len(rpc("tools/list")["tools"]) == 12
        assert call("health_check")["capabilities"]["validation_only"]
        call("prepare_calculation", "INVALID_ARGUMENT", **{**prep, "engine": "raspa2"})
        j = call("prepare_calculation", **prep)["job"]
        key = dict(job_id=j["job_id"])
        call("submit_job", "CONFIRMATION_REQUIRED", **key)
        call("submit_job", "CONFIRMATION_REQUIRED", confirmed=False, **key)
        first = call("submit_job", confirmed=True, **key)
        assert not first["already_submitted"]
    finally:
        close()
    proc = start()
    try:
        again = call("submit_job", confirmed=True, **key)
        assert again["already_submitted"] and again["job"] == first["job"]
    finally:
        close()
    clock = Path(d, "clock")
    clock.write_text("1000000")
    proc = start(True)
    try:
        args = {**prep, "cycles": 11}
        exp = call("prepare_calculation", **args)["job"]
        clock.write_text(str(1000000 + 86400))
        call("submit_job", "JOB_EXPIRED", confirmed=True, job_id=exp["job_id"])
        fresh = call("prepare_calculation", **args)["job"]
        assert fresh["job_id"] != exp["job_id"] and not fresh["confirmation"]["confirmed"]
    finally:
        close()
    db = sqlite3.connect(Path(d, ".porous-test", "objects.db"))
    count = db.execute("select count(*) from executions").fetchone()[0]
    assert count == 1 and not Path(d, ".porous").exists()
    db.close()
    out.write_text(
        json.dumps(
            dict(
                service="validation-only",
                executions=count,
                events=events,
                checks=[
                    "raspa2",
                    "confirmation",
                    "submit",
                    "reconnect",
                    "controlled clock at 24h",
                    "new snapshot",
                ],
            ),
            indent=2,
            ensure_ascii=False,
        )
    )
    print(len(events), "messages,", count, "counter increment, no simulation")
