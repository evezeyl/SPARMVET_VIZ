# Preparing a release

Checklist: what must be verified before, during and after a release. How to build and publish: `docs/deployment/release_howto.qmd`.

Marks: **[auto]** a script or test does it · **[hand]** a person does it · **[missing]** not built yet (task named).
Update this file when a release shows a gap.

## How the order works
Before a release is prepared: remove the code that nothing uses, once, after the current corrections. Each removal is checked and is a commit of its own. Trap: some names only look unused (a read such as `p = current_app_features.get()` tells Shiny when to redraw; functions registered by a decorator or called by name).

1. **Candidate:** make a release branch from `dev`. New work goes on in `dev` and does not enter the release.
2. **Check and fix:** run sections 2 to 7. Fix on the release branch and bring each fix back to `dev`.
3. **Final commit:** when nothing more has to change, run sections 6 and 8 in full on that commit, and repeat any earlier check that a fix touched.
4. **Tag and publish** that commit. The release is the commit that passed, and any change after it means step 3 again.

## 1. Decide and start
Protects from: publishing something that nobody can identify later.
- [ ] [hand] The maintainer decides that a release is made.
- [ ] [hand] The unused code has been removed (above).
- [ ] [missing] Give the release its own version number (RELEASE-VERSIONS-465). The tag must start with `release-`, or the workflow does not publish.
- [ ] [hand] Decide regular version updates (Dependabot for packages and `github-actions`, with `target-branch: dev`), so that the release tests cover what they change.
- [ ] [hand] Make the release branch.
- [ ] [hand] Go through the open "before a release" tasks in `tasks.md` (NEXT-RELEASE).
- [ ] [hand] Changelog written.

## 2. Dependencies
Protects from: a release that fails on a clean computer, or carries a known flaw.
- [ ] [auto] Every pinned non-Python dependency is in `docs/deployment/dependencies.qmd` (`test_dependency_register.py`).
- [ ] [hand] Lock file up to date; a newly added library is declared in the toml files and in `release/profile.toml`.
- [ ] [hand] Check all dependencies for published security advisories, including the hand-pinned ones (Quarto, TinyTeX, Chromium, vendored JavaScript, base image), which Dependabot does not watch.
- [ ] [hand] `scripts/audit_package_deps.py`.

## 3. Licences and credits
Protects from: distributing other people's work without its terms. Check the built files, not only the repository.
- [ ] [auto] Licence files and third-party texts are in every build; the build stops when one is missing.
- [ ] [hand] Audit the built zips and image for bundled programs, libraries, fonts and system packages.
- [ ] [hand] Run `reuse lint`.
- [ ] [hand] Data sources and their licences in `DATA_SOURCES.md`, each claim checked at the source.
- [ ] [missing] Licence compliance review of the app against its libraries (LICENSE-COMPLIANCE-REVIEW).
- [ ] [hand] Re-read the terms of the AI helper's provider (`release_howto.qmd` section 4).

## 4. Security
Protects the users' computers and data.
- [ ] [hand] Thorough security review of the release, including a list of every connection the app opens or accepts, tried with the network cut.
- [ ] [hand] Review again the reading of recipes and imported files if that code changed.
- [ ] [auto] Secret scan (`check_secrets.py`, pre-push hook).
- [ ] [hand] Branch protection and secret push protection are active on GitHub.
- [ ] [auto] Build workflow has pinned actions and minimal permissions (`test_workflow_files.py`).
- [ ] [missing] `SECURITY.md` with a way to report a flaw (SECURITY-MD).

## 5. Data and privacy
Protects people whose data or names could leave with the app.
- [ ] [auto] Non-public files are left out of the build (`test_portable_release.py`).
- [ ] [hand] Demo data is public or invented; sample ids are invented.
- [ ] [hand] No personal names, addresses, mailboxes or home folder paths in recipes, settings or built documentation.
- [ ] [hand] Example data that the recipes need is shipped (cgMLST: RELEASE-CGMLST-EXAMPLE-DATA).

## 6. Tests
- [ ] [hand] Full headless suite and the whole browser list on the release commit.
- [ ] [hand] Run the release workflow by hand before tagging: its Windows run finds faults that Linux does not.
- [ ] [hand] Run the Restore round-trip tests before the tag (`docs/deployment/release_howto.qmd`, D-1861).
- [ ] [hand] `check_doc_links.py`, `check_launch_commands.py`, `check_gallery_links.py`.

## 7. Documentation
Protects the user from instructions that do not work.
- [ ] [hand] Every claim in the install, container and security pages is checked against the built app.
- [ ] [hand] Known limits (`current_limits.md`) are current.
- [ ] [hand] Release notes: which file for which system, links to the guides, how to check the checksum, licence and logo terms.

## 8. Build and install tests
Protects from: testing one file and publishing another.
- [ ] [auto] Build and smoke tests of zips and image (workflow `portable-release.yml`).
- [ ] [hand] `sandbox_windows.py` and `sandbox_linux.py` on **the exact files that will be published**.
- [ ] [hand] Start the new version over the data folders of the old one.
- [ ] [hand] One walk through the app as a new user. When possible on a real office computer (antivirus, proxy, OneDrive).

## 9. Publish
Releases are made at the institute's repository (`release_howto.qmd` section 9).

Before the first release, once, by someone with admin rights there:
- [ ] [hand] Run the build workflow by hand on the institute's repository (it publishes nothing) and see it green.
- [ ] [hand] Actions settings: which actions are allowed, and whether a job may get `packages: write`.
- [ ] [hand] Secrets `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN`, if the workflow is to publish to Docker Hub.
- [ ] [hand] The image would be `ghcr.io/norwegianveterinaryinstitute/sparmvet-demo`: the organisation must allow a public package, and the pages that name `ghcr.io/evezeyl/...` or the fork (the container guide, the Dockerfile labels) are decided and corrected.
- [ ] [hand] The online documentation address `https://evezeyl.github.io/SPARMVET_VIZ/` (no longer updated) is changed only after the maintainer's yes (open question 134). Then make it ONE constant and use it in all places: `app/handlers/home_theater.py` (`_DOCS_ONLINE_URL`), `app/modules/name_budget.py`, `app/shared/file_check.py`, `assets/scripts/smoke_release_image.py`, and what expects it: `app/tests/test_docs_links.py` and the texts in `app/tests/golden/`. Search for the address again before.
- [ ] [hand] Pages is on with source "GitHub Actions"; after the push to its `main`, the site is read.
- [ ] [hand] Protection of its `main` and of `release-*` tags.

- [ ] [hand] Publish the image only after the last licence audit.
- [ ] [hand] Make and attach `SHA256SUMS.txt`; download one file back and compare.
- [ ] [hand] Check that the release exists and that each file has the right size (a failed command can look successful).
- [ ] [hand] Pull the published image and start it.
- [ ] [hand] Keep a list of who is given the release.
- [ ] [hand] The release commit is on `dev`, on both `main` branches and tagged at the institute (`release_howto.qmd` section 9); record the release in the handoff.

## 10. Withdraw a release
- [ ] Keep a private copy of the published files.
- [ ] Delete the GitHub release and its build artifacts.
- [ ] Delete the image in every registry (Docker Hub, ghcr.io).
- [ ] Tell the people on the list to stop using it and delete their copies.

## Never tested so far
Company computer, Windows 10, OneDrive, real Word, Docker Desktop, macOS, ARM computers.
