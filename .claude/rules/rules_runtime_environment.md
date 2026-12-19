---
trigger: always_on
deps:
  provides: [rule:venv_path_mandate, rule:no_discovery, rule:pinned_versions, rule:library_autonomy]
  documents: [.venv/]
  consumed_by: [.claude/knowledge/dependency_index.md]
---

# Runtime & Environment Authority (rules_runtime_environment.md)

**Authority:** Defines constraints on python environments, dependency locators, and module isolation.

## 1. System & IDE Truths (Pinned Lifecycle)

- **IDE Version:** Antigravity v1.19.6 (STABLE/PINNED).
- **OS:** Fedora 43 KDE X1 (Velocifero Compute).
- **Update Policy:** `update.mode: none` (DNF pinned). Do not attempt to upgrade generic apt/dnf OS layers outside of explicit commands.
- **VENV Enforcement:** All execution MUST occur exclusively within the `./.venv/bin/python` environment at the project root.
- **Verification Rule:** Do NOT repeatedly re-run virtual environment checks if the status is already known to be successfully locked.
- **Execution Authority**: ALL commands must prefix with `./.venv/bin/python`. Using the system `python3` is strictly PROHIBITED.
- **Path Map**: Use `tree.txt` in the root as the primary filesystem reference. Do not run `ls -R` or `find` commands to discover the project structure.

## 2. Directory Governance (The Master Root)

The following paths in the project root are the **ONLY Authorized** core operational centers. The creation of arbitrary top-level folders within `./.claude/` without explicit authorization is strictly FORBIDDEN.

**Boundary Lock (`.aiignore`):** The agent MUST strictly respect the `.aiignore` file located at the project root. Do not scan directories like `EVE_WORK`, `archives`, or `.claude/embeddings/` unless the user explicitly grants a "Border-Crossing Permit" for a specific file.

**Standing permit for `USER_DIRECTORY/` (Eve, 2026-11-30, D-0882):** every agent and the coordinator may READ `USER_DIRECTORY/` (for example the demo data in `USER_DIRECTORY/demo_data/`), from the main checkout or from a worktree by its absolute path. Read only: agents do not write, move or delete there (the app's own folder `USER_DIRECTORY/SPARMVET-VIZ_APP/` is written by the app when it runs, not by an agent). Nothing read there is copied into git, a commit, a public report or a test fixture without Eve's yes: the data may come from colleagues and may not be public. Scratch copies go under `tmpAI/` (git-ignored) only.

**Standing permit to remove old-format sessions (Eve, 2026-12-18, D-1499; the exception to "agents do not delete there" above):** an agent may remove the sessions of the app's own folder `USER_DIRECTORY/SPARMVET-VIZ_APP/` that are in the OLD format, and only those. Never source data, recipes, gallery assets or tracked files. Conditions: the recipes are adapted to the new specs, the app is retested, and the tests are adapted and checked to run correctly. [Coordinator's flag, not her words: the golden values of the per-plot comparison are saved outside git first, and Eve is told in one line what was removed.]

- **`./.claude/plans/`**: `implementation_plan_master.md` (Sole authoritative roadmap).
- **`./.claude/tasks/`**: `tasks.md` (Sole execution status authority).
- **`./.claude/knowledge/`**: Persistent codebase intelligence logs and KIs.
- **`./.claude/logs/`**: **Log Authority**. ALL session audits and daily logs MUST be stored in `./.claude/logs/audit_{YYYY-MM-DD}.md`. Content in these logs is **APPEND-ONLY**; deleting or replacing previous session entries is strictly FORBIDDEN. The creation of log files in the project root or `EVE_WORK/` is strictly FORBIDDEN.
- **`./.claude/design/studies/`**: studies (a subfolder per study) that are ongoing or that a decision rests on; a study whose result becomes definitive design is moved to `./.claude/design/` (Eve, 2026-11-21, ledger `D-0419`, `D-0421`). `./tmpAI/` and `./tmp/` are scratch: no permanent document stays only there. [The folder exists (checked 2026-12-02). Its subfolders are `demo_upload_study_2026-11`, `full_join_follow`, `lineage_scope_2026-11`, `scratch_records_2026-11`, `sessions_bring_their_data`, `staruml_text_practice`, `status_2026-11` and `whole_picture_2026-11` (the folders tracked in git on 2026-12-02). Which of them move to `./.claude/design/` is not yet decided (item 9 of `FOR_EVE/QUESTIONS.md`).]
- **`./docs/`**: The absolute single source of truth for all human-facing project knowledge, diagrams, and API boundaries.
- **`./.claude/outdated/`**: the archive of old rules and documents (ledger D-0769, D-0770). Agents do not read it as current rules: nothing there is a rule, a decision or an instruction; the live files win (`.claude/outdated/README.md`).
- **Zero-Discovery Rule**: The agent must NOT perform "exploratory" reads. If a file is not in `tree.txt` or the `Master Index`, halt and ask the user.
- **Context Loading**: Upon initialization, the agent MUST read the `Master Index` (workspace_standard.md) before any other action.

## 3. Modular Monorepo & Editable Packages (ADR-011 / ADR-016)

The `/libs/` directory contains highly autonomous logic modules. Each directory within must be treated as a wholly independent python package.

- **Editable Mode Mandate**: All core libraries (`ingestion`, `transformer`, `utils`, `viz_factory`) MUST be installed in 'Editable Mode' (`pip install -e`).
- **Dependencies (`pyproject.toml`)**: Libraries must declare their dependencies strictly inside their respective `pyproject.toml` files, bypassing archaic `requirements.txt`.
- **No Path Hacking (Testing Violation Ban)**: The use of `sys.path.append` or `sys.path.insert` is completely PROHIBITED across the entire project structure. This explicit ban **EXTENDS STRICTLY** to all testing scripts (`tests/` directories). All components, including test suites, MUST rely on standard cross-references and standard module resolution after `pip install -e`. If a test suite imports fail, fix the environment hook; do NOT hack the path.

