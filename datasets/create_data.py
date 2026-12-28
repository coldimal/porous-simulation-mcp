"""Rebuild planning files or collect one prepared simulation job offline."""

import argparse
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from benchmark.v2.catalog import check, load_rows, parse
from datasets.jobs import collect, digest, validate_records
from datasets.validate_data import ROOT, SCHEMAS, cli, inventory, validate_tree


def encode(value, indent=None):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, indent=indent) + "\n"


def write_lines(path, rows):
    path.write_bytes("".join(map(encode, rows)).encode())


def extend(base, record):
    rows = []
    if base:
        bundle = parse(base.read_text("utf8"))
        validate_records(bundle)
        rows = bundle["records"]
    for row in rows:
        if row["id"] == record["id"]:
            fields = ("source", "reference_id")
            ignore = {*fields, "also_from"}
            check({k: v for k, v in row.items() if k not in ignore}
                  == {k: v for k, v in record.items() if k not in ignore},
                  "duplicate job with conflicting metadata")
            origin = {k: record[k] for k in fields}
            if origin != {k: row[k] for k in fields} and origin not in row.get("also_from", []):
                row.setdefault("also_from", []).append(origin)
            break
    else:
        rows.append(record)
    result = dict(version="jobs-v1", records=rows, sha256=digest(rows))
    validate_records(result)
    return result


def build(root, base=ROOT, additions=()):
    """Compile normalized authored records, never infer answers from a model."""
    existing = base / "datasets/dataset.json"
    if existing.exists():
        check(parse(existing.read_text("utf8")) == inventory(base), "source CIF checksum mismatch")
    data = root / "datasets/v2"
    suite = root / "benchmark/v2"
    (data / "schema").mkdir(parents=True)
    suite.mkdir(parents=True)
    (root / "references").mkdir()
    for kind in ("mof", "cof"):
        name = f"references/{kind}.cif"
        shutil.copyfile(base / name, root / name)
    for license_file in ("MOFid-LICENSE.txt", "CURATED-COFs-LICENSE.txt"):
        shutil.copyfile(base / "references" / license_file, root / "references" / license_file)
    shutil.copyfile(base / "benchmark/LICENSE.md", root / "benchmark/LICENSE.md")
    (root / "datasets/dataset.json").write_bytes(encode(inventory(root), 2).encode())
    for name in SCHEMAS:
        source = base / "datasets/v2/schema" / (name + ".json")
        shutil.copyfile(source, data / "schema" / source.name)

    tables = {}
    keys = {"tasks": "task_id", "provenance": "structure_ref",
            "parameters": "parameter_ref", "workflows": "workflow_ref"}
    for name, key in keys.items():
        tables[name] = load_rows(base / "datasets/v2" / (name + ".jsonl"), key)
    for addition in additions:
        record = parse(addition.read_text("utf8"))
        check(isinstance(record, dict) and set(record) == {"tasks", "provenance", "parameters"},
              "expected tasks, provenance and parameters objects")
        task = record["tasks"]
        for name, row in record.items():
            key = keys[name]
            check(row[key] == task[key], "mismatched addition")
            previous = tables[name].setdefault(row[key], row)
            check(digest(previous) == digest(row), f"conflicting {key}")
    for name, rows in tables.items():
        write_lines(data / (name + ".jsonl"), rows.values())
    tasks = list(tables["tasks"].values())
    for filename, fields in (
        ("cases", ("task_id", "user_request")),
        ("references", ("task_id", "workflow_ref", "parameter_ref", "structure_ref")),
    ):
        write_lines(suite / (filename + ".jsonl"), ({k: t[k] for k in fields} for t in tasks))
    contexts = []
    for task in tasks:
        flow = tables["workflows"][task["workflow_ref"]]
        contexts.append(dict(task_id=task["task_id"], given_method=flow["routes"][0]["method"]))
    write_lines(suite / "method_context.jsonl", contexts)
    groups = {t["task_id"]: t["group_id"] for t in tasks}
    manifest = dict(version="2.0-dev", dev=groups, train={}, test={})
    (suite / "split_manifest.json").write_bytes(encode(manifest, 2).encode())
    return validate_tree(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    plan = actions.add_parser("build", help="rebuild reviewed planning data in a fresh folder")
    plan.add_argument("--base", type=Path, default=ROOT)
    plan.add_argument("--add", type=Path, action="append", default=[])
    job = actions.add_parser("collect", help="extract one candidate without running an engine")
    job.add_argument("directory", nargs="?", type=Path, default=Path.cwd())
    job.add_argument("--material", choices=["mof", "cof"], required=True)
    job.add_argument("--source", required=True)
    job.add_argument("--license", required=True)
    job.add_argument("--cif")
    job.add_argument("--description")
    job.add_argument("--reference-id")
    job.add_argument("--base", type=Path)
    for command in (plan, job):
        command.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    dest = args.output.absolute()
    check(not dest.exists() and not dest.is_symlink(), "choose a fresh output")
    dest.parent.mkdir(parents=True, exist_ok=True)
    if args.action == "collect":
        check(dest.suffix.lower() == ".json", "job collections require a .json output")
        row = collect(args.directory, args.material, args.source, args.license,
                      args.description, args.reference_id, args.cif)
        bundle = extend(args.base, row)
        with dest.open("xb") as stream:
            stream.write(encode(bundle, 2).encode())
        print(len(bundle["records"]), "unreviewed records")
    else:
        with TemporaryDirectory(dir=dest.parent) as tmp:
            staged = Path(tmp) / "snapshot"
            count = build(staged, args.base, args.add)
            staged.rename(dest)
        print(count, "planning tasks")


if __name__ == "__main__":
    cli(main)
