# Vendor Manifest
**Last updated:** 2026-12-07
**Rule:** ADR-071 — all frontend assets must be vendored locally. No CDN links anywhere in the codebase.

When adding a new asset: download at a pinned version, place here, update this file, and add the licence text of that exact version (from the project's own repository) to `licenses/`.
When upgrading: re-download, update version and date below, replace the licence text, test app.
The licence texts travel with the app in every build (zip, uv way, container); `THIRD_PARTY_LICENSES/README.md` of a release points here (D-1086). A test (`app/tests/test_licence_release.py`) fails when a file of this folder is not in the table or has no licence text.

| File | Version | Downloaded from | Licence | Licence text (this folder) | Date vendored |
|---|---|---|---|---|---|
| `bootstrap-icons.css` + `fonts/` | 1.11.1 | https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.1/font/ | MIT | `licenses/bootstrap-icons-1.11.1-LICENSE-MIT.txt` (https://github.com/twbs/icons/blob/v1.11.1/LICENSE) | 2026-05-05 |

Licence texts retrieved 2026-12-07 from the tags named above (the version in each file name). The licence column was first the project's own claim; the texts are now the upstream ones.

**Notices inside the files.** The Bootstrap Icons files keep their own notices, unchanged. Cytoscape, dagre and cytoscape-dagre were removed on 2026-12-17 (BLUEPRINT-AFTER-S21): no page code called them.