## 4. The "Clear Lines" Library Policy — Two-Tier Dependency Model

Each library in `./libs/` is designed to be **independently installable and reusable without the UI layer**. If you want to build a different frontend (CLI tool, FastAPI service, Galaxy wrapper, Jupyter workflow), you import only the layer(s) you need. `app/` is the ONLY place that wires multiple libraries together.

### Tier 1 — Base layer: `libs/utils/`

- Zero cross-lib imports of its own: no other library of this repository and no Shiny. Third-party packages are allowed when they are declared in its own `pyproject.toml` (today polars and pyyaml). Confirmed by Eve, 2026-11-12 (ADR-099 point 16).
- May be imported by any domain library.
- **Explicit dependency rule:** Any domain library that imports from `libs/utils/` MUST declare it in its own `pyproject.toml` `[project.dependencies]`. Silent/implicit use is forbidden.

### Tier 2 — Domain layers: all other `libs/`

- **No peer-to-peer cross-lib imports.** A domain library MUST NEVER import from another domain library. `transformer` importing from `ingestion` is the canonical FORBIDDEN example.
- May import from `libs/utils/` (Tier 1) only, with explicit `pyproject.toml` declaration.
- Each library must be independently installable via `pip install -e ./libs/<name>/` with no hidden dependencies.

**Named exception — `libs/test_lab/` (ADR-084, `rules_test_lab.md` §8):** `test_lab` is a
toolbox that composes other domain libraries (`id_reconciliation`, `ingestion`) as a
one-directional consumer — no domain library imports `test_lab` back, so this does not
create the peer coupling the rule above forbids. It MUST NOT depend on `transformer`,
`viz_factory`, `blueprint_arch`, or `connector`. Any such import MUST be declared in
`test_lab/pyproject.toml` the same as any other dependency (§ below) — an undeclared
import, even inside a `try/except ImportError`, is still a violation. As of 2026-11-07
`test_lab` has no actual runtime import of either library (a stale, unused
`id_reconciliation` import was removed from `scaffolder.py`, finding F-17) — the
permission exists for when a tool genuinely needs it.

### Tier 3 — Orchestration layer: `app/` and `assets/scripts/`

- May import from any library in `./libs/`.
- This is the ONLY layer that orchestrates multiple libraries together.

**`pyproject.toml` dependency naming standard (resolved 2026-05-11):** When declaring a local lib as a dependency, use the **package name** (e.g., `"utils"`, `"ingestion"`), NOT the path form `"libs/utils"`. The path form is not a valid PEP 508 specifier — pip cannot resolve it. All four affected `pyproject.toml` files (`blueprint_arch`, `connector`, `transformer`, `viz_factory`) have been corrected. The canonical example is `ingestion/pyproject.toml` which already used `"utils"` correctly.

**`TYPE_CHECKING` guard — cross-lib type annotations:** If a domain lib needs to reference a type from another domain lib **solely for static analysis** (e.g., a function signature annotation), the import MUST be guarded by `if TYPE_CHECKING:` and never used at runtime. The injected object is passed by the caller (Tier 3 orchestration layer). Use `consumes_typeonly:` in the `@deps` block to document this pattern. Example (the file `libs/transformer/pipeline.py` that showed it was removed in commit 74abfc48): a class that annotates `DataIngestor` for type-checking only — the actual instance is injected at runtime by the caller (orchestrator or test runner). This is **not** a violation of the Clear Lines policy.

**Existing tech debt (do not expand):** All previously listed violations have been resolved. The `transformer→ingestion` item was a TYPE_CHECKING-only annotation (not a runtime violation). The `"libs/utils"` pyproject entries have been corrected. Track any new violations in `tasks.md`.

`libs/utils/` imports are the only acceptable cross-lib exception for every domain library
other than `test_lab`, and must always be declared in `pyproject.toml` using the package
name `"utils"`. `test_lab`'s named exception above is the one documented case of a
non-`utils` cross-lib dependency.

### Engine marks (stage 0, ledger D-0458)

- A source file that imports `polars`, `plotnine`, `matplotlib`, `pandas` or `mizani`, or that holds an engine's own names as data, carries the mark line `# engine: <engine> (<what>)` near its top and is listed in `libs/utils/src/utils/engine_boundary.py`. The test `libs/utils/tests/test_engine_boundary.py` fails otherwise (it walks the source tree and reads imports with `ast`; `tests/` folders are not walked).
- New code reads the names of actions from `libs/utils/src/utils/action_names.py` and the join kinds and per-step readings from `READINGS` and `FOLLOWED_JOINS` in `libs/utils/src/utils/step_effects.py`. It does not spell Polars or plotnine names in a new place.
- The map of what exists: `.claude/design/engine_boundary_map.md`.
- DECIDED, built: the marks, the list, the test. The form of the mark is PROVISIONAL. NOT decided: the stages that move the listed places (the demo comes first).

## 5. Python Interpreter Authority

- The path to the active Python interpreter MUST be defined in the deployment file in config/deployment/ (e.g., `runtime: {python_interpreter: "./.venv/bin/python"}`).
- UI components and scripts MUST fetch this path via the Bootloader rather than hardcoding environment-specific strings.
- D-0263 decides to remove the interpreter key; the wording of this rule waits for Eve (ONE-PYTHON-RULE-WORDING-1); the code still requires it (`Bootloader.get_python_path`; `deployment_template.yaml` holds it).
