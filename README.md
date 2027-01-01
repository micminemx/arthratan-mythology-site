# Arthratan Mythology Site

GitHub Pages implementation of the Arthitean Codex website. **GitHub `main` is the authoritative implementation and published source of truth.** Google Drive hosts the coordination board, primary source materials and archival/project snapshots; the legacy Drive browser preview is reference/backup material and must not automatically overwrite repository implementation files.

## Local v75 reading edition

On Windows, double-click **Open Arthratan.cmd**. It runs a Python standard-library preview on a random loopback port and opens the default browser. Close the terminal to stop the preview. For other systems run `python3 scripts/preview.py`. Direct file URLs cannot resolve the site’s root-relative paths.

Edit the guides in `data/canon-v75.json`. The separate `data/book-v75.json` contains the author's text in reading order with Word bookmarks. Paragraph IDs count nonempty paragraphs including cells. Only reimport after reviewing an updated source and retesting every citation. The import command for this edition is `python scripts/import_v75.py path/to/edition.docx`.

Edit profiles and their explicit citations in `data/wiki.json`. The retained dossier sections and short addresses live in `scripts/wiki-bases.json`. The wiki build renders these profiles, generates the two directories and the transmission archive, and links names in the book and guides. The link rules in `scripts/build_wiki.py` distinguish examples, named houses, ambiguous titles and historical rosters.

Rebuild with Python 3.10 or later. From the project root run these commands in order.

```
python scripts/build_codex.py
python scripts/build_wiki.py
python scripts/build-site-index.py
python scripts/normalize-site-index-targets.py
python scripts/build-search-index.py
python scripts/build-static-search.py
python scripts/build-ai-corpus.py
python scripts/generate-comprehensive-sitemap.py
python scripts/check-discovery.py
```

The dated archive at `/zubaida/` and classic reader at `/#stories` share 179 texts. Readings 119–179 have content-derived IDs and dated section offsets in `data/readings.json`. Preserve the order of IDs in the classic registry and append new entries. Order controls existing session deep links. Only the display order runs newest first. The four old HEIC attachment gaps are documented in `data/zubaida-integrity-audit.json`. Reading 164 marks one unavailable value in the source.

The classic reader uses `scripts/reader-shell.inc`, `app.js` and `archive.js`. The scope gate pins the six migrated datasets and the January archive additions. Historical texts and original attachments must remain unchanged. The older general compiler and static-route generator predate the wiki and must not be used to rebuild this edition.

### Editorial boundaries

Use the Word edition for rules, and attribute standings and offices in the transmissions to the individual dated register. Keep worked cases in the source. The 71 superseded addresses in data/illustrations.json point to their teaching passages. The book generator writes data/passage-scope.json for direct links and full-text search. Simulation results remain specific to their case. Preserve the original chapter, section and paragraph addresses on every rebuild. Run scripts/omniindex-v2.py for bookmark integrity, evidence links and reachability after regeneration.

The reviewed archive correction removes public contact headers, restores numbered lists and corrects readings 55 and 112. Source line numbers remain stable. The scope gate checks the exact transition and compares the older rendered text with its reading body.

## Source of truth and release direction

- Website implementation changes are coordinated through `ARTHRATAN_WEBSITE_WORK_BOUNTY_BOARD.md` and committed to GitHub `main` within each task's declared file/scope boundary.
- No scheduled Drive→GitHub writer is permitted to regenerate or overwrite `index.html`, `app.js`, `styles.css`, canon data, artwork or other implementation files.
- Any future Drive import must be explicit/manual, diff-reviewed and SHA/version guarded before it can write to the repository.
- Project snapshots/backups should preferentially flow from verified GitHub state to Drive, not from an older Drive preview back into production.

## In-site wiki editor

The site includes a database-free, passphrase-protected editor for visible page text and shared navigation labels. Published edits are stored in `data/site-edits.json`, so every change is versioned by GitHub and automatically republished by GitHub Pages.

The first owner setup is opened through **Edit page**. It requires a fine-grained GitHub token limited to this repository with **Contents: Read and write** permission. The browser encrypts that token with AES-GCM using a key derived from the shared passphrase; neither the plaintext token nor the passphrase is committed. Use a generated high-entropy passphrase because the encrypted configuration is publicly readable, and revoke the repository token immediately if the shared passphrase is disclosed.

Editors may opt to remember access on a private device. The site re-encrypts the publishing token with a non-exportable device key stored by the browser, making later editing one-press while preserving an explicit **Forget device** path through the editing toolbar.
