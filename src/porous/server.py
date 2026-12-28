"""Compatibility entry point for python -m porous.server."""

from porous.init_mcp import SPEC, dispatch, handle
from porous.main import main
from porous.service import App

__all__ = ["main", "App", "dispatch", "handle", "SPEC"]

if __name__ == "__main__":
    main()
