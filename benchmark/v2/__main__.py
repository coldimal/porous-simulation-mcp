"""Validate the catalog, export isolated prompts, or grade offline JSONL."""

import argparse
from collections import Counter
import json
from pathlib import Path

from .catalog import HERE, catalog, check, load_rows
from .scorers import SCORERS, score_case


def prompts(track):
    # Only the parameter control is given a method. Never serialize joined keys.
    public = load_rows(HERE / "cases.jsonl")
    methods = load_rows(HERE / "method_context.jsonl") if track == "parameter" else {}
    for key, case in public.items():
        check(isinstance(case.get("user_request"), str), "invalid prompt")
        result = {"task_id": key, "user_request": case["user_request"], "track": track}
        if methods:
            check(isinstance(methods[key]["given_method"], str), "invalid method")
            result["given_method"] = methods[key]["given_method"]
        yield result


def evaluate(specs, rows, tracks):
    check(rows.keys() <= specs.keys(), "unknown task ID")
    items = []
    counts = Counter()
    for key, spec in specs.items():
        row = rows.get(key, {})
        check(not row.keys() - {"task_id", "response"}, "unexpected submission keys")
        result = score_case(spec, row.get("response"), tracks)
        items.append({"task_id": key, **result})
        for issues in [*result["errors"].values(), result["format_errors"]]:
            counts.update(issue.split(":")[0] for issue in issues)
    return {
        "scope": "development / plan_only",
        "submitted": len(rows),
        "total": len(items),
        "passed": sum(i["passed"] for i in items),
        "by_track": {
            track: {"passed": sum(not i["errors"][track] for i in items), "total": len(items)}
            for track in tracks
        },
        "not_assessed": [t for t in [*SCORERS, "tool_use", "analysis", "recovery"] if t not in tracks],
        "error_counts": counts,
        "items": items,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--track", choices=["all", *SCORERS], default="all")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prompts", action="store_true")
    mode.add_argument("--score", type=Path)
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.prompts:
        for prompt in prompts(args.track):
            print(json.dumps(prompt, ensure_ascii=False))
        return
    specs = catalog()
    if args.check:
        from .selfcheck import run
        result = run(specs)
    else:
        tracks = tuple(SCORERS) if args.track == "all" else (args.track,)
        result = evaluate(specs, load_rows(args.score), tracks)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
