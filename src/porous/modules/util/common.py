"""Shared JSON validation, response size limits, timestamps and identifiers.

Response sizes are measured in UTF-8 bytes after serialization.
"""

import hashlib
import json
import math
import uuid
from datetime import datetime, timezone

from jsonschema import Draft202012Validator as Validator

from porous.modules.engines import Fault, require

LIMIT = 262144
VERSION = "0.3"
SPEC = "2026-07-28"


def dump(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def size(x):
    return len(dump(x).encode())


def digest(b):
    return hashlib.sha256(b).hexdigest()


def token(x):
    return digest(json.dumps(x, sort_keys=True, ensure_ascii=False).encode())


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat()


def newid(prefix):
    return prefix + "_" + uuid.uuid4().hex


def check(schema, x):
    error = next(Validator(schema).iter_errors(x), None)
    if error:
        raise Fault("INVALID_ARGUMENT", error.json_path + " " + error.message[:260])


def ensure_finite(x):
    if isinstance(x, dict):
        for v in x.values():
            ensure_finite(v)
    elif isinstance(x, list):
        for v in x:
            ensure_finite(v)
    elif isinstance(x, float):
        require(math.isfinite(x), "Numeric input must be finite")
