#!/usr/bin/env python3
"""Pre-publication scope/canon-boundary gate for the IA repair branch.

This gate proves that the IA change set does not rewrite primary canon payloads while
allowing deterministic navigation, relationship-block, index and tooling changes.
"""
from __future__ import annotations

import hashlib
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "origin/main"

PROHIBITED_EXACT = {
    "COMMANDER.md",
    "data/characters.json",
    "data/masterpages.json",
    "data/divine.json",
    "data/hgl-pages.json",
    "data/hgl-toc.json",
    "data/canon-supersession-chronology.json",
    "data/clans.json",
    "data/clans-supplemental.json",
    "data/culture-clans-ontology.json",
    "data/global-concept-inventory.json",
}

# The owner authorized a governing-canon migration from the supplied v65
# edition. Accept exactly the reviewed replacements in that one release, not
# future edits to these datasets and never Myth or Transmission source edits.
V65_RELEASE_PATHS = {
    "data/characters.json": "2e2046aca4b28584472a4c3a4b394351c5e8e5bbfdd740e9ea4eb29b1eb0cef7",
    "data/clans.json": "3fd48350e2f61d9f3074fb07c5d07d08b978ef111f7570891a31b093228797fa",
    "data/masterpages.json": "a43c341b962179f8f2852d99091767b5de40e41aed22e8006331054731b136d0",
}

RELATION_BLOCK = re.compile(
    r"<!--\s*PUBLICATION-RELATIONS:START\s*-->.*?<!--\s*PUBLICATION-RELATIONS:END\s*-->",
    re.I | re.S,
)
SOURCE_PRE = re.compile(r"<pre\s+class=[\"']source[\"'][^>]*>(.*?)</pre>", re.I | re.S)


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True, encoding="utf-8", errors="replace")


def changed_paths() -> list[str]:
    return [x.strip() for x in git("diff", "--name-only", f"{BASE}...HEAD").splitlines() if x.strip()]


def base_text(path: str) -> str | None:
    try:
        return git("show", f"{BASE}:{path}")
    except subprocess.CalledProcessError:
        return None


def normalize_publication(text: str) -> str:
    text = RELATION_BLOCK.sub("", text)
    # Relationship-block insertion can introduce a newline between adjacent closing
    # tags. Treat inter-tag whitespace as formatting, then collapse remaining runs.
    text = re.sub(r">\s+<", "><", text)
    return re.sub(r"\s+", " ", text).strip()


def fail(msg: str, failures: list[str]) -> None:
    failures.append(msg)


def main() -> int:
    paths = changed_paths()
    failures: list[str] = []

    is_v65_release = "data/canon-v65.json" in paths and base_text("data/canon-v65.json") is None
    accepted_replacements = []
    for path in paths:
        if path.startswith("sources/") or (is_v65_release and (path.startswith(("myths/", "zubaida/")) or path.startswith("data/zubaida-"))):
            fail(f"Protected Myth or source path changed: {path}", failures)
        elif path in PROHIBITED_EXACT:
            f = ROOT / path
            expected = V65_RELEASE_PATHS.get(path)
            if is_v65_release and expected and f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == expected:
                accepted_replacements.append(path)
            else:
                fail(f"Prohibited canon/source path changed: {path}", failures)
    if accepted_replacements:
        print("Exact owner-authorized v65 reconciliations: " + ", ".join(accepted_replacements))

    # Myth/Crossscaling prose must be equivalent modulo the explicitly generated
    # relationship block and insignificant whitespace around its insertion point.
    for path in paths:
        if not (path.startswith("myths/") or path.startswith("crossscaling/")) or not path.endswith("/index.html"):
            continue
        current_path = ROOT / path
        old = base_text(path)
        if old is None or not current_path.exists():
            continue
        new = current_path.read_text(encoding="utf-8", errors="replace")
        if normalize_publication(old) != normalize_publication(new):
            fail(f"Publication prose changed outside PUBLICATION-RELATIONS block: {path}", failures)

    # Existing Zubaida rendered verbatim source payload must remain exactly identical.
    for path in paths:
        if not path.startswith("zubaida/") or not path.endswith("/index.html"):
            continue
        old = base_text(path)
        current_path = ROOT / path
        if old is None or not current_path.exists():
            continue
        new = current_path.read_text(encoding="utf-8", errors="replace")
        old_pre = SOURCE_PRE.findall(old)
        new_pre = SOURCE_PRE.findall(new)
        if old_pre != new_pre:
            fail(f"Zubaida verbatim <pre class=source> payload changed: {path}", failures)

    # Every published crossscale must continue to expose the NONCANON boundary.
    for page in sorted((ROOT / "crossscaling").glob("*/index.html")):
        text = page.read_text(encoding="utf-8", errors="replace")
        if "CROSSSCALE-ONLY" not in text.upper() or "NONCANON" not in text.upper():
            fail(f"Crossscaling canon boundary missing: {page.relative_to(ROOT).as_posix()}", failures)

    print(f"IA publication scope gate checked {len(paths)} changed paths.")
    if failures:
        print(f"FAIL: {len(failures)} scope/canon-boundary violations")
        for item in failures[:100]:
            print(" -", item)
        return 1
    print("PASS: protected Myth/Transmission source untouched; only exact v65 replacement datasets permitted; Crossscaling NONCANON boundary intact.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
