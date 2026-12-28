"""Run the local MCP server from a checkout without installing the package.

Use python server.py --workspace PATH. Profile selection lives in porous.main.
The caller supplies a dedicated workspace and exchanges JSON-RPC messages over stdio.
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from porous.main import main

if __name__ == "__main__":
    main()
