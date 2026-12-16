# Study: Windows long paths of the portable release

Status: PROPOSAL for the owner. Nothing here is decided. Written 2026-12-16 by a research session. Nothing was built, run or changed; the owner decides after reading.

Labels used in every claim: **measured** (a run of ours, with the report), **read** (said in the named file or page), **reasoned** (worked out by me from read or measured facts, the arithmetic is shown), **not checked** (a lead, no evidence). Kinds of source: *official* = documentation of the maker of the thing, *repo* = our own files, *vendor* = a project's own site, tracker or mailing list, *forum* = users or moderators on a forum (weaker).

## Summary (10 lines)

1. The problem is one sum: **the folder the user picks + the name of the zip (36 characters) + the longest path inside the release must stay under 259 characters.** We control the last two, not the first (read, `assets/scripts/build_portable_release.py:298-304`).
2. The build refuses any path inside the zip longer than 135 characters (`MAX_PATH_IN_ZIP`). That number was set as "5 above the longest path of the day" (130). So every new library with a long name breaks the build: `anthropic` has 59 such paths, the longest 157 (read, task RELEASE-WINDOWS-LONG-PATHS; build log).
3. On a real Windows 11 with long paths OFF, Explorer's "Extract All" worked up to a folder of 84 characters, and in a very deep folder only 50 of 23,589 files arrived (measured, sandbox report r4).
4. Windows' own long-path switch does not rescue us: it needs administrator rights (read, Microsoft), and users report that Explorer's zip extraction still fails with it on (forum; we have not tested it).
5. The decided fix (D-1350, `anthropic.zip`) works for the full zip, but covers one library by name. It is a patch against one symptom, with the same "5 above" trap behind it.
6. **The uv way has no guard at all.** The check looks at the small source zip, not at what uv installs on the user's machine. By my count 18 `statsmodels` test-data files reach 139 characters below the zip root there, which is over the budget the guide gives to the user (84 characters) by 1 character (reasoned, not run).
7. The container has no Windows path problem inside the image (Linux). Not checked: files written into a Windows folder mounted into it.
8. Options studied: leave the library out; shorter layout; prune files; zip every pure-Python library by rule; an installer (Inno Setup 7); a first-start unpack into a short fixed folder; the Windows long-path setting; short folders for uv. Other tools mostly say "install in a short folder" (R, Anaconda) or use a per-user installer.
9. Recommendation: a **layered fix without a new kind of file for the user**: (a) a complete guard for all three ways with per-package names; (b) shorter names we control (zip name, folder names); (c) zip pure-Python libraries by rule, not by name; (d) point uv's environment to a short per-user folder. Keep the installer as the later step if tests still show depth failures.
10. Three sources that matter most: Microsoft, "Maximum Path Length Limitation" (official); `build_portable_release.py:298-344` (repo); sandbox report `tmpAI/reports/deploy_simple/sandbox_windows_r4/batch2/windows_report.md` lines 7-34 (measured).

---

## 1. Why the paths are long, how long, and where the limit comes from

### 1.1 The limit

