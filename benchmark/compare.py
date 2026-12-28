"""Compare two full paired runs. No live inference or network required."""

import argparse
import json
import statistics
from pathlib import Path

from .reference import DATA, HERE, read
from .score import score, stats


def compare(left, right):
    a, b = score(left), score(right)
    if a["model"] != b["model"]:
        raise ValueError("Compare strategies for the same model")

    def setup(r):
        return {
            k: v
            for k, v in r.get("settings", {}).items()
            if k not in ["template_hash", "protocol"]
        }

    if setup(left[0]) != setup(right[0]):
        raise ValueError("Model digest, runtime or decoding parameters changed")
    if {r["schema_hash"] for r in left} != {r["schema_hash"] for r in right}:
        raise ValueError("Tool declarations changed")
    qbank = DATA if left[0]["id"].startswith("P") else HERE / "followup"
    questions = read(qbank / "questions.jsonl")
    reports = {}
    if [x["id"] for x in a["items"]] != [x["id"] for x in b["items"]]:
        raise ValueError("Mismatched question sets")
    for split in sorted({q["split"] for q in questions} | {"all"}):
        ids = {q["id"] for q in questions if split in ("all", q["split"])}
        group = {}
        for name, run, summary in [("left", left, a), ("right", right, b)]:
            subset = [r for r in run if r["id"] in ids and r["arm"] == "mcp"]
            turns = [t for r in subset for t in r["turns"]]
            calls = [c for t in turns for c in t["calls"]]
            group[name] = {
                "paired": summary["groups"][split],
                "items_with_calls": sum(
                    any(t["calls"] for t in r["turns"]) for r in subset
                ),
                "calls": len(calls),
                "errors": sum("error" in c["result"] for c in calls),
                "requests": len(turns),
                "input_tokens": sum(t["prompt_tokens"] for t in turns),
                "output_tokens": sum(t["completion_tokens"] for t in turns),
                "elapsed_s": round(sum(r["elapsed_s"] for r in subset), 4),
                "median_s": round(statistics.median(r["elapsed_s"] for r in subset), 4),
            }
        pair = [
            (i, j)
            for i, j in zip(a["items"], b["items"], strict=True)
            if i["id"] in ids
        ]
        s = stats([(x["mcp"], y["mcp"]) for x, y in pair])
        group.update(
            left_only=[x["id"] for x, y in pair if x["mcp"] and not y["mcp"]],
            right_only=[x["id"] for x, y in pair if y["mcp"] and not x["mcp"]],
            assisted_delta_pp=s["delta_pp"],
            exact_p=s["exact_p"],
            baseline_verdict_changes=[
                x["id"] for x, y in pair if x["plain"] != y["plain"]
            ],
        )
        reports[split] = group
    return reports


def main():
    p = argparse.ArgumentParser()
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    a = p.parse_args()
    print(json.dumps(compare(read(a.left), read(a.right)), indent=2))


if __name__ == "__main__":
    main()
