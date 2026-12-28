"""Linux/WSL only. Single writer, conservative uncached rate, no automated retries."""

import contextlib
import fcntl
import json
import math
import os
import re
import time

from .reference import read

URL = "https://api.deepseek.com/chat/completions"


@contextlib.contextmanager
def provider(path, cny, *, remaining=(320, 6000000, 576000), key=None):
    import httpx

    key = key or os.environ.get("DEEPSEEK_API_KEY")
    if not key or not math.isfinite(cny) or cny <= 0:
        raise ValueError("Provide DEEPSEEK_API_KEY and a positive CNY cap")
    ledger = path.with_suffix(path.suffix + ".ledger")
    if path.exists() and not ledger.exists():
        raise RuntimeError("Output exists without a ledger")
    with (
        ledger.open("a+", encoding="utf8") as f,
        httpx.Client(timeout=80, follow_redirects=False) as client,
    ):
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        events = read(ledger)
        if len(events) % 2 or any(
            x.get("type") != ("reserve" if i % 2 == 0 else "usage")
            for i, x in enumerate(events)
        ):
            raise RuntimeError("Reconcile pending charge before resuming")
        usage = events[1::2]

        def log(row):
            print(json.dumps(row), file=f, flush=True)
            os.fsync(f.fileno())

        def ask(payload, case, arm, turn):
            body = json.dumps(
                payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False
            ).encode()
            if re.search(
                rb"(?i)sk-[a-z0-9_-]{12,}|_atom_site_|_cell_length_|/mnt/|/home/|/Users/|[a-z]:[\\/]|pore://|[0-9a-f]{48,}|CANARY_PRIVATE|[a-z0-9+/]{200,}",
                body,
            ):
                raise RuntimeError("Rejected outbound payload")
            bound = len(body) + 8192
            reserve = 2 * bound + 8 * payload["max_tokens"]
            n, inputs, outputs = remaining
            if (
                len(usage) >= n
                or sum(x["input"] for x in usage) + bound > inputs
                or sum(x["output"] for x in usage) + payload["max_tokens"] > outputs
                or sum(x["cost"] for x in usage) + reserve > int(cny * 1e6)
            ):
                raise RuntimeError("Budget exhausted")
            log(
                {
                    "type": "reserve",
                    "case": case,
                    "arm": arm,
                    "turn": turn,
                    "amount": reserve,
                    "utc": time.time(),
                }
            )
            response = client.post(
                URL,
                headers={
                    "Authorization": "Bearer " + key,
                    "Content-Type": "application/json",
                },
                content=body,
            )
            if response.status_code != 200:
                raise RuntimeError(f"HTTP {response.status_code}, check billing")
            obj = response.json()
            tokens = obj["usage"]
            a, b = tokens["prompt_tokens"], tokens["completion_tokens"]
            if not all(type(x) is int and x >= 0 for x in [a, b]):
                raise ValueError("Invalid usage")
            event = {
                "type": "usage",
                "input": a,
                "output": b,
                "cost": 2 * a + 8 * b,
                "model": obj["model"],
            }
            log(event)
            usage.append(event)
            if event["cost"] > reserve:
                raise RuntimeError("Exceeded reservation")
            return obj["choices"][0]["message"], tokens, obj["model"]

        yield ask
