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
        english = text.partition("## English\n")[2].partition("## 中文\n")[0]
        chinese = text.partition("## 中文\n")[2].partition("## File guide\n")[0]
        if not re.search("[A-Za-z]", english) or not re.search("[一-鿿]", chinese):
            raise ValueError(f"{source}: provide English and Chinese README sections")
        for href, description in ROW.findall(text):
            if re.search("[一-鿿]", description) or not re.search(
                "[A-Za-z]", description
            ):
                raise ValueError(f"{source}: use an English description for {href}")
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
        "# Repository file guide",
        "",
        f"Browse all {len(entries)} tracked files. Use Ctrl+F or ⌘F to find a filename, tool or physical quantity.",
        "",
        "To update this index, edit the English file descriptions in the relevant README, stage new files and run `python scripts/file_guide.py` from the repository root.",
    ]
    parents = sorted(
        {f.parent for f in files}, key=lambda p: (p != Path("."), p.as_posix())
    )
    for folder in parents:
        title = "Repository root" if folder == Path(".") else folder.as_posix()
        lines.extend(["", "## " + title, "", "| File | Purpose |", "| --- | --- |"])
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
