#!/usr/bin/env python3
"""Pre-publication scope/canon-boundary gate for the IA repair branch.

This gate proves that the IA change set does not rewrite primary canon payloads while
allowing deterministic navigation, relationship-block, index and tooling changes.
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path
from html import unescape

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

# One-time v75 migration. The guide file and every reviewed replacement are
# pinned. The v65 allowlist cannot be mixed with v75 or applied to later work.
V75_EDITION = "cc95e2aa772340c5dfb57c27de5938f06ef81d5a7074fb4c7f21b7c8bb568098"
V75_RELEASE_PATHS = {
    "data/characters.json": "cf611b498c95304870418fd2dbf72f02e0e116d07e5657a36e111a52b64c8042",
    "data/clans.json": "f06a155d13767e43c0d1868d5434f13406eaecf25dda9e89c0a0a510b61d7aeb",
    "data/masterpages.json": "b1846d4356b853c5a0efca48cf0def4c2fbee1ceaf96f68b928714d829a279e9",
    "data/clans-supplemental.json": "1be9acac0e38687600e8832b511f8ddf51508a4cb28d59d71a4c8207ec1e0861",
    "data/culture-clans-ontology.json": "e9470b724c9d7aa936faffe9a39fe20d4f302576b9b4005f8ecd15b18d7cf688",
    "data/global-concept-inventory.json": "1c287837f38af1d84d4cc3d6c69c7fedc47bb174163463ced660d56eb7174717"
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


def reviewed_readings(paths: list[str]) -> set[str]:
    """Allow only the exact January accession, never edits to old sources.

    The 61 new IDs are content-derived. In addition to checking every hash,
    compare both registries, session targets and the digest of all affected
    files. A future accession requires its own review.
    """
    if 'data/readings.json' not in paths:
        return set()
    affected = sorted(p for p in paths if 'zubaida' in p.lower() or p in {'archive.js','data/readings.json'})
    if len(affected) != 137 or not all((ROOT / f).is_file() for f in affected):
        return set()
    digest = hashlib.sha256(''.join(
        f'{p} {hashlib.sha256((ROOT / p).read_bytes()).hexdigest()}\n'
        for p in affected).encode()).hexdigest()
    if digest != '46858355b1f525c037a03ec36442de7a9efc488e8d647f618c6a28d042956564':
        return set()
    def read(path):
        return json.loads((ROOT / path).read_text('utf8'))
    batch = read('data/readings.json')
    before = json.loads(base_text('data/zubaida-index.json'))['ids']
    after = read('data/zubaida-index.json')['ids']
    if len(batch)!=61 or before+[r['id'] for r in batch]!=after or len(set(after))!=189:
        return set()
    for r in batch:
        mid=r['id']
        if not re.fullmatch('[a-f0-9]{16}',mid) or not r['sha256'].startswith(mid):
            return set()
        payload=(ROOT / 'sources' / 'zubaida' / (mid+'.txt')).read_bytes()
        if hashlib.sha256(payload).hexdigest()!=r['sha256'] or b'@' in payload:
            return set()
    old_sessions=json.loads(base_text('data/zubaida-sessions.json'))
    new_sessions=read('data/zubaida-sessions.json')
    if not all(new_sessions[key].startswith(old_sessions[key].rstrip()) for key in ('t','s','u')):
        return set()
    prior=set(git('ls-tree','-r','--name-only',BASE,'sources','zubaida').splitlines())
    if (prior.intersection(affected)-{'zubaida/index.html'}):
        return set()
    return set(affected)


def reviewed_corrections(paths: list[str]) -> set[str]:
    """Accept only the reviewed mail-to-edition transition, in both directions
    of comparison. A different source, line shift or changed base fails the pin.
    Historical HTML must separately match the corresponding reading body.
    """
    affected = sorted(p for p in paths if p.startswith('sources/'))
    if len(affected) != 114 or any(not re.fullmatch(r'sources/zubaida/[0-9a-f]{16}\.txt',p) for p in affected):
        return set()
    pairs=[]
    for path in affected:
        before=base_text(path)
        dest=ROOT/path
        if before is None or not dest.is_file():
            return set()
        after=dest.read_text('utf8')
        if '@' in after or len(before.splitlines())!=len(after.splitlines()):
            return set()
        old,new=(hashlib.sha256(t.encode()).hexdigest() for t in (before,after))
        pairs.append(f'{path} {old} {new}\n')
    if hashlib.sha256(''.join(pairs).encode()).hexdigest() != '786a405680ccf5b52b3d2f4bdd1464b496b39d4de172c0bba33654e1138ad509':
        return set()
    return set(affected)


def main() -> int:
    paths = changed_paths()
    failures: list[str] = []

    is_v65_release = "data/canon-v65.json" in paths and base_text("data/canon-v65.json") is None
    edition = ROOT / "data/canon-v75.json"
    is_v75_release = (
        "data/canon-v75.json" in paths and edition.is_file()
        and hashlib.sha256(edition.read_bytes()).hexdigest() == V75_EDITION
        and "data/canon-v75.json" not in git("ls-tree", "-r", "--name-only", BASE, "data/canon-v75.json").splitlines()
        and set(V75_RELEASE_PATHS).issubset(paths)
    )
    accepted_replacements = []
    readings = reviewed_readings(paths)
    corrections = reviewed_corrections(paths)
    if 'data/readings.json' in paths and not readings:
        fail("Unverified archive accession", failures)
    for path in paths:
        if path in readings or path in corrections:
            continue
        if path=='data/characters.json':
            before=base_text(path)
            if (before and hashlib.sha256(before.encode()).hexdigest()==V75_RELEASE_PATHS[path]
                    and (ROOT/path).is_file() and hashlib.sha256((ROOT/path).read_bytes()).hexdigest()=='c64250b26c7bb8925ddfb130cfb7442a1e8d6c2a7ac9c4d3c373d9def6c535eb'):
                accepted_replacements.append(path)
                continue
        if is_v75_release and ("zubaida" in path.lower() or path.startswith(("myths/", "crossscaling/"))
                              or path in {"archive.js", "archive.css", "styles.css"}):
            fail(f"Protected archive or narrative path changed: {path}", failures)
        elif path.startswith("sources/") or (is_v65_release and (path.startswith(("myths/", "zubaida/")) or path.startswith("data/zubaida-"))):
            fail(f"Protected Myth or source path changed: {path}", failures)
        elif path in PROHIBITED_EXACT:
            f = ROOT / path
            expected = (V75_RELEASE_PATHS if is_v75_release else V65_RELEASE_PATHS).get(path)
            if (is_v65_release or is_v75_release) and expected and f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == expected:
                accepted_replacements.append(path)
            else:
                fail(f"Prohibited canon/source path changed: {path}", failures)
    if accepted_replacements:
        print("Exact edition-specific reconciliations: " + ", ".join(accepted_replacements))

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

    # An edition may discard the envelope only when its visible words are an
    # exact match for the corresponding checked source, including punctuation.
    old_pages=set(git("ls-tree","-r","--name-only",BASE,"zubaida").splitlines())
    for path in paths:
        if path not in old_pages or not path.endswith("/index.html"):
            continue
        old = base_text(path)
        current_path = ROOT / path
        if old is None or not current_path.exists():
            fail(f"Missing archived page: {path}",failures)
            continue
        new = current_path.read_text(encoding="utf-8", errors="replace")
        old_pre = SOURCE_PRE.findall(old)
        new_pre = SOURCE_PRE.findall(new)
        if old_pre != new_pre:
            source=ROOT/'sources'/'zubaida'/(path.split('/')[1]+'.txt')
            if source.is_file() and len(old_pre)==len(new_pre)==1:
                body=source.read_text('utf8').split('[NON-QUOTED ZUBAIDA TRANSMISSION]')[-1].strip()
                if unescape(new_pre[0])==body and '@' not in body:
                    continue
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
    if readings:
        print("Verified 61 new source texts and preserved all existing transmission files.")
    print(f"PASS: {len(corrections)} reviewed archive corrections, remaining sources unchanged, replacement datasets pinned, Crossscaling NONCANON boundary intact.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
