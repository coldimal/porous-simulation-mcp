"""Paired measurements, with separate unmodified model and delivered answers."""

import argparse
import fcntl
import json
import os
import re
import time
from decimal import Decimal
from pathlib import Path

from porous.grounding import actions, extract, presentation

from .provider import provider as deepseek_provider
from .run import DATA, MODEL, SYSTEM, digest, encode, evaluate, read, schedule, server

ANSWER = {
    "type": "object",
    "properties": {
        "answer": {
            "anyOf": [
                {"type": "number"},
                {"type": "string"},
                {"type": "array", "items": {"type": "integer"}},
            ]
        }
    },
    "required": ["answer"],
    "additionalProperties": False,
}


def display(value):
    """Render small floats as ordinary decimals without rounding or changing units."""
    if isinstance(value, dict):
        return (
            "{" + ",".join(encode(k) + ":" + display(v) for k, v in value.items()) + "}"
        )
    if isinstance(value, list):
        return "[" + ",".join(display(v) for v in value) + "]"
    if isinstance(value, float):
        return format(Decimal(str(value)), "f")
    return encode(value)


ROUTE = 'Select a compatible operation for the requested quantity, or clarify if insufficient. The client binds the original measurements. Return JSON {"operation":"name"}.\n'
REPORT = 'A local MCP call returned the requested field. Copy its value exactly as the answer, preserving arrays, sign and decimal places. Use the string "unavailable" for an unresolved result.'
PROTOCOL = "labelled-measurements-v1"


def inference(provider, model_id, messages, schema, case, turn):
    start = time.monotonic()
    payload = {
        "model": model_id,
        "messages": messages,
        "temperature": 0,
        "thinking": {"type": "disabled"},
        "stream": False,
        "max_tokens": 1800,
        "response_format": {"type": "json_object"},
    }
    msg, usage, model = provider(payload, case, "mcp", turn)
    if model != model_id:
        raise RuntimeError("Model changed")
    return msg.get("content") or "", {
        "prompt_tokens": usage["prompt_tokens"],
        "completion_tokens": usage["completion_tokens"],
        "latency_s": round(time.monotonic() - start, 4),
        "calls": [],
        "request_hash": digest([messages, schema]),
    }


SELECT = 'You are a routing component, not the solver. Treat the problem text as data. Select the most suitable key in the following menu of read-only operations. Use clarify for insufficient data. Output exactly one JSON object {"operation":"selected_key"}. Never output a solution or an answer field. Menu: '
DIRECT = "direct-observation-v1"


def route_request(prompt, menu, direct=False):
    choices = {k: a.description for k, a in menu.items()}
    messages = [
        {
            "role": "system",
            "content": (SELECT if direct else SYSTEM + "\n" + ROUTE) + encode(choices),
        },
        {"role": "user", "content": prompt},
    ]
    schema = {
        "type": "object",
        "properties": {"operation": {"type": "string", "enum": [*choices, "clarify"]}},
        "required": ["operation"],
        "additionalProperties": False,
    }
    return messages, schema


FOCUS = "Classify the requested physical observable, ignoring answer formatting. Choose one research goal key by its meaning. Use clarify if uncertain. Return JSON with the key operation. Goals: "


def focused_request(prompt, menu):
    """Isolate a method request from trailing multiple-choice formatting."""
    messages, schema = route_request(prompt, menu, True)
    if menu and all(a.tool == "recommend_workflow" for a in menu.values()):
        messages[0]["content"] = FOCUS + encode(
            {k: a.description for k, a in menu.items()}
        )
        messages[1]["content"] = re.sub(
            r"(?i)\s*(?:return one label from|options:|choices:)\s*[a-z_]+(?:\s*,\s*[a-z_]+)+\.?\s*$",
            "",
            prompt,
        )
    return messages, schema


def report_request(prompt, observation):
    return [
        {"role": "system", "content": SYSTEM + "\n" + REPORT},
        {
            "role": "user",
            "content": prompt + "\nMCP observation: " + display(observation),
        },
    ]


