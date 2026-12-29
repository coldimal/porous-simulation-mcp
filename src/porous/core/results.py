"""Shared contract builder for opt-in software profiles."""

from porous.contracts import OBJECT, obj, wrap
from porous.modules.engines import Fault, require


def register(app, name, description, fields, required, function, job=False):
    require(name not in app.tools, "Duplicate tool.")
    if job:
        from porous.modules.registry import PREPARED

        output = PREPARED
    else:
        output = {"result": OBJECT}
    app.tools[name] = dict(
        name=name,
        description=description,
        inputSchema=obj(fields, required),
        outputSchema=wrap(output, output),
        annotations=dict(
            readOnlyHint=False, destructiveHint=False, idempotentHint=True, openWorldHint=False
        ),
    )
    app.names[name] = name
    app.handlers[name] = (function, job)


def invoke(app, name, args):
    function, job = app.handlers[name]
    try:
        result = function(app, args)
        return result if job else dict(result=result)
    except Fault:
        raise
    except (
        ValueError,
        TypeError,
        KeyError,
        IndexError,
        ArithmeticError,
        OSError,
        RuntimeError,
    ) as exc:
        raise Fault("VALIDATION_FAILED", "Check input data: " + str(exc)[:180]) from exc
