"""Frozen paired comparison. Uses only approved read-only MCP calls over stdio."""

import argparse
import contextlib
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .reference import DATA, read

MODEL = "deepseek-flash"
SYSTEM = (
    "You are a porous materials scientist. Solve the supplied problem from the given data. "
    'Use relevant tools for verification if available. Return only one JSON object {"answer": value}. '
    "Use a JSON number in the requested units (at least 5 significant digits, relative tolerance 0.1%), "
    "a JSON array of integers for repeats, or exactly the requested string label. Do not include units or explanation."
)
NAMES = [
    "cell_metrics",
    "binary_selectivity",
    "heat_from_henry",
    "msd_fit",
    "recommend_workflow",
]


def encode(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def digest(x):
    return hashlib.sha256(encode(x).encode()).hexdigest()


class Client:
    def __init__(self, p):
        self.p = p
        self.index = 0
        self.rpc(
            "initialize",
            {
                "protocolVersion": "2025-11-25",
                "capabilities": {},
                "clientInfo": {"name": "porous-bench", "version": "1.0"},
            },
        )
        self.rpc("notifications/initialized", {}, True)
        source = {t["name"]: t for t in self.rpc("tools/list", {})["tools"]}
        self.tools = []
        for name in NAMES:
            t = source[name]
            if not t["annotations"]["readOnlyHint"]:
                raise RuntimeError("Unexpected mutable tool")
            schema = t["inputSchema"]
            # Keep the published paired experiment on its original restricted surface.
            if name == "recommend_workflow":
                frozen = json.loads((DATA / "tools.json").read_text(encoding="utf8"))
                schema = next(t["function"]["parameters"] for t in frozen
                              if t["function"]["name"] == name)
                self.goals = schema["properties"]["goal"]["enum"]
            if name == "binary_selectivity":
                schema = dict(schema, required=list(schema["properties"]))
            self.tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": name,
                        "description": t["description"],
                        "parameters": schema,
                    },
                }
            )

    def rpc(self, method, params, notify=False):
        self.index += 1
        req = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            req.update(id=self.index)
        print(encode(req), file=self.p.stdin, flush=True)
        if notify:
            return
        reply = json.loads(self.p.stdout.readline())
        if reply.get("id") != self.index or "result" not in reply:
            raise RuntimeError("Invalid MCP response")
        return reply["result"]

    def call(self, name, args):
        if (
            name not in NAMES
            or not isinstance(args, dict)
            or (name == "recommend_workflow" and set(args) != {"goal"})
        ):
            return {"error": "Unknown tool or invalid arguments"}
        if (name == "recommend_workflow" and args["goal"] not in self.goals) or (
            name == "binary_selectivity" and "halfwidths" not in args
        ):
            return {"error": "INVALID_ARGUMENT"}
        result = self.rpc("tools/call", {"name": name, "arguments": args})
        data = result["structuredContent"]
        if result["isError"]:
            return {"error": data["code"]}
        if name == "recommend_workflow":
            return {"steps": [s["tool"] for s in data["recommendation"]["steps"]]}
        analysis = data["analysis"]
        if name == "binary_selectivity":
            analysis.pop("status", None)  # Not part of the frozen measurement.
        return analysis


@contextlib.contextmanager
def server():
    with tempfile.TemporaryDirectory() as tmp:
        env = {
            k: v
            for k, v in os.environ.items()
            if k
            in [
                "PATH",
                "PYTHONPATH",
                "SYSTEMROOT",
                "LANG",
                "OPENBLAS_NUM_THREADS",
                "OMP_NUM_THREADS",
                "PYTHONDONTWRITEBYTECODE",
            ]
        }
        with subprocess.Popen(
            [
                sys.executable,
                "-m",
                "porous.main", "--compat", "legacy",
                "--workspace",
                tmp,
                "--adsorption",
                "--analysis",
            ],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
        ) as p:
            try:
                yield Client(p)
            finally:
                p.stdin.close()
                try:
                    p.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    p.kill()


