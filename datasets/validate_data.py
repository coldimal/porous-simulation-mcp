"""Validate a source tree, rebuilt planning snapshot or local job collection."""

import argparse
from hashlib import sha256
from pathlib import Path
import sys

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from jsonschema import ValidationError

from benchmark.v2.catalog import catalog, check, parse
from datasets.jobs import validate_records

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ("task", "parameter", "structure", "workflow")


def inventory(root):
    result = []
    for kind in ("mof", "cof"):
        name = f"../references/{kind}.cif"
        raw = (root / "datasets" / name).read_bytes()
        result.append(dict(material_class=kind, path=name, sha256=sha256(raw).hexdigest()))
    return result


def validate_tree(root):
    data, suite = root / "datasets/v2", root / "benchmark/v2"
    check(parse((root / "datasets/dataset.json").read_text("utf8")) == inventory(root),
          "invalid structure inventory or modified CIF")
    for name in SCHEMAS:
        path = Path("datasets/v2/schema") / (name + ".json")
        check((root / path).read_bytes() == (ROOT / path).read_bytes(), "schema version mismatch")
    joined = catalog(data, suite)
    manifest = parse((suite / "split_manifest.json").read_text("utf8"))
    check(not manifest["train"] and not manifest["test"], "only development records permitted")
    return len(joined)


def validate(path):
    if path.is_dir():
        return f"{validate_tree(path)} planning tasks, 2 reference structures"
    return f"{validate_records(parse(path.read_text('utf8')))} unreviewed records"


def cli(command):
    try:
        command()
    except (OSError, ValueError, KeyError, IndexError, TypeError, AssertionError,
            ArithmeticError, ValidationError) as exc:
        raise SystemExit(f"Invalid dataset ({type(exc).__name__}): {exc}") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, nargs="?", default=ROOT)
    args = parser.parse_args()
    print("Validated", validate(args.path))


if __name__ == "__main__":
    cli(main)
