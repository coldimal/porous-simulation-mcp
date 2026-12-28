"""Exercise job transitions in an isolated SQLite counter without starting an engine.

The counter and the job state change in the same database transaction.
"""

import json
from datetime import datetime

from porous.modules.engines import Fault, require
from porous.modules.util.common import dump, iso, newid, token


class Validation:
    def jobs(self, n, a):
        # State transition and count are committed together. No external execution path.
        t = self.clock()
        self.db.execute("begin immediate")
        try:
            if n == "prepare_calculation":
                key = token(a)
                require(a["conditions"]["adsorbates"], "Provide at least one species")
                cached = self.db.execute(
                    "select data from objects where kind='job' and json_extract(data,'$.idempotency_key')=? order by rowid desc limit 1",
                    (key,),
                ).fetchone()
                j = json.loads(cached[0]) if cached else {}
                if (
                    j.get("state") == "prepared"
                    and t >= datetime.fromisoformat(j["expires_at"]).timestamp()
                ):
                    j["state"] = "expired"
                    j["updated_at"] = iso(t)
                    self.put(j["job_id"], "job", j)
                if j.get("state") not in ("prepared", "queued", "running"):
                    jid = newid("job")
                    j = dict(
                        job_id=jid,
                        calculation_id=newid("cal"),
                        engine=a["engine"],
                        state="prepared",
                        prepared_at=iso(t),
                        expires_at=iso(t + 86400),
                        idempotency_key=key,
                        resources=dict(
                            backend="local_cpu", estimated_wall_time_s=0, gpu_required=False
                        ),
                        created_at=iso(t),
                        updated_at=iso(t),
                    )
                    j["confirmation"] = dict(
                        required=True,
                        confirmed=False,
                        summary="Validation counter only, no computation. "
                        + dump(a)
                        + " expires "
                        + j["expires_at"],
                    )
                    self.put(jid, "job", j)
                    self.put("snapshot_" + jid, "snapshot", token(j))
                return {"job": j}
            jid = a["job_id"]
            j = self.get(jid, "job")
            if j["state"] == "expired" or (
                j["state"] == "prepared"
                and t >= datetime.fromisoformat(j["expires_at"]).timestamp()
            ):
                j.update(state="expired", updated_at=iso(t))
                self.put(jid, "job", j)
                self.db.commit()
                raise Fault(
                    "JOB_EXPIRED",
                    "Confirmation window expired",
                    "Prepare again and confirm the new job.",
                )
            if j["state"] != "prepared":
                return dict(job=j, already_submitted=True)
            require(
                a.get("confirmed") and self.get("snapshot_" + jid, "snapshot") == token(j),
                "Confirmation absent or prepared data changed",
                "CONFIRMATION_REQUIRED",
                "Confirm the unchanged snapshot.",
            )
            self.db.execute("insert into executions values(?)", (jid,))
            j["confirmation"]["confirmed"] = True
            j.update(state="succeeded", updated_at=iso(t))
            self.put(jid, "job", j)
            return dict(job=j, already_submitted=False)
        except Exception:
            self.db.rollback()
            raise
        finally:
            if self.db.in_transaction:
                self.db.commit()
