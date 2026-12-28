"""Check local links and one English description per tracked file."""

import re
import subprocess
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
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


def check(files):
    entries = set()
    for source in sorted(files):
        if source.suffix != ".md":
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
            entries.add(dest)
    missing = files - entries
    if missing:
        raise ValueError(
            "Add README table rows for " + ", ".join(map(str, sorted(missing)))
        )


if __name__ == "__main__":
    files = inventory()
    check(files)
    print(f"Checked {len(files)} files")
