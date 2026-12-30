"""Shared MOF resources. Optional scientific backends are loaded only on demand."""

from importlib.metadata import PackageNotFoundError, version

from porous.core.registry import AI
from porous.modules.engines import Fault


def capability(name):
    if name in AI:
        from .inference import identity

        try:
            return dict(identity(name), installed=True, execute=True)
        except (Fault, OSError, ValueError) as exc:
            return {"name": name, "installed": False, "execute": False, "reason": str(exc)[:180]}
    try:
        return {"name": name, "installed": True, "version": version(name), "execute": True}
    except PackageNotFoundError:
        return {"name": name, "installed": False, "execute": False, "reason": "Install " + name}


def backend(name):
    import importlib

    try:
        return importlib.import_module(name)
    except ImportError as exc:
        raise Fault(
            "CAPABILITY_UNAVAILABLE", f"Install {name} and its dependencies: {exc}"
        ) from exc


def install_common(app):
    from .library import install

    install(app)
