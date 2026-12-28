"""Offline paired scoring. Standard library only, with fail-closed ID matching."""

import argparse
import json
import math
from pathlib import Path

from .reference import DATA, HERE, keys, read
from .run import SYSTEM, digest


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Repeated key")
    return result


def exact(text, key):
    try:
        obj = json.loads(text, object_pairs_hook=unique)
        if type(obj) is not dict or set(obj) != {"answer"}:
            return False
        a = obj["answer"]
        b = key["answer"]
        if type(b) is str:
            return a == b
        if type(b) is list:
            return type(a) is list and all(type(v) is int for v in a) and a == b
        return (
            type(a) in (float, int)
            and math.isfinite(a)
            and math.isclose(a, b, rel_tol=key["rtol"], abs_tol=0)
        )
    except (TypeError, ValueError, OverflowError):
        return False


def stats(pairs):
    n = len(pairs)
    both = sum(a and b for a, b in pairs)
    gain = sum(not a and b for a, b in pairs)
    loss = sum(a and not b for a, b in pairs)
    d = gain + loss
    p = min(1, 2 * sum(math.comb(d, i) for i in range(min(gain, loss) + 1)) / (2**d))
    return {
        "n": n,
        "plain": both + loss,
        "mcp": both + gain,
        "both": both,
        "mcp_only": gain,
        "plain_only": loss,
        "neither": n - both - d,
        "delta_pp": round(100 * (gain - loss) / n, 4),
        "exact_p": p,
    }


def score(rows, *, draft=False):
    if (
        draft
        and rows
        and rows[0].get("settings", {}).get("protocol") == "direct-observation-v1"
    ):
        raise ValueError("Direct mode has no post-tool draft")
    data = HERE / "followup" if rows and rows[0]["id"].startswith("F") else DATA
    questions = read(data / "questions.jsonl")
    answers = read(data / "answers.jsonl")
    for recomputed, stored in zip(keys(data), answers, strict=True):
        check = dict(recomputed, rtol=1e-12)
        if dict(stored, answer=recomputed["answer"]) != recomputed or not exact(
            json.dumps({"answer": stored["answer"]}), check
        ):
            raise ValueError("Invalid answer key")
    lookup = {(r["id"], r["arm"]): r for r in rows}
    if len(lookup) != len(rows) or set(lookup) != {
        (q["id"], a) for q in questions for a in ("plain", "mcp")
    }:
        raise ValueError("Missing, duplicate or extraneous prediction")
    if len({r["model"] for r in rows}) != 1:
        raise ValueError("Expected one model")
    if any(r.get("settings") != rows[0].get("settings") for r in rows):
        raise ValueError("Mixed inference settings")
    if len({r["schema_hash"] for r in rows if r["arm"] == "mcp"}) != 1 or any(
        r["schema_hash"] == digest([]) for r in rows if r["arm"] == "mcp"
    ):
        raise ValueError("Inconsistent MCP schema")
    groups = {}
    details = []
    for q, key in zip(questions, answers, strict=True):
        outcomes = []
        for arm in ("plain", "mcp"):
            r = lookup[q["id"], arm]
            if r["prompt_hash"] != digest([SYSTEM, q["prompt"]]):
                raise ValueError("Unmatched prompt")
            if arm == "plain" and (
                any(turn["calls"] for turn in r["turns"])
                or r["schema_hash"] != digest([])
            ):
                raise ValueError("Unexpected baseline tool")
            if arm == "mcp" and "delivered_text" in r and not draft:
                text = r["delivered_text"]
                obs = r["observation"]
                if obs is None:
                    if text is not None:
                        raise ValueError("Unverified delivery")
                else:
                    calls = [c for turn in r["turns"] for c in turn["calls"]]
                    if len(calls) != 1:
                        raise ValueError("Missing call")
                    result = calls[0]["result"]
                    field = obs["field"]
                    raw = (
                        (result.get("steps") or [None])[-1]
                        if field == "last_step"
                        else result.get(field)
                    )
                    if raw is None and result.get("unavailable"):
                        raw = "unavailable"
                    if (
                        raw is None
                        or obs["value"] != raw
                        or json.loads(text, object_pairs_hook=unique) != {"answer": raw}
                    ):
                        raise ValueError("Delivered value differs from tool")
            else:
                text = r["answer_text"]
            outcomes.append(exact(text, key))
        for group in [
            "all",
            q["split"],
            q["family"],
            q["task"],
            q["split"] + "/" + q["family"],
            q["split"] + "/" + q["task"],
        ]:
            groups.setdefault(group, []).append(outcomes)
        details.append({"id": q["id"], "plain": outcomes[0], "mcp": outcomes[1]})
    costs = {}
    for arm in ("plain", "mcp"):
        subset = [r for r in rows if r["arm"] == arm]
        turns = [t for r in subset for t in r["turns"]]
        calls = [c for t in turns for c in t["calls"]]
        a = sum(t["prompt_tokens"] for t in turns)
        b = sum(t["completion_tokens"] for t in turns)
        costs[arm] = {
            "requests": len(turns),
            "items_with_calls": sum(
                any(t["calls"] for t in r["turns"]) for r in subset
            ),
            "calls": len(calls),
            "errors": sum("error" in c["result"] for c in calls),
            "input_tokens": a,
            "output_tokens": b,
            "cny_estimate": (2 * a + 8 * b) / 1e6
            if rows[0]["model"] == "deepseek-flash"
            else None,
            "elapsed_s": round(sum(r["elapsed_s"] for r in subset), 4),
        }
    return {
        "model": rows[0]["model"],
        "groups": {g: stats(v) for g, v in groups.items()},
        "resources": costs,
        "items": details,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "path", nargs="?", type=Path, default=HERE / "results/predictions.jsonl"
    )
    ap.add_argument(
        "--draft",
        action="store_true",
        help="Score original model draft instead of the delivered field (when collected)",
    )
    args = ap.parse_args()
    print(
        json.dumps(score(read(args.path), draft=args.draft), indent=2, allow_nan=False)
    )