def evaluate(client, row, arm, ask, *, model_id=MODEL):
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": row["prompt"]},
    ]
    turns = []
    start = time.monotonic()
    for turn in range(3):
        payload = {
            "model": model_id,
            "messages": messages,
            "temperature": 0,
            "thinking": {"type": "disabled"},
            "stream": False,
            "max_tokens": 1800,
        }
        if arm == "mcp" and turn < 2:
            payload["tools"] = client.tools
        before = time.monotonic()
        msg, usage, model = ask(payload, row["id"], arm, turn)
        if model != model_id:
            raise RuntimeError("Provider changed model")
        track = {
            "prompt_tokens": usage["prompt_tokens"],
            "completion_tokens": usage["completion_tokens"],
            "latency_s": round(time.monotonic() - before, 4),
            "calls": [],
        }
        turns.append(track)
        calls = msg.get("tool_calls") or []
        if not calls:
            break
        if "tools" not in payload:
            raise RuntimeError("Tool call without tools")
        messages.append(
            {
                "role": "assistant",
                "content": msg.get("content") or "",
                "tool_calls": calls,
            }
        )
        for call in calls:
            fn = call["function"]
            try:
                args = json.loads(fn["arguments"])
            except ValueError:
                args = None
            out = client.call(fn["name"], args)
            track["calls"].append(
                {"name": fn["name"], "arguments": args, "result": out}
            )
            messages.append(
                {"role": "tool", "tool_call_id": call["id"], "content": encode(out)}
            )
    return {
        "id": row["id"],
        "arm": arm,
        "model": model,
        "prompt_hash": digest([SYSTEM, row["prompt"]]),
        "schema_hash": digest(client.tools if arm == "mcp" else []),
        "turns": turns,
        "answer_text": msg.get("content"),
        "elapsed_s": round(time.monotonic() - start, 4),
    }


class OriginalTools:
    """Reproduce the initial tool contract on the new explicit-direction server."""

    def __init__(self, client):
        self.client = client
        self.tools = json.loads((DATA / "tools.json").read_text(encoding="utf8"))

    def call(self, name, args):
        if name == "binary_selectivity" and isinstance(args, dict):
            if set(args) != {"fractions", "loadings", "halfwidths"}:
                return {"error": "INVALID_ARGUMENT"}
            args = dict(args, species=["A", "B"], direction=["A", "B"])
        result = self.client.call(name, args)
        if name == "heat_from_henry":
            result.pop("sign_convention", None)
        return result


def schedule(data=DATA):
    rows = read(data / "questions.jsonl")
    random.Random(127).shuffle(rows)
    for i, row in enumerate(rows):
        for arm in ["plain", "mcp"] if i % 2 == 0 else ["mcp", "plain"]:
            yield row, arm


def run(path, ask, suite="main", *, model_id=MODEL, settings=None):
    with server() as client:
        data = DATA.parent / "followup" if suite == "followup" else DATA
        if suite == "main":
            client = OriginalTools(client)
        existing = read(path) if path.exists() else []
        with path.open("a", encoding="utf8") as f:
            for i, (row, arm) in enumerate(schedule(data)):
                if i < len(existing):
                    rec = existing[i]
                    if rec.get("settings") != settings:
                        raise ValueError("Changed inference settings")
                    if (
                        rec["id"],
                        rec["arm"],
                        rec["prompt_hash"],
                        rec["schema_hash"],
                        rec["model"],
                    ) != (
                        row["id"],
                        arm,
                        digest([SYSTEM, row["prompt"]]),
                        digest(client.tools if arm == "mcp" else []),
                        model_id,
                    ):
                        raise ValueError("Incompatible checkpoint")
                    continue
                record = evaluate(client, row, arm, ask, model_id=model_id)
                if settings:
                    record["settings"] = settings
                print(encode(record), file=f, flush=True)
                os.fsync(f.fileno())
                print(i + 1, row["id"], arm, len(record["turns"]), flush=True)


if __name__ == "__main__":
    from .provider import provider

    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--cny", type=float, required=True)
    ap.add_argument("--suite", choices=["main", "current", "followup"], default="main")
    opts = ap.parse_args()
    with provider(opts.output, opts.cny) as ask:
        run(opts.output, ask, opts.suite)
