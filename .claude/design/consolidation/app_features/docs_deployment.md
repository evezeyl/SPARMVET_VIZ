# Checklist: `docs/deployment/*.qmd` and `_tester_guide.md`

**Complete: yes for `deployment_guide.qmd`, `portable_release.qmd` and `dependencies.qmd` (read in full); for `release_howto.qmd`, `container.qmd` and `_tester_guide.md` I read every heading, all of the design statements (release_howto 17-37, container 17-41 and 139-200) and the first lines of the how-to sections; their how-to text is the user book and stays.** None of the files is edited. "The page" is `.claude/design/app_features_scoping_guide.md`. Rule: copy only DESIGN statements; how-to text stays in the user book.

## `docs/deployment/deployment_guide.qmd` (328 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 1-13 | Front matter, CSS | user book, stays |
| 15-26 | Overview: one image, four contexts; "what changes is a single configuration file, the deployment" | design: copied to section 9 (stale: "four" contexts is older than the Posit Connect row, Built differs 11) |
| 30-55 | 1.1 Minimal filesystem example, "all paths under `locations` are relative to `project_root`; the app never uses absolute paths for data" | design: copied to section 2.3; the sentence "never uses absolute paths" is stale (Built differs 4); the example keeps `runtime.python_interpreter` (Built differs 1) |
| 57-80 | 1.2 IRIDA example; the app downloads into `local_cache` | design: copied to section 9 (not built) |
| 82-93 | 1.3 Optional fields table (`default_data_analysis_recipe`, `default_app_features`, `branding.*`, `irida`); no `deployment_name` key | design: copied to section 2.3; the row on `default_app_features` absent is stale (Built differs 2); the `irida` row sits outside the table (Built differs 11) |
| 97-110 | 2. How the app finds its deployment: the four-level chain; the level is logged; failure with a clear message | design: copied to section 2.2 |
| 116-137 | 3.1 Galaxy: XML wrapper sets `SPARMVET_DEPLOYMENT`; the same image for all pipelines; the job directory mounted; the W6 paragraph (`pipeline_data`, the pipeline file, all or none, studied after the demo, D-0976) | design: copied to sections 2.5 and 9 |
| 139-158 | 3.2 IRIDA (not built; token injected, never in a file; optional POST back) | design: copied to section 9 |
| 160-186 | 3.3 Institutional server: one deployment per pipeline (Compose example) or one deployment with the selector | design: copied to section 9; the Compose example: user book, stays |
| 188-199 | 3.4 Local machine: A fallback, B `~/.sparmvet/deployment.yaml`, C the portable release with `sparmvet_settings.yaml` | design: copied to section 9 and 8 |
| 203-212 | 4. Running multiple pipelines: one deployment each; isolation of root, recipe, app features, `user_data` | design: copied to section 9 |
| 216-226 | 5. The three data locations; `user_data` builds ONE folder `SPARMVET-VIZ_APP`; `data_analysis_recipes` writable (D-1098); `gallery` read-only; `raw_data` removed (D-1102) | design: copied to section 2.3 and 2.4 (the heading says "three" and 7 says "four": Built differs 11) |
| 230-247 | 6. App features and recipe, two independent settings; the table of five sets; orthogonal | design: copied to sections 2.2 and 3.2 (the table lists five of eight sets: stale) |
| 251 | Launch overrides: the order launch variable, then the deployment default; a static page must name its recipe, else the app stops naming both | design: copied to section 2.2 |
| 253 | Branding and operator locks; folders accept `~` and `${VAR}`; the demonstration logo may not be used for other purposes (see `NOTICE`) | design: copied to sections 2.3 and 2.4; the logo licence: user book, stays (belongs to the licence files) |
| 255 | Session import limits: `max_zip_mb`, `max_unpacked_mb`, defaults 500 and 2048, both checked before writing, the Export warns, a wrong value stops the app; same limits for a bundle zip; replace/keep both/cancel for an existing key; a session of the same recipe and data is refused | design: copied to section 2.3 (D-0972, D-0973); the refusal and replace rules: sessions (session_register.md) |
| 257 | Session growth warning: `folder_limit_gb` 10, `sessions_limit` 20, never blocks, one warning (D-1172), old names refused | design: copied to section 2.3 |
| 259 | The sessions folder belongs to the app; a touched session folder is refused; recipes may be copied by hand; sessions move only by export and import | design: copied to section 2.4; the rest: sessions (session_register.md) |
| 261-271 | 7. What admins need to set up (five steps) | user book, stays; "the app validates at start" copied to section 5 |
| 275-280 | 8. Security notes: no tokens in the file; the file may be version-controlled; `user_data` access; the IRIDA cache holds sample data | design: copied to section 1 and 2.3 |
| 284-324 | 9. Programmatic lineage API (ADR-074) with code examples | belongs to the recipe structure and HOME lineage documents (`utils.recipe_structure`); user book, stays |
| 328 | Developer note: `local.yaml` is the committed fallback, relative paths under `tmp/` and `assets/` | stale: its paths are `testing/recipes/`, `USER_DIRECTORY/`, `assets/gallery_data/` (`docs/workflows/connector.qmd:262-267`); user book, to correct by a docs task |

