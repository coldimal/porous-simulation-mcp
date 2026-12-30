"""Parse service profiles and stream JSON-RPC requests between stdin and the MCP dispatcher.

The validation profile and the adsorption profile are mutually exclusive.
"""

import argparse
from contextlib import redirect_stdout
import json
import sys

from porous.core.registry import PACKAGES
from porous.init_mcp import handle
from porous.service import App, dump


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", required=True)
    profiles = ap.add_mutually_exclusive_group()
    profiles.add_argument("--adsorption", "--raspa3", action="store_true")
    profiles.add_argument("--validation-only", action="store_true")
    ap.add_argument("--lazy", action="store_true")
    ap.add_argument(
        "--analysis",
        action="store_true",
        help="Enable read-only numerical postprocessing",
    )
    ap.add_argument("--compat", choices=("legacy", "modern"), default="modern")
    for package in PACKAGES:
        ap.add_argument("--" + package, action="store_true")
    args = ap.parse_args()
    packages = tuple(x for x in PACKAGES if getattr(args, x))
    if packages and (args.validation_only or args.compat == "legacy"):
        ap.error("New engines require modern mode")
    app = App(
        args.workspace,
        args.validation_only,
        args.lazy,
        adsorption=args.adsorption,
        analysis=args.analysis,
        compat=args.compat, packages=packages,
    )
    for line in sys.stdin.buffer:
        try:
            # Third-party Python libraries may print diagnostics during import or execution.
            with redirect_stdout(sys.stderr):
                response = handle(app, json.loads(line))
        except (ValueError, UnicodeError):
            response = dict(
                jsonrpc="2.0", id=None, error=dict(code=-32700, message="Bad JSON")
            )
        if response is not None:
            print(dump(response), flush=True)


if __name__ == "__main__":
    main()
