"""Assemble the enabled tools and validate requests and structured results for one workspace.

App connects the protocol dispatcher to the object store and scientific adapters.
"""

import sqlite3
import sys
import time
import traceback
from pathlib import Path

from jsonschema import Draft202012Validator as Validator

from porous.core.registry import configure, translate
from porous.contracts import CORE, TOOLS
from porous.modules import engines as eng
from porous.modules.engines import Fault, require
from porous.modules.health import Health
from porous.modules.zeopp.pore_geometry import Geometry
from porous.modules.structure_check import Structures
from porous.modules.util.common import (
    LIMIT,
    SPEC,
    check,
    dump,
    ensure_finite,
    newid,
    size,
)
from porous.modules.util.store import Store
from porous.modules.util.summary import summarize
from porous.modules.util.validation import Validation

__all__ = ["App", "SPEC", "Fault", "eng", "dump", "size", "LIMIT", "CORE", "TOOLS"]


class App(Store, Structures, Geometry, Health, Validation):
    def __init__(
        self,
        workspace,
        testing=False,
        lazy=False,
        clock=time.time,
        *,
        adsorption=False,
        analysis=False,
        compat=None,
        packages=(),
    ):
        require(
            not (testing and (adsorption or analysis)),
            "Profiles are mutually exclusive",
        )
        self.adsorption = adsorption
        self.root = Path(workspace).resolve(strict=True)
        self.base = self.root / (".porous-test" if testing else ".porous")
        require(not self.base.is_symlink(), "Unsafe storage path", "PATH_NOT_ALLOWED")
        self.base.mkdir(exist_ok=True)
        self.testing = testing
        self.lazy = lazy
        self.clock = clock
        self.tools = {k: v for k, v in TOOLS.items() if testing or k in CORE}
        if adsorption:
            from porous.modules.registry import TOOLS as extra

            self.tools.update(extra)
        self.analysis = analysis
        if analysis:
            from porous.modules.analysis import TOOLS as postprocess

            self.tools.update(postprocess)
        self.handlers = {}
        configure(self, compat or ("modern" if packages else "legacy"), packages)
        if packages:
            from porous.core.registry import install
            install(self)
        self.db = sqlite3.connect(
            self.base / "objects.db", isolation_level=None, timeout=20
        )
        self.db.executescript("""CREATE TABLE IF NOT EXISTS objects(id TEXT PRIMARY KEY,kind TEXT,data TEXT);
        CREATE TABLE IF NOT EXISTS resources(id TEXT PRIMARY KEY,data TEXT);
        CREATE TABLE IF NOT EXISTS executions(id TEXT PRIMARY KEY);""")

    def run(self, n, a):
        require(n in self.tools, "Unregistered tool", "CAPABILITY_UNAVAILABLE")
        ensure_finite(a)
        check(self.tools[n]["inputSchema"], a)
        key = self.names[n]
        return translate(self, key, self._run(key, a))

    def _run(self, n, a):
        if n in self.handlers:
            from porous.core.results import invoke
            return invoke(self, n, a)
        if self.packages and n in ("recommend_workflow", "catalog"):
            from porous.workflows.multiengine import route
            answer = route(self, n, a)
            if answer is not None:
                return answer
        if n == "health_check":
            return self.health()
        if n == "list_objects":
            return self.listing(a)
        if self.analysis:
            from porous.modules import analysis

            if n in analysis.TOOLS:
                return analysis.dispatch(n, a)
        if n not in CORE and (self.adsorption or self.packages):
            from porous.modules.registry import dispatch

            return dispatch(self, n, a)
        if n not in CORE:
            return self.jobs(n, a)
        wd = self.base / newid("cal")
        wd.mkdir()
        (wd / "request.json").write_text(
            dump(
                dict(
                    tool=n,
                    args=a
                    if n != "register_structure"
                    else {"source": a["source"]["kind"]},
                )
            )
        )
        if n == "register_structure":
            return self.register(a, wd)
        return self.analyze(n, a, wd)

    def call(self, n, a):
        try:
            r = self.run(n, a)
            if size(r) > LIMIT and (self.adsorption or self.packages) and n not in CORE:
                uri = self.save(r)
                if "job" in r and "steps" in r:
                    r = dict(
                        job=r["job"],
                        truncated=True,
                        total_count=len(r["steps"]),
                        returned_count=0,
                        resource_uri=uri,
                    )
                elif n == "check_charges":
                    report = dict(r["report"])
                    rows = report.pop("sites")
                    r = dict(
                        report=report,
                        truncated=True,
                        total_count=len(rows),
                        returned_count=0,
                        resource_uri=uri,
                    )
            if size(r) > LIMIT:
                uri = self.save(r)
                raise Fault(
                    "RESOURCE_EXHAUSTED",
                    "Single result requires resource access",
                    "Read " + uri,
                    resource_uri=uri,
                    truncated=True,
                    total_count=1,
                    returned_count=0,
                )
            Validator(self.tools[n]["outputSchema"]).validate(r)
        except Fault as e:
            r = e.data
            if r["code"] == "NOT_APPLICABLE":
                r["alternatives"] = [dict(tool=n, reason=r["hint"])]
            if size(r) > LIMIT:
                uri = self.save(r["details"])
                r["details"] = dict(
                    resource_uri=uri,
                    truncated=True,
                    total_count=len(r["details"]),
                    returned_count=0,
                )
        except Exception:
            traceback.print_exc(file=sys.stderr)
            r = Fault(
                "INTERNAL", "Internal processing failure", "Check server diagnostics."
            ).data
        msg = summarize(r)
        if r.get("truncated"):
            msg += " [truncated]"
        if r.get("resource_uri"):
            msg += " " + r["resource_uri"]
        if r.get("next_cursor"):
            msg += " cursor=" + r["next_cursor"]
        if r.get("details", {}).get("truncated"):
            msg += " [truncated] " + r["details"]["resource_uri"]
        return dict(
            structuredContent=r,
            isError="code" in r,
            content=[dict(type="text", text=msg)],
        )