## `docs/deployment/release_howto.qmd` (226 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 17-27 | 1. What a release is: three flavours (`full`, `source`, `container`); `launch.py` moves into its own folder, finds a free port, starts on `127.0.0.1` with `sparmvet_settings.yaml`; one lock file for all | design: copied to section 9 |
| 27 | The release holds HOME and GALLERY, the demo configuration `release/app_features_release.yaml` installed as `config/app_features/release.yaml`; leaves out BLUEPRINT and Test Lab | design: copied to section 8; stale after D-1158, D-1166 (Built differs 7) |
| 29-36 | Decisions of 7 December 2026 (D-1064 to D-1070): no admin rights, three steps, no internal server, no `.exe`, two ways, storage default, GitHub Actions acceptable; the 2026-12-10 note | design: copied to section 9 |
| 38-122 | 2 to 6: build, GitHub workflow, publish, change what the release does, what is not covered | user book, stays (procedures) |
| 123-189 | 7. The container image: build, test, tags, push | user book, stays |
| 190-226 | 8. Install tests in a sandbox (Windows and Linux) | user book, stays; the tools are in `rules_toolchain.md` |

## `docs/deployment/portable_release.qmd` (19 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 1-19 | The tester page: purpose, includes `_tester_guide.md`, link to the container page | user book, stays |

## `docs/deployment/container.qmd` (232 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 17-29 | 1. A container is read-only and temporary; Python runs isolated (`python -I`); two folders `my_data` and `recipes`; without them everything is lost | design: copied to section 9 (the box and the two folders) |
| 31-40 | 2. The image on GitHub (`ghcr.io/evezeyl/sparmvet-demo`) and Docker Hub; tags: release, commit, `latest`; `linux/amd64` only | design: copied to section 9 |
| 42-138 | 3 to 6: Linux, macOS, Windows, Apptainer commands | user book, stays |
| 139-179 | 7. The variables for the folders, the address and the port; the rules (variable beats file, option beats variable; locks); every export also written on the server (D-1095, D-1100); any user id and a read-only image; Galaxy on its own sub-address (D-1099) | design: copied to sections 2.4 and 9 |
| 181-216 | 8 to 10: where the folders are, everything the app writes, own settings, stopping, updating | user book, stays; the folder layout (`SPARMVET-VIZ_APP/sessions`, `exports`, `logs`, `tables`) is in section 2.4 |
| 230-232 | 11. Licences | user book, stays |

## `docs/deployment/dependencies.qmd` (66 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 17-19 | Why the download is large: everything ships so nothing can be missing | design: copied to section 9 (one line) |
| 21-41 | The register of dependencies (versions, pins, where each is shipped) | stays: a register with its own test (a pinned dependency without a line fails a test, `rules_toolchain.md`) |
| 43-48 | What needs the internet and when (full zip never; uv way at install and first start; container once) | design: copied to section 9 (one line) |
| 50-62 | How a pinned dependency is checked; how a download is made (curl, PowerShell, Python), the proxy variables, one source per file with its hash (D-1127), what happens when it fails | design: D-1127 copied to section 9; the mechanics: user book, stays |
| 64-66 | Adding a dependency: pin, table line, toolchain row, licence, build steps | agent rule: stays (`rules_toolchain.md` carries the same rule) |

## `docs/deployment/_tester_guide.md` (147 lines)

| Line(s) | Element | Disposition |
|---|---|---|
| 9-55 | Ways A, B, C (zip, uv, container) | user book, stays |
| 56-145 | Playing with the examples, where your files are, stopping, updating without losing files, if it does not start, licences | user book, stays |
