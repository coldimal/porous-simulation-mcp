"""Parse service profiles and stream JSON-RPC requests between stdin and the MCP dispatcher.

The validation profile and the adsorption profile are mutually exclusive.
"""

import argparse
import json
import sys

from porous.init_mcp import handle
from porous.service import App, dump


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    profiles = ap.add_mutually_exclusive_group()
    profiles.add_argument("--adsorption", action="store_true")
    profiles.add_argument("--validation-only", action="store_true")
    ap.add_argument("--lazy", action="store_true")
    ap.add_argument(
        "--analysis",
        action="store_true",
        help="Enable read-only numerical postprocessing",
    )
    args = ap.parse_args()
    app = App(
        args.workspace,
        args.validation_only,
        args.lazy,
        adsorption=args.adsorption,
        analysis=args.analysis,
    )
    for line in sys.stdin.buffer:
        try:
            response = handle(app, json.loads(line))
        except (ValueError, UnicodeError):
            response = dict(
                jsonrpc="2.0", id=None, error=dict(code=-32700, message="Bad JSON")
            )
        if response is not None:
            print(dump(response), flush=True)


if __name__ == "__main__":
    main()