- Windows file functions stop at **260 characters** (MAX_PATH), the drive letter and the end mark included, so 259 usable (read, Microsoft, https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation; our constant `WINDOWS_MAX_PATH = 259`, `libs/utils/src/utils/path_length.py:22`).
- Since Windows 10 version 1607 a program can go past it, but only if **both** a registry value `LongPathsEnabled=1` is set (needs an administrator, or a group policy) **and** the program says in its manifest that it is "long-path aware" (read, same Microsoft page). <!-- audit:allow-old-word -->
- Python honours it: `python.exe` and `pythonw.exe` carry the manifest flag since Python 3.6 (read, commit message of the change, https://mail.python.org/pipermail/python-checkins/2016-September/144918.html; the Python docs say an administrator must set the registry value, https://docs.python.org/3/using/windows.html). We ship Python 3.14; I did not find a page that restates it for 3.14 specifically (not checked). <!-- audit:allow-old-word -->
- `uv.exe` also carries the manifest flag in current releases (read, uv's `build.rs` shows `.long_path_aware(Setting::Enabled)`, https://docs.rs/crate/uv/0.9.28/source/build.rs), and Rust programs turn long paths into `\\?\` paths by themselves since Rust 1.58 (read, https://github.com/rust-lang/rust/pull/89174). So uv itself can write long paths without the registry value (reasoned from both). <!-- audit:allow-old-word -->
- **Explorer is the weak point.** Microsoft says: "The shell and the file system have different requirements. It is possible to create a path with the Windows API that the shell user interface is not able to interpret properly" (read, same Microsoft page). A Microsoft moderator on a user forum calls the built-in zip extraction "not as robust as other tools", and the poster had set `LongPathsEnabled=1` without effect (forum, https://learn.microsoft.com/en-us/answers/questions/5928600/windows-cannot-complete-extraction-path-length-app, 2026-06). **We have not tested Explorer with the setting on** (not checked); section 5 proposes the test.

### 1.2 The sum, and the 135

A user who double-clicks a zip and chooses "Extract All" gets this path for every file (read, `sandbox_windows.py:445-448`, `build_portable_release.py:301-302`):

    <folder the user chose> \ <zip name without .zip> \ sparmvet \ <path inside the release>

- The zip name is `sparmvet-demo-0.1.0-<8 characters>-windows`, **36 characters** (read, `current_limits.md:169`; the 36 is written into the docs and tests as a constant, e.g. `app/tests/test_release_chromium.py:466`, while the real name grows with the version string; reasoned).
- The build stops when a path inside the zip is longer than `MAX_PATH_IN_ZIP = 135` (read, `build_portable_release.py:304`, checked at `:643-644` for the Windows full zip and for the source zip only).
- Why 135: the comment says it is "5 above the longest path today" (130, a cache file of Quarto's own; 145 before the test folders of the libraries were removed, 2026-12-08), which leaves a chosen folder of at most 259 - 135 - 1 - 36 - 1 = **86 characters**, "enough for `C:\Users\first.last\Documents\some folder` and for most OneDrive folders" (read, `build_portable_release.py:298-304`; same numbers in `current_limits.md:166-169`; the tester guide says 84 because `my_data` sits beside `start.bat`, `docs/deployment/_tester_guide.md:12`).
- Consequence (reasoned): the rule is a **ratchet with 5 characters of slack**. Any new dependency whose longest path is 6 characters longer than today's longest stops the Windows build. This is what happened with `anthropic`.

### 1.3 How long the paths really are, for each way of installing

| Way | What lands on the user's disk | Longest path (below the zip folder) | What the user sees if too long |
|---|---|---|---|
| **Full zip** (way A) | `python/`, libraries, Quarto, TinyTeX, browser, app: about 23,500 files | up to 135 (guard); 130 measured 2026-12-08; `anthropic` unpacked would be 157 (59 paths over 135, read from the build log `tmpAI/reports/names_study_2026-12-15_data/round2/raw/build_windows.log:1`) | Explorer stops or loses files; in a deep folder only **50 of 23,589 files arrived** (measured, sandbox r4, `windows_report.md:34`) |
| **uv way** (way B) | the 7 MB source zip, then **uv builds `.venv` inside the unzipped folder** at the first start, plus Quarto, TinyTeX, browser | see 1.4: statsmodels test data 139, `anthropic` unpacked 156, both below the zip root | nothing checks it; trouble would come later (copy, delete, antivirus), not measured |
| **Container** (way C) | image on a Linux file system (Docker Desktop on Windows keeps it in a Linux virtual machine) | no Windows limit applies inside the image (reasoned; the branch builder's note says "Linux has no limit", worktree `tmpAI/progress.md:8`) | the user's own mounted folders `my_data` and `recipes` are Windows folders; the app writes up to 120 characters below `my_data` (read, `path_length.py:27`); whether the Windows limit bites there: **not checked** |

Measured on a real Windows 11 (sandbox, long paths OFF, ordinary user), full zip:

- chosen folder of 84 characters (app folder 130): all 23,589 files unpacked in 449 s, longest file on disk 252 characters, app starts, demo recipe opens, export works (measured, r4 `windows_report.md:7-28`);
- one character more (app folder 131): all files unpacked, longest 253, the app stops at the start with a plain sentence that says where to move the folder (measured, same report lines 29-32);
- a 116-character folder: only 50 of 23,589 files arrived (measured, lines 33-34).

The 435-449 s for the unpack is a cost of its own (23,589 small files), not only a path matter.

### 1.4 The uv way in numbers (reasoned from measured and read inputs)

The source zip has the same top folder `sparmvet`, and its name is `sparmvet-demo-0.1.0-<8>-source`, 35 characters (read, sandbox report r2 `windows_report.md:133`). `uv run` puts the environment in `sparmvet\.venv` beside `pyproject.toml` (read, `release/start-uv.bat:8`, uv docs https://docs.astral.sh/uv/reference/storage/). So a file of the library tree lands at:

    chosen + 1 + 35 + 1 + 33 ("sparmvet/.venv/Lib/site-packages/") + path inside the package

- **statsmodels test data** (the package is a dependency of plotnine and is pinned to 0.14.6 in `pyproject.toml:44`). I counted from the file list of the repository's `.venv`: the longest file name is `macrodata_jmulti_ncs_granger_causality_realcons_realgdp.txt` (59), the folder part `statsmodels/tsa/vector_ar/tests/JMulTi_results/` is 47, so 106 inside site-packages and **139 below the zip root**; there are exactly 18 such files (6 variants x 3 pairs), which agrees with the 18 paths of the builder's report. (The builder wrote "about 144"; the same arithmetic gives the 145 of the 2026-12-08 measurement when the old top folder name `sparmvet-demo` and `python/Lib` are used. Both numbers are over 135.) The full zip drops these files with `prune_test_folders` (read, `build_portable_release.py:307-325`); the uv way does not (read, worktree `tmpAI/progress.md:10`).
- Full path = chosen + 176. With the 84-character folder the guide advises: 84 + 176 = **260, one over 259** (reasoned). The chosen folder would have to be at most 83.
- **`anthropic` unpacked** (the library the decided fix packs as a zip): longest 157 in the full zip, so about 156 with `.venv`; chosen + 193, so the chosen folder could be at most **66** characters (reasoned). The branch fixes this by installing `anthropic` as a zip also in the uv way (worktree `release/start-uv.bat:7-8`).
- uv's own cache is `%LOCALAPPDATA%\uv\cache\archive-v0\<id>\...` (read, uv docs). With a user name of 10 characters: `C:\Users\first.last\AppData\Local\uv\cache\archive-v0\` is 54 characters, an id of about 22 characters (estimate), and the 123 characters of the `anthropic` tree give about **200** (estimate; the builder's number agrees). That is under 259 with about 59 characters of room for a longer user name, and it does not depend on the folder the user unzipped into. A uv bug "too long cache filenames" was closed in 2026-02 by naming wheels in the cache by a hash (read, https://github.com/astral-sh/uv/issues/2410, commit fb35875).
- Nothing in the code checks the uv way's disk layout: the check runs on the staging folder of the source zip, which holds no `python/` and no `.venv` (read, `build_portable_release.py:643-644`; the scout notes the same).

### 1.5 Where the long names come from

- The long ones are **library layout we do not control**: `anthropic/types/beta/organization/claude_code/managed_settings/beta_claude_code_managed_settings_organization_mode_param.py` (157 in the zip, read, build log), `statsmodels` test data (139-145), and Quarto's own cache `quarto/share/deno_std/cache/remote/https/cdn.skypack.dev/<64 hex>` (130, read, `build_portable_release.py:300`).
- The parts **we control**: the zip name (36), the top folder (`sparmvet`, 8 + 1), the prefix `python/Lib/site-packages/` (25), and the 5 characters of slack.

---

## 2. Does the user's own file structure stay as it is?

The user's data and recipes live in `my_data/` and `recipes/` **beside `start.bat`**, or in any folder named in `sparmvet_settings.yaml` (`user_data`, `data_analysis_recipes`; read, `release/sparmvet_settings.yaml:28-30` and its comments). The guide's update steps are: unpack the new version into a new folder and copy `my_data` over (read, `sandbox_windows.py:26`, scenario `update`).

| Option | Do `my_data` and `recipes` stay where they are? |
|---|---|
| Leave a library out, zip it, prune files, shorter names inside the zip, shorter zip name | **Yes.** Same folders, same update steps. Only the name of the unpacked folder changes if the zip name changes (the guide and the update steps name it; reasoned). |
| uv's environment in a short per-user folder | **Yes** for the user's files. The environment (not the data) moves out of the unzipped folder. |
| Installer, per-user | **No, not by default**: the program goes under the user's profile (Inno Setup's per-user default is `%LOCALAPPDATA%\Programs`, from memory, not checked in a source); data beside `start.bat` would sit inside the program folder, which an update or uninstall can wipe. The default for `user_data` would have to move, for example to Documents, and the update steps would change. D-1069 ("storage defaults to the folder where the app is, simple, with a simple way to choose other folders") would have to be reopened (read, `release_howto.qmd:35`). |
| First-start unpack into a short fixed folder | Same question as the installer: the program is unpacked elsewhere, so `my_data` should not be beside it. |
| Long-path setting | Yes, nothing moves. |

---

## 3. Options

For each: what it is, what the user sees, pros, cons, evidence. "Fixes" says which of the three ways it helps.

### 3.1 Leave the library out of the release (optional extra)

- **What.** `anthropic` and `keyring` become an optional group in `pyproject.toml`; the release build exports the lock without it. The Claude helper is OFF in the release (`release/app_features_release.yaml:10,12`, read), and the code imports `anthropic` only when the API backend is used and `keyring` only where it is offered (`app/blueprint/helper_access.py:8,35`, read). Nothing the release shows needs them.
- **Fixes:** full zip yes; uv way yes (it installs only what the lock says for the chosen group); container yes. Also removes about 3,561 files and 20 MB of `anthropic` (read, worktree `tmpAI/progress.md:4`) and its new dependencies `httpx2` and `opentelemetry-api` (read, `uv.lock:42-51`).
- **Pros.** Simplest. Fewer files, less unpack time, less to scan for licences. No new loading mechanism to test.
- **Cons.** D-1166 says BLUEPRINT and TEST_LAB come into the app "as soon as possible" and the helper belongs to BLUEPRINT (read, scout report `tmpAI/reports/release_windows_long_paths_facts.md:50-55`). When the helper is switched on, the library must come back, and then the long paths come back with it. So this **postpones** the problem; it does not remove it. Also, D-1350 (pack as `anthropic.zip`, with this option as the fallback (a)) is already decided and built on a branch.
- **Counter-argument to myself.** If the helper stays off in every release for months, this is the cheapest option and the least risky one.

### 3.2 A shorter folder layout in the zip

- **What.** Shorten the parts we control: (a) the **zip file name**, 36 characters today, because Explorer makes a folder with that name (version and commit can go in `VERSION.txt` and on the release page); (b) the prefix `python/Lib/site-packages/` (25 characters) by installing the libraries in a short folder and letting `launch.py` put it on the import path (it already adds paths itself; the app runs Python with `-I`, which ignores `PYTHONPATH`, so this is done in code; read, `start.bat:6`, and `launch.py:44-54` in the worktree); (c) the top folder `sparmvet`.
- **What it buys (computed with the formula of 1.2):**

| Change | Chosen folder allowed |
|---|---|
| today: zip name 36, limit 135 | 86 |
| zip name 16 (`sparmvet-windows`), limit 135 | 106 |
| zip name 16 and the longest path pulled down to 115 (e.g. by pruning Quarto's cache; not checked whether safe) | 126 |

- **Fixes:** full zip yes; uv way: the zip-name part yes, the `.venv` part no.
- **Pros.** The user sees nothing new. Gives a **comfortable slack** instead of 5 characters. Cheap. Tests and docs that hold the numbers already exist (`app/tests/test_path_limits_docs.py:40-43`).
- **Cons.** The tree stays fragile in principle: the slack is bigger, not structural. The docs, tests, the guide and the sandbox scripts read the 36 and the zip name, so several places change together. A zip name without version is worse for people who keep several downloads (the guide already says two versions must not go into the same folder, `release_howto.qmd:72`).

### 3.3 Prune files that are never used

- **What it is already:** the build removes folders named `tests` or `test` from the installed libraries (read, `build_portable_release.py:307-325`; 101 folders and 3,302 files on 2026-12-08, read in the scout's note of `build_windows2.log:6`). More could go: `__pycache__` folders of other systems, `*.pyi`, docs, in Quarto the remote cache of `deno_std`. Not checked: whether any of these is read when the app runs.
- **Fixes:** the full zip. For the uv way the pruning would have to be done by our start script after `uv sync`, and I do not know whether uv then repairs the environment at the next start (not checked).
- **Pros.** Shrinks size and unpack time (the unpack is 435-449 s for 23,589 files, measured).
- **Cons.** Does nothing for a library whose **source** is long (`anthropic/types/beta/...`): that is not test data. Risk: a folder named `test` that a library really imports (the code says so itself, `build_portable_release.py:313`). Good as hygiene, not as the solution.

### 3.4 Zip the pure-Python libraries by rule (the idea of D-1350, made general)

- **What.** `anthropic.zip` is loaded by Python's `zipimport` (read, worktree `tmpAI/progress.md:5-6`). The rule could be: **every installed package that has no compiled file** (`.pyd`, `.so`, `.dll`) and a path longer than N goes into a zip automatically. Python can import `.py` and `.pyc` from a zip, **not** `.pyd` or `.so` (read, https://docs.python.org/3/library/zipimport.html).
- **Fixes:** full zip yes; uv way yes if start-uv builds the zip the same way (the branch does it for `anthropic` with `uv sync --no-install-package`, read, worktree `start-uv.bat:8`); container not needed.
- **Pros.** Today it is a patch by name; the rule would catch the **next** pure-Python library without a person noticing. One file instead of 3,561: faster unpack.
- **Cons.** Importing from a zip without `.pyc` is slower: the builder measured about 6 s against 2-3 s with a cache, at the first use of the helper (read, worktree `tmpAI/progress.md:9`); the docs say Python never writes `.pyc` into a zip (read, zipimport page). Putting precompiled `.pyc` into the zip would fix that (reasoned; needs the same Python minor version; not checked). Compiled libraries (numpy, polars, pyarrow, scipy, matplotlib, pillow) cannot be zipped, so the rule has an end: the guard (section 4) must say so when such a package gets too long. A package that reads its own data files from its folder (`__file__`) can break inside a zip (reasoned); the build test must start the app and use the library, as the branch does for `anthropic`.

### 3.5 An installer in place of the zip

- **Inno Setup 7** (vendor, https://jrsoftware.org/files/is7-whatsnew.htm): version 7.0.0-beta (2026-05-18) "removes MAX_PATH limitations": Setup and Uninstall work with extended-length paths in all operations; 7.1.0 (2026-08-12) fixed archives with paths of 260 or more; 7.1.1 is the newest on that page (2026-10-28). `PrivilegesRequired=lowest` gives an install with no elevated process (same page). Inno Setup 6 and earlier used the `\\?\` workaround and had problems (vendor forum, https://groups.google.com/g/innosetup/c/O2dnbpb2K2Q). **NSIS**: long-path support is an open, untested request (vendor tracker, https://sourceforge.net/p/nsis/bugs/1304). **Briefcase** (BeeWare): makes a per-user MSI with no elevated rights by default (vendor docs, https://briefcase.beeware.org/en/stable/reference/platforms/windows/); how an MSI handles long paths: **not checked**. **PyInstaller**: had a long-path bug in its bootloader and has had a manifest option since 4.2 (vendor tracker, https://github.com/pyinstaller/pyinstaller/issues/5615); not examined further because D-1066 says no frozen executable. <!-- audit:allow-old-word -->
- **What the user sees.** One `.exe` to double-click, a short wizard, a Start menu entry, an uninstaller. The program lands in a fixed place, so the path budget no longer depends on where the user unzips: for `C:\Users\first.last\AppData\Local\Programs\SPARMVET-VIZ` (55 characters, computed) the tree could use 203 characters instead of 135.
- **Fixes:** the full zip's folder problem **structurally**. The uv way and the container are not changed.
- **Pros.** The way conventional Windows software does it; probably faster than Explorer's unpack (reasoned, not measured); no Explorer in the loop.
- **Cons.** An unsigned `.exe` meets SmartScreen and company application blocking; today's `start.bat` already meets them (the guide says so, `_tester_guide.md:15`) but an installer is a bigger step. D-1066 ("no frozen executable") and D-1064 (no administrator, at most three steps) must be reopened or confirmed (read, `release_howto.qmd:31-33`). A signing certificate costs money and time (not checked). It moves the data default (section 2). It is one more thing to build, sign, test and document, and the project's Windows test (`sandbox_windows.py`) is built around zip, Explorer and `start.bat`.

### 3.6 First-start unpack into a short fixed folder (a small installer of our own)

- **What.** The zip holds a few small files: `start.bat`, a tiny Python (the official embeddable zip is "a minimal Python environment" meant to be part of another application, read, https://docs.python.org/3/using/windows.html) and **one big inner archive**. At the first start a script unpacks the inner archive with Python's `zipfile` and `\\?\`-prefixed paths into a short folder such as `%LOCALAPPDATA%\sparmvet\<version>`. Explorer only ever unpacks a handful of files, so the folder depth the user chose no longer matters.
- **Fixes:** the full zip structurally; no new `.exe`, no signing.
- **Pros.** Keeps "unzip, double-click". Uses only things we already ship. Avoids Explorer's weak point. `\\?\` paths work without the registry value (read, Microsoft page).
- **Cons.** Two copies of the release on disk for a while (about 1.9 GB unpacked, twice), and a longer first start. A real piece of code to write and test; our own unpack program is a new place for bugs (a half-unpacked folder after an interruption; the launcher already has such cases for Quarto and TinyTeX, `current_limits.md:152`). Data should not live beside the program (section 2). How antivirus treats a program that unpacks 23,000 files at the first start: **not checked**.

### 3.7 The Windows long-path setting

- **What.** Registry value `LongPathsEnabled=1` or the group policy "Enable Win32 long paths" (read, Microsoft).
- **Pros.** No change in our files. Python and uv are already ready for it (1.1).
- **Cons.** **Needs an administrator** (read, Microsoft, Python docs). Our users often have none; the project decided "no administrator rights" (D-1064, read `release_howto.qmd:31`). It changes only programs that opt in (read, Microsoft). Explorer's zip unpack is reported not to honour it (forum, 1.1; **not tested by us**). The R maintainers say the same kind of thing about their own project: "many other applications and some parts of Windows don't support long paths", so many users will not enable them, and they offered a mapped drive as a workaround (read, R-devel reply, https://stat.ethz.ch/pipermail/r-devel/2023-February/082331.html).
- **Use.** Not as a solution. At most a line in the guide for people whose IT department has already switched it on, and a test (section 5) to know what it does.

### 3.8 Short folders for uv (way B)

- **What.** `start-uv` sets `UV_PROJECT_ENVIRONMENT` to a short per-user folder (for example `%LOCALAPPDATA%\sparmvet\env-<version>`), optionally `UV_CACHE_DIR` and `UV_PYTHON_INSTALL_DIR` (read, uv docs https://docs.astral.sh/uv/reference/storage/: all three variables exist and change where uv puts the environment, the cache and its Pythons; the uv docs on the variables warn that with one absolute path shared by several projects "the environment will be overwritten", https://docs.astral.sh/uv/configuration/environment, as quoted in a search result).
- **Fixes:** the uv way only: its `.venv` no longer depends on the unzip folder. `C:\Users\first.last\AppData\Local\sparmvet\env-0.1.0\Lib\site-packages\` is about 71 characters (computed), + 106 for statsmodels = about 177, + 123 for `anthropic` = about 194; both under 259, with room of about 65 characters for a longer user name (reasoned).
- **Pros.** Little code (a few lines in `start-uv.bat` and `start-uv.sh`). Does not change the full zip. uv already needs the profile folder for its cache.
- **Cons.** The environment is no longer "in the folder": deleting the unzipped folder does not delete it (the guide must say so). A version in the folder name avoids the overwrite problem and costs disk. It depends on the length of the user name (the same dependence as uv's cache today).

### 3.9 Other ways found

- **A mapped drive** (`subst`) so that the app folder starts at `X:\`: the R maintainers' advice (read, R-devel reply above). Not for us: a user would have to do it.
- **Tell the user, and refuse early:** what we already do for the app folder at the start (read, `launch.py:143-153`). It shows the problem but cannot unpack a zip that Explorer has already broken.
- **Anaconda / Miniconda** say: install in a folder with only ASCII characters and no spaces such as `C:\anaconda` (vendor, https://www.anaconda.com/docs/getting-started/reference/faq.md); I found no length check in their pages (not checked). **conda-store** wants a check of "base path + intermediate directories + hashed name <= 255" (vendor tracker, https://github.com/conda-incubator/conda-store/issues/611): the same sum as ours, as a configuration check.
- **WinPython, Posit/RStudio, Jupyter Desktop:** I found nothing on how they handle it (not checked). So there is no established "portable Python app" solution I can copy; the two patterns I found are "short install folder, said clearly" and "a per-user installer".

---

## 4. Keeping the next dependency from bringing the problem back

### 4.1 What exists

- `too_long_paths` and `refuse_long_paths` stop the build for the **Windows full zip and the source zip** when a path is over 135 (read, `build_portable_release.py:328-344, 643-644`). A test builds a fake tree and checks the refusal (`app/tests/test_release_chromium.py:453-466`) and tests keep the numbers of the docs equal to the constants (`app/tests/test_path_limits_docs.py:40-43`, `app/tests/test_runtime_paths.py:177`).
- The check runs on **any** computer for `--platform windows` (the Windows packages are installed from wheels made for Windows; read, `release_howto.qmd:55`, `build_portable_release.py:286-295`), so the cheap Linux job could run it. Not checked: whether the workflow does so today (the Windows job does: `portable-release.yml:43,76`).
- The launcher checks the folder the user put the release in, at the start (read, `launch.py:143-153`), and the app checks every path it writes (read, `path_length.py`).

### 4.2 What is missing (reasoned)

1. **The uv way is not covered.** The disk layout there (`.venv`, uv's installed packages) is never built at build time. Fix: the build already knows how to install the Windows wheels into a stage (`install_libraries`, `:286-295`); do it once more into a stage named like the uv layout (`sparmvet/.venv/Lib/site-packages`) and measure it with the same function. Measure it with the packed libraries left out, as the start script does.
2. **The ratchet.** The limit should come from a **promise**, not from today's longest path: for example "the release works from a folder of up to N characters" (the owner chooses N), and the limit is derived: 259 - N - 1 - len(zip name) - 1. A test then fails if someone changes the zip name or the top folder and the promise breaks. The 36 stops being a hidden constant.
3. **The message does not name the package.** The error says the longest path and the count. It should group the paths by top-level package and say for each: how many files, the longest, whether the package has compiled files (can be zipped) or not. That turns "59 paths too long" into "package `anthropic`, pure Python, 59 files: add to the zip list" or "package `xyz`, compiled, 12 files: cannot be zipped, decide".
4. **A real Windows check of the layout** is only in the sandbox (section 5). GitHub's Windows runner unpacks the zip with Python's `zipfile`, not Explorer (read, `smoke_portable_release.py:64`), and Python's unpack copes with long paths when the runner has the setting on. The default of the runner image is **not confirmed** by an official source (a community answer says it is on; not checked). So the runner cannot catch what Explorer does. Add one step that prints the registry value to the log, so we know what the runner is.
5. **Lock changes.** A dependency enters through `uv.lock`. A test that runs the guard on the **lock** (exports the Windows requirements, installs into a stage, measures) fails in the pull request that adds the library, not at release time. The cost is a download of the Windows wheels (a few hundred MB; the whole Windows zip is 545 MB, `release_howto.qmd:21`; the size of the wheels alone was not measured); a cache in CI is possible.

---

## 5. How each option is tested on a real Windows

What exists and what it tells (read, `assets/scripts/sandbox_windows.py`):

- A Windows 11 in rootless podman with KVM, an **ordinary user**, Defender and firewall on, **long paths OFF** (measured, report r4 line 7). The zip arrives with the Mark of the Web, **Explorer's own "Extract All" call** is used (`:445-471`), the app is started like a double-click, and a real Edge is driven. Scenarios `unpack`, `start`, `walk`, `longpath` (three folders: at the limit, one over, far over), `uv`, `update`, `offline` (`:19-29`, `:664-710`).
- It measures what we need: the number of files that arrived against the number in the zip, the longest path on disk, and the time.

For each option:

| Option | Test on the real Windows |
|---|---|
| Leave the library out / zip by rule / prune | Build the Windows zip (the guard runs at build); `unpack` and `longpath` at 84, over, and far over; `start` and `walk`; **a test that the library is loaded** when it is present (the branch added an `anthropic` check to the walk, read, worktree `tmpAI/progress.md:25`). For a zipped library also the first-import time on Windows (not measured there). |
| Shorter layout | Same scenarios with the new zip name; the numbers of the scenario `longpath` are written into the script from the name (`:672-676`), so they follow the name. Add a case at the new limit and one over. |
| uv's short folders | Scenario `uv` at the deepest folder that the full zip allows (and at 83, 84, 86 characters); after the change the `.venv` path must not move with the folder; then delete the unzipped folder in Explorer and with `Remove-Item`. |
| Installer or first-start unpack | New scenarios: install as the ordinary user (silent switches of the installer), start from the Start menu or the unpacked folder, update over an old version with the data kept, uninstall, run again from a deep folder (must work, since depth no longer matters). |
| Long-path setting | New scenario `longpath_on`: set `LongPathsEnabled=1` in the guest with its administrator account (not checked how the sandbox gets one), restart, repeat the 116-character unpack. **This settles the one claim about Explorer that rests on forums.** Cheap, and worth doing first. |

GitHub Actions: the Windows runner builds the full zip and the guard runs there; the smoke test starts the app from a fresh folder with Python's unzip, so it shows that the zip **works**, not that **Explorer can unpack it** (4.2 point 4). It is good for the guard and for the uv way, not for Explorer.

---

## 6. Recommendation (the owner decides)

### What I recommend

A layered fix, in this order, with no new kind of file for the user:

1. **Make the guard complete (4.2 points 1, 2, 3).** Cover the uv way, state the promise (the folder length the user can use), name the packages. This is what stops the problem coming back and it costs the least. It should come **before** any other change, because it also tells us how big the others need to be.
2. **Shorten what we control (3.2),** at least the zip file name. It gives about 20 characters of slack for free and removes the "5 characters" situation.
3. **Keep D-1350 (`anthropic.zip`) and make it a rule (3.4)** for pure-Python packages. Keep leaving the library out (3.1) as the fallback the owner already named, and as the cheapest answer if the helper stays off in the release.
4. **For the uv way, set the environment to a short per-user folder (3.8).** This makes way B independent of the unzip folder.
5. **Run the `longpath_on` test (section 5)** to learn what Explorer really does with the setting on. Then write one honest line in the guide.
6. **Do not build an installer now.** Reconsider it (3.5 or 3.6) if, after 1 to 4, the Windows tests still show failures in deep folders, or if the owner wants a conventional install.

Reason: the root cause is a sum with three parts. The user's folder is not ours. The two parts we control (zip name, our own layout) are cheap to shrink. The third part, the library tree, can only be kept honest by a **guard that measures every way of installing and names the culprit**, because libraries will keep growing (`anthropic` alone added 3,561 files in one lock update, read, worktree `tmpAI/progress.md:4`). This keeps D-1064 (no administrator), D-1066 (no `.exe`), D-1069 (data beside the program) and the update steps as they are.

### Counter-arguments

- **It is still a ratchet, only with more slack.** A bigger promise is a bigger number to defend. If the owner wants the problem to be **impossible**, only 3.5 or 3.6 do that, because they take the user's folder out of the sum. The cost is a new thing to ship, test and explain, and a change of where data lives.
- **Explorer's unpack stays slow and fragile** (435-449 s for 23,589 files, measured; 50 files arrive in a very deep folder). The layered fix does not touch it. An installer or a first-start unpack does.
- **Zipping libraries makes the app slower at first use** and adds a loading path that must be tested for each library; a library that reads its own folder can break (3.4).
- **uv in a profile folder** hides the environment from the user, and the uv way then depends on the length of the user name, as uv's cache does today (3.8, 1.4).
- **My arithmetic for the uv way is not a measurement.** The sandbox has run the uv scenario only from a short folder (read, sandbox reports, `C:\sparmvet\uv\...`); nobody has run it at 84 characters. It is a quick, cheap test (section 5) and should be done before the owner takes the finding as a fact.

### Decisions the owner has to take

1. The **promise**: how long a folder may the user choose (today 86 by construction; 106 or more if the zip name is shortened)?
2. Keep the version and commit in the **zip name**, or move them into `VERSION.txt` and the release page?
3. The helper in the release: keep D-1350 (zipped), or leave it out until D-1166 needs it?
4. The uv environment in a short **per-user folder**, yes or no?
5. Installer or first-start unpack: **not now**, or study one of them further (it reopens D-1066 and D-1069)?

---

## Sources

Repository files (read):

- `assets/scripts/build_portable_release.py:279-344, 625-652` (requirements export, `MAX_PATH_IN_ZIP`, pruning, the guard and where it runs)
- `assets/scripts/sandbox_windows.py:1-36, 440-495, 664-710` (real Windows test)
- `assets/scripts/smoke_portable_release.py:64`; `.github/workflows/portable-release.yml:43-87`
- `libs/utils/src/utils/path_length.py` (the 259, the budgets)
- `release/launch.py:143-153`; `release/profile.toml`; `release/start.bat`, `release/start-uv.bat`; `release/sparmvet_settings.yaml`; `release/app_features_release.yaml:10-13`; `assets/containers/Dockerfile`
- `docs/deployment/release_howto.qmd:15-76`; `docs/deployment/_tester_guide.md:5-23`; `docs/deployment/dependencies.qmd:25`
- `.claude/design/current_limits.md:155-184` (the numbers, in one place); `.claude/knowledge/decision_ledger.md` lines of D-1350, D-1351; `.claude/tasks/tasks.md:61` (RELEASE-WINDOWS-LONG-PATHS)
- `pyproject.toml:9-23, 39-45`; `uv.lock:38-55`; `app/blueprint/helper_access.py:8,35`
- `app/tests/test_path_limits_docs.py:40-43`; `app/tests/test_release_chromium.py:453-466`; `app/tests/test_runtime_paths.py:177`
- Scout facts: `tmpAI/reports/release_windows_long_paths_facts.md`
- Builder notes: `.claude/worktrees/release-anthropic-zip/tmpAI/progress.md` (branch commits 41dc8659, 3bed0172; not merged into `dev` when this was written: the main `release/launch.py` has no `PACKED_LIBRARIES`)
- Measured Windows runs: `tmpAI/reports/deploy_simple/sandbox_windows_r4/batch2/windows_report.md` lines 7-34 (and r2 for the uv zip name); build log `tmpAI/reports/names_study_2026-12-15_data/round2/raw/build_windows.log:1`

Web (kind in brackets):

- Microsoft, Maximum Path Length Limitation (official): https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation
- Python docs, Using Python on Windows (official): https://docs.python.org/3/using/windows.html
- Python commit "Opt-out of MAX_PATH on Windows 10", 2016 (official project mailing list): https://mail.python.org/pipermail/python-checkins/2016-September/144918.html
- Python docs, zipimport (official): https://docs.python.org/3/library/zipimport.html
- uv docs, storage and environment variables (official): https://docs.astral.sh/uv/reference/storage/ and https://docs.astral.sh/uv/configuration/environment
- uv `build.rs` with the long-path manifest (vendor source): https://docs.rs/crate/uv/0.9.28/source/build.rs <!-- audit:allow-old-word -->
- uv issue "Too long cache filenames" (vendor tracker): https://github.com/astral-sh/uv/issues/2410
- Rust pull request on long paths (vendor): https://github.com/rust-lang/rust/pull/89174
- Inno Setup 7 release notes (vendor): https://jrsoftware.org/files/is7-whatsnew.htm ; older problems: https://groups.google.com/g/innosetup/c/O2dnbpb2K2Q
- NSIS bug 1304 (vendor tracker): https://sourceforge.net/p/nsis/bugs/1304
- Briefcase Windows docs (vendor): https://briefcase.beeware.org/en/stable/reference/platforms/windows/
- PyInstaller long-path issue (vendor tracker): https://github.com/pyinstaller/pyinstaller/issues/5615
- R-devel reply on long paths, 2023 (vendor mailing list): https://stat.ethz.ch/pipermail/r-devel/2023-February/082331.html
- Anaconda FAQ (vendor): https://www.anaconda.com/docs/getting-started/reference/faq.md ; conda-store issue 611 (vendor tracker): https://github.com/conda-incubator/conda-store/issues/611
- Microsoft Q&A threads on Explorer and zip extraction (forum): https://learn.microsoft.com/en-us/answers/questions/5928600/windows-cannot-complete-extraction-path-length-app and https://learn.microsoft.com/en-us/answers/questions/5621313/file-explorer-long-path-enable
- West Wind blog on unpacking zips into long paths (blog, one author): https://weblog.west-wind.com/posts/2025/Jun/22/Unpacking-Zip-Folders-into-Windows-Long-File-Paths

## What I could not verify

- Whether **Explorer's "Extract All" works with `LongPathsEnabled=1`**: only forum reports, no test of ours (proposed test `longpath_on`).
- The **uv way at a deep folder** on a real Windows: my numbers (139 for statsmodels, 156 for `anthropic`, chosen folder at most 83 and 66) are arithmetic from file lists and measured zip names, not a run. The repository's `.venv` is a Linux one; I assumed the same statsmodels version as the lock pins (0.14.6).
- The builder's "about 144" for the statsmodels path in the uv way; my count is 139.
- That the **Windows full build with `anthropic.zip`** passes the 135 guard: the builder's Windows build and Windows sandbox run were still pending (worktree `tmpAI/progress.md:36-37`); the longest path left in the Windows tree after the change is unknown.
- The default of the GitHub `windows-latest` runner for `LongPathsEnabled`.
- Files the app writes into a **Windows folder mounted into the container**.
- Inno Setup's per-user default folder and the behaviour of antivirus with a first-start unpack; how an **MSI** or **MSIX** treats long paths; Windows' built-in `tar` on long paths.
- What **WinPython, Posit/RStudio and Jupyter Desktop** do (I found nothing); the R project blog post of 2023-03-07 could not be fetched (only a redirect), so I used the R-devel reply.
- Which other files in the Windows tree are near 135 (only the Quarto cache file is named, from the 2026-12-08 measurement).
- Whether pruning Quarto's remote cache, or other files, is safe.
