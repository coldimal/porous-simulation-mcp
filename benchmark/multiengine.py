"""Six independent checks for the multi-engine extension. No provider calls."""

import json
import sys
from pathlib import Path

from .v2.scorers import same

DIMENSIONS = ("intent", "workflow", "parameters", "tool", "analysis", "recovery")


def cases():
    path = Path(__file__).with_suffix(".jsonl")
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


def score(task, prediction):
    target = task["expected"]
    return {key: same(target[key], prediction.get(key)) for key in DIMENSIONS}


def evaluate(predictions):
    tasks = cases()
    by_id = {row["id"]: row for row in predictions}
    if len(by_id) != len(predictions) or not set(by_id).issubset({t["id"] for t in tasks}):
        raise ValueError("Duplicate or unknown task ID")
    rows = {t["id"]: score(t, by_id.get(t["id"], {})) for t in tasks}
    return dict(
        n=len(tasks),
        missing=len(tasks) - len(by_id),
        passed={key: sum(row[key] for row in rows.values()) for key in DIMENSIONS},
        rows=rows,
    )


if __name__ == "__main__":
    if len(sys.argv) == 1:
        for task in cases():
            print(json.dumps({k: task[k] for k in ("id", "request")}, ensure_ascii=False))
    else:
        predictions = list(
            map(json.loads, Path(sys.argv[1]).read_text(encoding="utf8").splitlines())
        )
        print(json.dumps(evaluate(predictions), indent=2))
