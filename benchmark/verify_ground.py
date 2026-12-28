"""Offline audit. Only this post-run check compares bindings to the structured inputs."""

import json
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path

from porous.grounding import actions, extract

from .audit import same
from .ground import (
    ANSWER,
    DIRECT,
    PROTOCOL,
    REPORT,
    ROUTE,
    SELECT,
    report_request,
    route_request,
)
from .reference import DATA, HERE, keys, read
from .run import digest, encode, schedule, server
from .score import exact, score


def check(rows, client, original=None):
    report = score(rows)
    source = HERE / "followup" if rows[0]["id"][0] == "F" else DATA
    stats = Counter()
    wrong = []
    settings = rows[0]["settings"]
    direct = settings["protocol"] == DIRECT
    if settings["protocol"] not in (DIRECT, PROTOCOL) or settings[
        "template_hash"
    ] != digest([SELECT] if direct else [ROUTE, REPORT, ANSWER]):
        raise ValueError("Unrecognized model protocol")
    key = {k["id"]: k for k in keys(source)}
    for i, ((q, arm), r) in enumerate(zip(schedule(source), rows, strict=True)):
        if r["arm"] != arm or r["id"] != q["id"]:
            raise ValueError("Incorrect order")
        if arm == "plain":
            if "baseline_record_hash" in r and (
                original is None
                or r["baseline_record_hash"] != digest(original[i])
                or any(v != r[k] for k, v in original[i].items() if k != "settings")
            ):
                raise ValueError("Baseline provenance mismatch")
            continue
        if r["schema_hash"] != digest(client.tools):
            raise ValueError("Tool schema changed")
        menu = actions(q["prompt"])
        if not menu or r["turns"][0]["request_hash"] != digest(
            list(route_request(q["prompt"], menu, direct))
        ):
            raise ValueError("Routing prompt mismatch")
        stats["one_option_plus_clarify" if len(menu) == 1 else "multiple_options"] += 1
        calls = [c for t in r["turns"] for c in t["calls"]]
        if not calls:
            if r["status"] != "needs_review" or r["observation"] is not None:
                raise ValueError("Missing tool call")
            stats["abstentions"] += 1
            continue
        if len(calls) != 1:
            raise ValueError("Repeated execution")
        a = menu[json.loads(r["route_text"])["operation"]]
        c = calls[0]
        if a.tool != c["name"] or a.arguments != c["arguments"]:
            raise ValueError("Unexpected tool or arguments")
        if q["task"] != "method":
            params = q["inputs"].copy()
            if "order" in params:
                params.update(
                    species=["CO2", "CH4"], direction=params.pop("order").split("/")
                )
            if params != a.arguments:
                raise ValueError("Input mismatch on " + q["id"])
            stats["checked_measurements"] += 1
        out = client.call(a.tool, a.arguments)
        if not same(out, c["result"]):
            raise ValueError("Live replay failed")
        stats["replayed"] += 1
        v = extract(a, c["result"])
        if (
            v is None
            or r["observation"] != {"field": a.field, "unit": a.unit, "value": v}
            or r["delivered_text"] != encode({"answer": v})
        ):
            raise ValueError("Unverified output")
        if not exact(r["delivered_text"], key[q["id"]]):
            wrong.append(q["id"])
        if direct:
            if len(r["turns"]) != 1 or r["answer_text"] is not None:
                raise ValueError("Direct mode does not request a draft")
        else:
            if len(r["turns"]) != 2 or r["turns"][1]["request_hash"] != digest(
                [report_request(q["prompt"], r["observation"]), ANSWER]
            ):
                raise ValueError("Draft prompt changed")
            if not exact(r["answer_text"], {"answer": v, "rtol": 0.001}):
                stats["draft_mismatches"] += 1
    return {
        "counts": dict(stats),
        "wrong_delivered": wrong,
        "delivered": report["groups"],
        "draft": None if direct else score(rows, draft=True)["groups"],
    }


def main():
    ap = ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--baseline-source", type=Path)
    args = ap.parse_args()
    with server() as c:
        print(
            json.dumps(
                check(
                    read(args.path),
                    c,
                    read(args.baseline_source) if args.baseline_source else None,
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
