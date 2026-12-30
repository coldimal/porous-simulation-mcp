"""Export reviewed file categories only. Refuse overwrites and suspicious inputs."""

import argparse
import re
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
COMMON = [
    "LICENSE",
    ".gitattributes",
    ".gitignore",
    "pyproject.toml",
    "requirements.lock",
    "server.py",
    "src/porous/**/*.py",
    "src/porous/**/*.json",
    "src/porous/data/LICENSE.md",
    # A local runtime may also contain unpublished trials and model bridges.
    *(f"benchmark/{name}.py" for name in (
        "__init__", "audit", "compare", "ground", "provider", "reference",
        "run", "score", "submission", "verify_ground",
    )),
    "benchmark/*.md",
    "benchmark/*.cff",
    "benchmark/data/*.jsonl",
    "benchmark/data/*.json",
    "benchmark/results/README.md",
    "benchmark/data/README.md",
    "benchmark/followup/README.md",
    "benchmark/results/*.jsonl",
    "benchmark/results/*.json",
    "benchmark/results/frozen.sha256",
    "benchmark/followup/*.json",
    "benchmark/followup/*.jsonl",
    "benchmark/followup/frozen.sha256",
    *(
        f"benchmark/grounded/{tag}-{suite}.{ext}"
        for tag in ("pilot", "deepseek")
        for suite in ("main", "followup")
        for ext in ("jsonl", "json")
    ),
    "benchmark/grounded/README.md",
    "benchmark/engineering/*.csv",
    "benchmark/engineering/*.md",
]
REPO = [
    "benchmark/multiengine.py",
    "benchmark/multiengine.jsonl",
    "benchmark/v2/*.py",
    "benchmark/v2/README.md",
    "benchmark/v2/REPORT.md",
    "benchmark/v2/legacy.sha256",
    "benchmark/v2/split_manifest.json",
    "benchmark/v2/vocabulary.json",
    "benchmark/v2/data/README.md",
    "benchmark/v2/data/schema/*.json",
    "benchmark/v2/data/tasks.jsonl",
    "benchmark/v2/data/workflows.jsonl",
    "benchmark/v2/data/parameters.jsonl",
    "benchmark/v2/data/provenance.jsonl",
    "scripts/README.md",
    "src/porous/data/README.md",
    "src/porous/modules/README.md",
    "src/porous/modules/util/README.md",
    "src/porous/schemas/README.md",
    "src/porous/workflows/README.md",
    "tests/README.md",
    "tests/fixtures/README.md",
    "README.md",
    "CITATION.cff",
    "THIRD_PARTY.md",
    "start.ps1",
    ".github/workflows/ci.yml",
    "datasets/dataset.json",
    "datasets/create-data.py",
    "datasets/COF-5.json",
    "datasets/README.md",
    "references/README.md",
    "references/*.cif",
    "references/*-LICENSE.txt",
    "src/porous/README.md",
    "examples/google-adk/*.py",
    "examples/google-adk/README.md",
    "quick_start/*.py",
    "quick_start/*.sh",
    "quick_start/README.md",
    "quick_start/cases.jsonl",
    "scripts/*.sh",
    "scripts/*.py",
    *(f"tests/test_{name}.py" for name in (
        "adsorption", "analysis", "contract", "dataset", "grounding", "planning",
        "recommendations", "research", "science", "tasks", "multiengine", "design",
    )),
    "tests/budget.json",
    "tests/fixtures/MCP-LICENSE",
    "tests/fixtures/mcp-schema.json",
    "tests/fixtures/examples/*.json",
    "tests/fixtures/invalid/*.json",
    "tests/integrate_test/README.md",
    "tests/integrate_test/*.py",
]
SECRET = re.compile(
    rb"(?i)\bsk-[a-z0-9_-]{12,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|/mnt/[a-z]/|/home/[\w-]+/|[a-z]:[\\/]users[\\/]|[a-z]:[\\/]wej[\\/]|[a-z0-9_]+_API_KEY\s*=\s*['\"][^'\"]+['\"]"
)


def gather(patterns):
    files = {}
    for glob in patterns:
        paths = list(ROOT.glob(glob))
        if not paths:
            raise ValueError("Missing: " + glob)
        for p in paths:
            name = p.relative_to(ROOT).as_posix()
            if not p.is_file() or p.resolve() != p or p.stat().st_size > 2_000_000:
                raise ValueError(name)
            raw = p.read_bytes()
            if SECRET.search(raw) or b"\0" in raw:
                raise ValueError("Review " + name)
            files[name] = raw
    return files


def export(dest, name, files):
    folder = dest / name
    folder.mkdir(parents=True, exist_ok=False)
    files["SHA256SUMS"] = "".join(
        f"{sha256(v).hexdigest()}  {k}\n" for k, v in sorted(files.items())
    ).encode()
    with ZipFile(dest / (name + ".zip"), "x") as z:
        for k, raw in sorted(files.items()):
            path = folder / k
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(raw)
            info = ZipInfo(name + "/" + k, date_time=(2026, 12, 27, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (0o100755 if k.endswith(".sh") else 0o100644) << 16
            z.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(name, len(files), "files")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", type=Path, default=ROOT / "dist")
    dest = ap.parse_args().output.resolve()
    common = gather(COMMON)
    main = gather(REPO)
    for key in ("porous-simulation-mcp", "PorousBench-1.0"):
        if any((dest / (key + ext)).exists() for ext in ["", ".zip"]):
            raise SystemExit("Choose a fresh --output directory")
    export(dest, "porous-simulation-mcp", {**common, **main})
    # Standalone submission includes the same installable stdio server and data licenses.
    export(
        dest,
        "PorousBench-1.0",
        {
            **common,
            "README.md": """# PorousBench 1.0

[English](#english) · [中文](#中文)

## English

Start with the [dataset and reproduction guide](benchmark/README.md).
Compare the [original results](benchmark/RESULTS.md) with [direct field delivery](benchmark/grounded/README.md).
The bundled server is MIT licensed. See the [data license](benchmark/LICENSE.md) and [RASPA3 notice](src/porous/data/LICENSE.md).

## 中文

先阅读[数据与复现指南](benchmark/README.md#中文)，再对比[原版成绩](benchmark/RESULTS.md)和[直接读取字段的复测](benchmark/grounded/README.md#中文)。
随包服务采用 MIT 许可。请核对[基准数据授权](benchmark/LICENSE.md)与 [RASPA3 声明](src/porous/data/LICENSE.md)。
""".encode("utf8"),
            "CITATION.cff": common["benchmark/CITATION.cff"],
        },
    )


if __name__ == "__main__":
    main()
