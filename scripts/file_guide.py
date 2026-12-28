"""Compile GitHub's per-directory README tables into a searchable file guide."""

import argparse
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
GUIDE = ROOT / "FILES.md"
ROW = re.compile(r"^\| \[`[^`]+`\]\(([^)]+)\) \| (.+) \|$", re.MULTILINE)
LINK = re.compile(r"\]\(([^)]+)\)")


def inventory():
    if (ROOT / ".git").exists():
        listing = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
        return {Path(x) for x in listing.decode().split("\0") if x}
    # A source archive has no Git metadata. Use the reviewed release inventory.
    from export_release import COMMON, REPO, gather

    return {Path(x) for x in gather(COMMON + REPO)}


def resolve(source, href):
    path = (ROOT / source.parent / unquote(href.split("#", 1)[0])).resolve()
    return path.relative_to(ROOT)


def build(files):
    entries = {}
    for source in sorted(files):
        if source.suffix != ".md" or source == Path(GUIDE.name):
            continue
        text = (ROOT / source).read_text(encoding="utf8")
        for href in LINK.findall(text):
            if href.startswith(("https://", "http://", "#", "mailto:")):
                continue
            target = resolve(source, href)
            if target not in files and not any(target in f.parents for f in files):
                raise ValueError(f"{source}: broken link to {href}")
        if source.name != "README.md":
            continue
        for href, description in ROW.findall(text):
            dest = resolve(source, href)
            if dest in entries or dest not in files:
                raise ValueError(f"{source}: duplicate or missing file {href}")
            # Keep descriptions readable without carrying relative links into the index.
            entries[dest] = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", description)
    missing = files - entries.keys()
    if missing:
        raise ValueError(
            "Add README table rows for " + ", ".join(map(str, sorted(missing)))
        )
    lines = [
        "# 文件用途索引",
        "",
        f"共 {len(entries)} 个文件。使用 Ctrl+F 或 ⌘F 搜索文件名、工具或物理量。点击文件名查看内容。",
        "",
        "维护时先更新对应目录 README 的用途表，再暂存新增文件并在仓库根运行 `python scripts/file_guide.py`。",
    ]
    parents = sorted(
        {f.parent for f in files}, key=lambda p: (p != Path("."), p.as_posix())
    )
    for folder in parents:
        title = "根目录" if folder == Path(".") else folder.as_posix()
        lines.extend(["", "## " + title, "", "| 文件 | 用途 |", "| --- | --- |"])
        for f in sorted(p for p in entries if p.parent == folder):
            lines.append(f"| [`{f.name}`]({f.as_posix()}) | {entries[f]} |")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="Fail if FILES.md is stale"
    )
    args = parser.parse_args()
    files = inventory()
    text = build(files)
    if args.check:
        if not GUIDE.exists() or GUIDE.read_text(encoding="utf8") != text:
            raise SystemExit("Update FILES.md with python scripts/file_guide.py")
    else:
        GUIDE.write_text(text, encoding="utf8")
    print(f"Indexed {len(files)} files")


if __name__ == "__main__":
    main()