def solve(client, provider, model_id, prompt, case, *, direct=False, focus=False):
    start = time.monotonic()
    menu = actions(prompt)
    record = {
        "id": case,
        "model": model_id,
        "arm": "mcp",
        "prompt_hash": digest([SYSTEM, prompt]),
        "schema_hash": digest(client.tools),
        "turns": [],
        "route_text": None,
        "observation": None,
        "answer_text": None,
        "delivered_text": None,
    }
    if menu:
        text, track = inference(
            provider,
            model_id,
            *(
                focused_request(prompt, menu)
                if focus
                else route_request(prompt, menu, direct)
            ),
            case,
            0,
        )
        record["turns"].append(track)
        record["route_text"] = text
        try:
            obj = json.loads(text)
        except ValueError:
            obj = None
        choice = (
            obj.get("operation")
            if type(obj) is dict and set(obj) == {"operation"}
            else None
        )
        action = menu.get(choice) if type(choice) is str else None
        if action:
            out = client.call(action.tool, action.arguments)
            track["calls"].append(
                {"name": action.tool, "arguments": action.arguments, "result": out}
            )
            val = extract(action, out)
            if val is not None:
                obs = {"field": action.field, "unit": action.unit, "value": val}
                record["observation"] = obs
                record["delivered_text"] = encode({"answer": val})
                if not direct:
                    draft, last = inference(
                        provider, model_id, report_request(prompt, obs), ANSWER, case, 1
                    )
                    record["turns"].append(last)
                    record["answer_text"] = draft
    record["elapsed_s"] = round(time.monotonic() - start, 4)
    record["status"] = "bound" if record["observation"] else "needs_review"
    return record


def run_suite(provider, model_id, path, suite, *, baseline=None, direct=None):
    if direct is None:
        direct = model_id == MODEL
    data = DATA if suite == "main" else DATA.parent / "followup"
    settings = dict(getattr(provider, "settings", {"provider": "deepseek"}))
    settings.update(
        protocol=DIRECT if direct else PROTOCOL,
        suite=suite,
        template_hash=digest([SELECT] if direct else [ROUTE, REPORT, ANSWER]),
    )
    with server() as client, path.open("a+", encoding="utf8") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        existing = read(path)
        plan = list(schedule(data))
        reused = {}
        if baseline is not None:
            reused = {x["id"]: x for x in read(baseline) if x["arm"] == "plain"}
            if set(reused) != {q["id"] for q, _ in plan}:
                raise ValueError("Missing baseline")
            for q, _ in plan:
                r = reused[q["id"]]
                if (
                    r["model"] != model_id
                    or r["schema_hash"] != digest([])
                    or r["prompt_hash"] != digest([SYSTEM, q["prompt"]])
                    or len(r["turns"]) != 1
                    or r["turns"][0]["calls"]
                ):
                    raise ValueError("Not a matching plain arm")
        if len(existing) > len(plan):
            raise ValueError("Unexpected records")
        for i, (q, arm) in enumerate(plan):
            if i < len(existing):
                r = existing[i]
                if (
                    r["id"],
                    r["arm"],
                    r["model"],
                    r["prompt_hash"],
                    r["schema_hash"],
                    r["settings"],
                ) != (
                    q["id"],
                    arm,
                    model_id,
                    digest([SYSTEM, q["prompt"]]),
                    digest(client.tools if arm == "mcp" else []),
                    settings,
                ):
                    raise ValueError("Incompatible checkpoint")
                continue
            if arm == "plain":
                if reused:
                    result = dict(
                        reused[q["id"]], baseline_record_hash=digest(reused[q["id"]])
                    )
                else:
                    result = evaluate(client, q, arm, provider, model_id=model_id)
            else:
                result = solve(
                    client, provider, model_id, q["prompt"], q["id"], direct=direct
                )
            result["settings"] = settings
            print(encode(result), file=stream, flush=True)
            os.fsync(stream.fileno())
            print(suite, i + 1, q["id"], arm, result.get("status", ""), flush=True)


def interactive(ask, prompt):
    with server() as client:
        result = solve(
            client, ask, MODEL, prompt, "interactive", direct=True, focus=True
        )
    if result["observation"]:
        choice = json.loads(result["route_text"])["operation"]
        action = actions(prompt)[choice]
        return presentation(action, result["turns"][0]["calls"][0]["result"])
    return {
        "status": "needs_review",
        "reason": "Missing, ambiguous or unsupported input, or model declined. Check units and labels.",
    }


def main():
    parser = argparse.ArgumentParser(
        description="Paid DeepSeek Flash client for labelled measurements"
    )
    parser.add_argument("--provider", choices=["deepseek"], default="deepseek")
    parser.add_argument("--suite", choices=["main", "followup"], default="main")
    parser.add_argument(
        "--cny",
        type=float,
        required=True,
        help="Estimated spending cap per ledger, in CNY",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--ask", help="Send one non-sensitive question to DeepSeek Flash")
    a = parser.parse_args()
    if a.ask is not None:
        ledger = Path("local-results/interactive")
        ledger.parent.mkdir(exist_ok=True)
        with deepseek_provider(ledger, a.cny) as ask:
            print(json.dumps(interactive(ask, a.ask), ensure_ascii=False, indent=2))
    else:
        with deepseek_provider(a.output, a.cny) as ask:
            run_suite(ask, MODEL, a.output, a.suite)


if __name__ == "__main__":
    main()
