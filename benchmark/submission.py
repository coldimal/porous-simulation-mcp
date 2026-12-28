"""Score a single external model without requiring provider-specific traces."""

import argparse
import json
from pathlib import Path

from .reference import DATA, read
from .score import exact, unique


def questions(split):
    return [q for q in read(DATA / "questions.jsonl") if q["split"] == split]


def grade(path, split):
    items = questions(split)
    ids = {q["id"] for q in items}
    answers = {a["id"]: a for a in read(DATA / "answers.jsonl")}
    verdicts = {}
    for line in path.read_text(encoding="utf8").splitlines():
        row = json.loads(line, object_pairs_hook=unique)
        if (
            not isinstance(row, dict)
            or set(row) != {"id", "answer"}
            or row["id"] not in ids
            or row["id"] in verdicts
        ):
            raise ValueError("Expected unique in-split id and answer fields")
        k = row["id"]
        verdicts[k] = exact(json.dumps({"answer": row["answer"]}), answers[k])
    if set(verdicts) != ids:
        raise ValueError("Missing predictions for " + str(sorted(ids - set(verdicts))))
    return {
        "split": split,
        "n": len(ids),
        "correct": sum(verdicts.values()),
        "accuracy": sum(verdicts.values()) / len(ids),
        "per_id": verdicts,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["dev", "test"], default="test")
    options = ap.add_mutually_exclusive_group(required=True)
    options.add_argument(
        "--export", action="store_true", help="Write public id/prompt pairs to stdout"
    )
    options.add_argument("--grade", type=Path)
    args = ap.parse_args()
    if args.export:
        for q in questions(args.split):
            print(
                json.dumps({"id": q["id"], "prompt": q["prompt"]}, ensure_ascii=False)
            )
    else:
        print(json.dumps(grade(args.grade, args.split), indent=2))


if __name__ == "__main__":
    main()
