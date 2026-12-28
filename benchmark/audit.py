"""Check action traces against the live read-only server without contacting a model."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

from .reference import DATA, HERE, read
from .run import OriginalTools, digest, server
from .score import exact, score


def same(actual, stored):
    if type(stored) is float:
        return type(actual) in (float, int) and math.isclose(
            actual, stored, rel_tol=1e-9, abs_tol=1e-14
        )
    if type(actual) != type(stored):
        return False
    if type(stored) is list:
        return len(actual) == len(stored) and all(
            same(a, b) for a, b in zip(actual, stored)
        )
    if type(stored) is dict:
        return actual.keys() == stored.keys() and all(
            same(actual[k], v) for k, v in stored.items()
        )
    return actual == stored


def supplied_answer(task, out):
    if "error" in out:
        return None
    if "unavailable" in out:
        return "unavailable"
    if task == "method":
        return (out.get("steps") or [None])[-1]
    return out.get(
        {"volume": "volume_A3", "bragg": "two_theta_deg", "replication": "repeats"}.get(
            task, "value"
        )
    )


def audit(rows, client):
    report = score(rows)
    source = HERE / "followup" if rows[0]["id"].startswith("F") else DATA
    questions = {q["id"]: q for q in read(source / "questions.jsonl")}
    keys = {k["id"]: k for k in read(source / "answers.jsonl")}
    verdict = {s["id"]: s["mcp"] for s in report["items"]}
    turn_counts = Counter()
    issues = {}
    tools = Counter()
    for row in rows:
        if row["arm"] != "mcp":
            continue
        if row["schema_hash"] != digest(client.tools):
            raise ValueError("Tool definitions do not match this run")
        q = questions[row["id"]]
        calls = [c for t in row["turns"] for c in t["calls"]]
        if len(calls) > len({digest([c["name"], c["arguments"]]) for c in calls}):
            turn_counts["items_with_repeated_action"] += 1
        offered = False
        for c in calls:
            tools[c["name"]] += 1
            result = client.call(c["name"], c["arguments"])
            if not same(result, c["result"]):
                raise ValueError("Tool result mismatch for " + q["id"])
            answer = supplied_answer(q["task"], result)
            offered |= exact(json.dumps({"answer": answer}), keys[q["id"]])
        if verdict[q["id"]]:
            continue
        if not calls:
            reason = "no_call"
        elif offered:
            reason = "correct_value_not_reported"
        elif all("error" in c["result"] for c in calls):
            reason = "all_calls_failed"
        else:
            reason = "no_matching_value"
        issues[q["id"]] = reason
    return {
        "replayed_calls": dict(tools),
        "items_with_repeated_action": turn_counts["items_with_repeated_action"],
        "incorrect_assisted_items": issues,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--original", action="store_true")
    args = ap.parse_args()
    with server() as client:
        print(
            json.dumps(
                audit(
                    read(args.path), OriginalTools(client) if args.original else client
                ),
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
