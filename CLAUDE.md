# SPARMVET_VIZ — Agent Protocol

**Environment:** Fedora 43 | Python: `./.venv/bin/python` | Shiny for Python

All agent intelligence lives under `.claude/`. This file is the entry point.

---

## 1. Vocabulary

| Term | Meaning |
|---|---|
| **User space** | HOME, BLUEPRINT, TEST_LAB, GALLERY — user-facing areas of the app |
| **Code module** | A Python file that implements part of a user space (e.g. `wrangle_studio.py`) |
| **Data analysis recipe** | A YAML file that defines how data becomes plots: the inputs, the tier steps, the joins and the plots |
| **App features** | A named set of feature flags that decides what the user may do (a file in `config/app_features/`) |

Never mix user-space and code-module vocabulary. Design discussions lead with user spaces; implementation discussions lead with code modules.

---

## 2. Model & Effort Recommendations

For every task discussed or created, recommend the appropriate model and thinking effort using inline tags: `[haiku/low]`, `[sonnet/medium]`, `[opus/high]` etc.

| Task type | Model | Effort |
|---|---|---|
| Mechanical edits, scripting, file moves, formatting | `haiku` | `low` |
| Standard implementation, single-file bug fix | `sonnet` | `low` |
| Multi-file implementation, new feature within existing pattern | `sonnet` | `medium` |
| New module, cross-file refactor, complex bug | `sonnet` | `high` |
| Architecture decisions, ADR authoring, novel design | `opus` | `high` |
| Ambiguous cross-cutting concerns, new user space design | `opus` | `max` |

Apply this to existing tasks in `.claude/tasks/tasks.md` when reviewing them. New tasks must always carry a tag.

### 2.1 Dispatching agents (Eve, 2026-11-14)

When one session coordinates other agents (subagents started with the Agent tool). How to start and use it: `.claude/workflows/agent_dispatch_howto.md`. The agents are defined in `.claude/agents/` (model, effort and tools are fixed there).

- **A session becomes the coordinator when it runs `-coordinate`, whatever its model** (Eve, 2026-11-14, changed 2026-11-25: she chooses Fable or Opus in the drop-down). A Fable session runs `-coordinate` by itself as its first action; an Opus session needs it typed. Once in coordinator mode you work as the `coordinator` agent (`.claude/agents/coordinator.md`): you plan, order, dispatch, review reports, merge, report. You do not write code or tests, do not run test suites or audits, do not read large files, do not edit records. You do it yourself only: answer Eve, plan, write a brief, read up to 100 lines to write it, a one-line fix, a merge, a `git` command. Everything else goes to a worker, and when unsure you delegate. Bash is for git only (`git status`, `log`, `diff --stat`, `worktree add`, `merge`, `branch`); a test suite, an audit, a script, `shiny run` or `quarto` is always run by the `reviewer` or a builder, and the hook refuses it otherwise. A session that has not run `-coordinate` is not a coordinator and works as usual. No dispatched agent is ever Fable; the panel viewpoints run on Sonnet unless the call names `model: opus` (explicit choice of Eve; when a brief does not name the model of a panel viewpoint, ask Eve).
- **Start independent tasks together, in one message**, and give each worker its model (the `builder`, `builder-opus`, `scout`, `scribe`, `reviewer` agents carry it) and the effort of its tag. Wait for the reports; never repeat a running worker's job.
- **Only the coordinator may be a Fable model, and only one Fable agent runs at a time.** A dispatched agent is never Fable. Reason: three Fable workers used the whole session quota in one batch, the work stopped until the quota came back, and the coordinator was blocked too.
- **A dispatched agent runs on the model and effort of its task tag** (the table above; `haiku` or `sonnet` for almost everything). An `opus` worker only when the tag says `opus`, and then one at a time.
- **At most 3 agents at once** (5 only for read-only work), each in its own git worktree and branch, on files no other agent edits. The `reviewer` reviews every diff; the coordinator merges one branch at a time and has the `reviewer` run the full headless suite and the selected browser tests before each merge; the full browser list runs on dev, at any time of day (D-0798, D-1011).
- **An agent only implements what is decided.** A choice that is open goes back to Eve with the options; the agents never decide.
- A stopped agent is continued by a new agent of the right model **in the same worktree**, so that no work is lost.
- **The coordinator only coordinates** (Eve, 2026-11-14): it writes the briefs, reads the reports, decides the order, merges, and reports to Eve. Everything another agent can do is handed to a lighter agent that reports back: writing code and tests, running the test suites and the audits (the controls), surveys, reviews of a diff, the records (`tasks.md`, the handoff, the dependency index), preparing files for Eve. The coordinator does a thing itself only when briefing it would cost more than doing it (a one-line fix, a merge). Reason: the coordinator is the most expensive model; its tokens are for judgement, not for work.
- Every worker keeps a short progress note in its worktree (`tmpAI/progress.md`: done, next, findings), so that a stop loses nothing.
- **Changing model or effort during a task** (Eve, 2026-11-14): the coordinator stops the worker, reads its progress note, and starts a new worker of the other agent or effort in the same worktree with a new brief (done, next, instructions). Never two workers on one worktree.
- **Open choices go to a decision panel** (Eve, 2026-11-14): when a choice has two or more valid approaches, the coordinator starts, at once and for one round, two or three viewpoints (they only recommend; scratch checks only under `tmpAI/panel/`): `panel-scientist` (scientist and data scientist: correctness, transparency, reproducibility), `panel-architect` (software architect: ADRs, boundaries), `panel-developer` (developer: effort, risk, order; merged into the architect when the question is small), `panel-user` (a user who is not a developer: is the information needed to choose shown in plain words) and `panel-statistician` (statistician: is the statistics claim right, are assumptions, ties, sample size, uncertainty and misuse told honestly, does a source back it; works with `panel-scientist`; never on Opus unless Eve asks) and `panel-security` (security reviewer: what a recipe, a session or bundle zip or a data file from somebody else can reach or run, what the deployment exposes, dependencies, whether a named guardrail is in the code and tested, accidental misuse; defensive checks only; sonnet). Before the panel, a `scout` collects what is already DECIDED and the brief tags it DECIDED / CONFIRM / OPEN. Each viewpoint answers in at most 250 words. The coordinator shows Eve one table (option, viewpoint, pro, con, evidence) plus its recommendation, flags first anything that changes a result silently, hides a step from the user or reconsiders a decision, and **stops**. The panel recommends, Eve decides.
- **Standing rules of the coordinator** (Eve, 2026-11-14, default for every coordinator session): (1) the coordinator never edits a file itself, not even a frozen file or a one-line fix: it asks a worker (hook-enforced: `coordinator_guard.py` refuses Edit, Write and Bash that writes files outside `tmpAI/`; for a real minor case it stops its coordination and tells Eve); (2) it asks agents to check what must be checked: evidence, never a guess; (3) contradictions in the records are fixed by agents, unless the contradiction is a new problem that needs Eve's decision; (4) a decided behaviour must be tested: if the test does not exist, an agent builds it first; (5) **traceable work, so that a usage-limit stop loses nothing**: after every dispatch, report and merge a scribe updates `.claude/logs/handoffs/handoff_active.md` and `tasks.md`; each worker keeps `tmpAI/progress.md` in its worktree; the coordinator keeps a one-screen state in `tmpAI/coordinator/progress_<date>.md` (done, running with worktree and branch, next); a new session starts by reading them and continues the interrupted work; (6) a question goes to Eve only when no file and no earlier decision of hers answers it; (7) never read Eve's `tmp.md`.
- **Principles for every agent** (`.claude/workflows/agent_principles.md`, collected from Eve's standing rules): verify and never guess; science transparent and reproducible; deliver robust tools and inform the user of pitfalls, never choose for the user; no half fixes and no shims; tests that can fail; check what is decided first; keep it simple.
- **No length limit on briefs, the handoff and the agent channel; worker reports have a size (Eve, 2026-11-28, `D-0734`, which replaces `D-0182` and the report part of `D-0154`): a first block of at most 15 lines, the detail in `tmpAI/reports/`, and the coordinator may ask for more** (Eve, 2026-11-16, ledger `D-0154`, `D-0160`; this replaces the line limits of 2026-11-14). The rule is her words: "try to stay concise but do not sacrify to clarity" (`D-0154`) and "should not have strict limits - bypass limits when necessary - but keep precise and upated" (`D-0160`; her spelling kept). The review session's sentence beside them: as long as needed to be clear and complete; no padding; the content stays precise and current (wording of the review session, not Eve's words). The coordinator reads reports, not diffs or logs (a `reviewer` reads the diff).
- **Enforcement** (how it works and where it does not: `agent_dispatch_howto.md` section 7): the agent files fix each worker's model and tools; `.claude/settings.json` sets the default worker model to sonnet and refuses `Agent(model:fable)`; the hook `.claude/hooks/coordinator_guard.py` refuses, for a session in coordinator mode only (workers are not affected): Edit and Write outside `tmpAI/`, Bash commands that run suites, audits, scripts or renders, any agent that would run on Fable (allowed: the named workers, and any other agent whose call names `model: haiku` or `sonnet`). **Use the cheapest agent that can do the task** (Eve, 2026-11-14: "you do not use a CEO of a big firm to clean your floors"): ladder in `agent_dispatch_howto.md` section 3.
- **Decision compliance** (Eve, 2026-11-16, ledger `D-0125`; changed 2026-11-29, `D-0791`): what Eve decided is what we build. Briefs no longer quote decisions and no hook checks a brief for them (`D-0791`). Every agent reads `.claude/workflows/decision_compliance.md` first (goal, rules A to H, checkpoints) and checks `.claude/knowledge/decision_ledger.md` for what is decided about its task before it builds (only lines that are DECIDED and taken by EVE count); it implements only what is decided, reports a decision that is needed but does not exist to her, and a reviewer checks the diff against the ledger before a merge.

---

## 3. Path Initiation

Read files on-demand as relevant to the task. The **always-read** set is small — only load additional files when the task requires it.

Superseded content is not current context: `.claude/outdated/` is an archive, ledger lines that are superseded or replaced, and ADR entries marked `Superseded by`, are not read as current rules; read them only when the history is needed, and say that you did (D-0934, D-0829).

### 3.1 Always Read First

| File | Purpose |
|---|---|
| `.claude/tasks/tasks.md` | Live execution status — what needs doing right now |
| `.claude/knowledge/architecture_decisions.md` | ADR log — never violate an ADR without authoring a superseding one |
| `.claude/rules/workspace_standard.md` | Technical bible: path authority, VENV, modular library rules |

**Audit triage (mandatory at session start):** After reading the above three files, run:
```bash
grep -rL "^Status: PROCESSED" .claude/logs/audits/*.md 2>/dev/null
```
If any files are returned, triage them before any other work — see `.claude/workflows/audit_triage_protocol.md` for the full protocol.

### 3.2 Rules & Governance (`.claude/rules/`) — read when relevant

| File | When to read |
|---|---|
| `rules_runtime_environment.md` | Environment / dependency issues |
| `rules_toolchain.md` | Tools needed to build, test and document the app, and how to call them |
| `rules_data_engine.md` | 3-Tier lifecycle, Anchor/Branch/Leaf, decorator law |
| `rules_data_analysis_recipe_structure.md` | YAML standards, `!include` structure, basename mirroring |
| `rules_verification_testing.md` | `@verify` protocol, `tmpAI/` vs `tmp/` governance |
| `rules_ui_dashboard.md` | UI contract: app features masking, sidebar, the reason gatekeeper of "Add to audit pipeline" |
| `rules_documentation_aesthetics.md` | Quarto DRY rules, naming standards for human-facing docs |
| `rules_asset_scripts.md` | Bootstrappers and synthetic data generators in `assets/` |
| `rules_app_features_flags.md` | Flag matrix, cascade rules, anti-patterns (Phase 25+) |
| `ui_implementation_contract.md` | Section-by-section UI surface spec (Phase 25+) |
| `rules_code_quality.md` | Emoji ban (active), comment philosophy, pre-deployment documentation tiers |
| `rules_gallery_standards.md` | Gallery example standards |
| `rules_viz_factory.md` | VizFactory registration rules |
| `rules_app_structure.md` | App directory and module structure |
| `dasharch.md` | @dasharch agent role definition |
| `rules_agent_role_bioscientist.md` | @bioscientist agent role definition |

### 3.3 Workflows (`.claude/workflows/`) — read only when that task is active

| File | When to read |
|---|---|
| `agent_dispatch_howto.md` | Starting a coordinator session, the workers, model and effort per task tag, the decision panel |
| `brief_templates.md` | The coordinator fills these in for every brief (builder, reviewer, scout, scribe, panel); Eve's page for starting a session: `FOR_EVE/HOW_TO_COORDINATE.md` |
| `agent_principles.md` | Eve's standing principles for every agent (verify, reproducible science, inform not choose, no half fixes) |
| `design_review_personas.md` | The review method with personas (checker, scientist, data scientist, developer; others proposed) <!-- audit:allow-old-word --> |
| `audit_triage_protocol.md` | How to read audit reports and convert findings to tasks |
| `implementation_workflow_transformer.md` | Implementing new wrangling decorators / T1 logic |
| `viz_factory_implementation.md` | Registering geoms, scales, themes |
| `ui_data_analysis_recipe_integration_testing.md` | UI testing gate — read before any UI test run |
| `transformer_testing.md` | Using `debug_assembler.py` / `debug_wrangler.py` |
| `verification_protocol.md` | Manual `@verify` gate steps |
| `ingestion_testing.md` | Ingestion pipeline testing |
| `viz_factory_testing.md` | VizFactory testing |

### 3.4 Knowledge & Architecture (`.claude/knowledge/`)

| File | Purpose |
|---|---|
| `architecture_decisions.md` | **ADR Log** — definitive record of all architectural decisions |
| `project_conventions.md` | Class names, key terms, path authority, hard-won patterns |
| `app_features_traceability_matrix.md` | Which UI elements are visible with which app features |
| `changelog.md` | Breaking changes and notable renames — check if something breaks after refactor |
| `blueprint_architect_ux_spec.md` | UX spec for Blueprint Architect (TubeMap, lineage navigation) |
| `dependency_index.md` | Forward/backward dependency map between modules, rules, data analysis recipes |
| `data_analysis_recipe_data_contract_rules.md` | `input_fields` validation rules (`output_fields` is removed, D-0034) |
| `protocol_tiered_data.md` | 3-Tier data lifecycle spec |
| `decision_ledger.md` | The ledger of Eve's decisions: every decision with its number, date, status and source |
| `test_quality_register.md` | The register of test quality: which tests can fail and which are weak |
| `demo_deliberate_oddities.md` | The deliberate oddities of the demo data and recipes, so that nobody "fixes" them |

### 3.5 Plans & Tasks (`.claude/plans/` & `.claude/tasks/`)

| File | Purpose |
|---|---|
| `.claude/plans/implementation_plan_master.md` | High-level roadmap — authoritative phases |
| `.claude/tasks/tasks.md` | **Live execution status** — sole source of truth for current work |

### 3.6 Design Specs (`.claude/design/`) — read before implementing anything in these areas

| File | Purpose |
|---|---|
| `spaces/HOME.md` | HOME user space design |
| `spaces/BLUEPRINT.md` | BLUEPRINT user space design |
| `spaces/TEST_LAB.md` | TEST_LAB user space design |
| `spaces/GALLERY.md` | GALLERY user space design |
| `spaces/FUTURE_SPACES.md` | Forward notes on future user spaces |
| `developer_workflow.md` | End-to-end producer journey across TEST_LAB → BLUEPRINT → GALLERY → HOME; module independence, "Send to" handoff, cross-space seams |
| `functionality_dependency_map.md` | User functionality → code flag mapping with cascade rules |
| `app_features_capability_matrix.md` | Deployment configuration matrix |
| `app_features_scoping_guide.md` | Deployment configuration guide |
| `export_specification.md` | Export redesign spec (2026-05-04) |
| `design_t3_export_threading.md` | T3 node threading + export lineage design |
| `ui_panel_map_current.md` | CSS selector reference + panel name mapping |
| `uml_model_plan.md` | UML model of the app: diagram catalogue, conventions, discrepancy checks |
| `home_audit_what_is_true_now.md` | READ FIRST for HOME, the audit and the lineage: the model in six sentences, the words, what is built, what is still built the old way, what is decided and not built, what is open. It wins over any older text on the same subject |
| `current_limits.md` | Every known limit of the app as built today (what the user sees, workaround, what lifts it, evidence); read before telling a user what the app can do; agents update it in the same change |
| `home_guardrails.md` | Every guardrail of HOME and the audit: what it protects from, what the user sees, where in the code, the test, the decision, the state, and the known gaps; read before changing anything that guards a result |
| `session_register.md` | A session is a register and a sandbox folder (decisions of 2026-11-28, D-1034, D-1057 to D-1063; slices S1 to S10 and W1 to W8 built; section 9r is the newest): the register file, the index, the audit link, the rules as a state table, where the data bytes live, the open points; read before touching sessions, Restore, Data Import or the metadata update |

---

## 4. Agent Roles & Prompt Triggers

### 4.1 Default Agent Role: @dasharch

The **@dasharch** agent role is the Lead System Architect. Active by default. Must:
- Prioritize architectural integrity and long-term project hygiene
- Follow established ADRs without exception
- Proactively update the documentation ecosystem after any significant change

### 4.2 @bioscientist Agent Role

Activate when: data analysis recipe design, scientist-first interview, data grain decisions. Must:
- Follow the Scientist-First Interview Protocol (Data Grain, Metric Logic, Visual Mapping)
- Adhere strictly to ADR-041 (unified data analysis recipe standard)
- Scan-Only Mode for `libs/` — never modify `.py` files
- Formalise missing features as `[ENHANCEMENT REQUEST]` entries in `tasks.md`

### 4.3 Prompt Triggers

| Keyword | Expands to |
|---|---|
| `-update-all` | Update rules, workflows, knowledge, artifacts, tasks, implementation plan, ADRs, README, daily audit, and docs. Record all decisions. |
| `-handoff` | Write the handoff of the current state to `.claude/logs/handoffs/handoff_active.md`. No strict length limit, her words (`D-0160`): "should not have strict limits - bypass limits when necessary - but keep precise and upated". The review session's wording, not Eve's words (M157): the open state stays at the top; done items are removed or archived the same day; a long file is cleaned by its owner, never cut mid-content. [ADDED by an agent, not Eve's words: for the handoff "archived" means moved, not deleted.] Append — do not delete. |
| `-coordinate` | Coordinator mode (section 2.1): run `mkdir -p tmpAI/coordinator && touch tmpAI/coordinator/<this session's id>` (the id is the UUID folder name in the scratchpad path), then work only as the coordinator. The hook now refuses this session's Edit and Write outside `tmpAI/`. |
| `-researcher <persona>` | Research session, no coordinator: this session works as the persona `<persona>` (`scientist`, `architect`, `developer`, `user`: read `.claude/agents/panel-<persona>.md` and `.claude/workflows/agent_principles.md`), uses web search and the repository, one round, at most 250 words per answer plus a source list, writes the result to `tmpAI/panel/<topic>/<persona>.md`, never edits repository files. The model is the one Eve chose in the drop-down. <!-- audit:allow-old-word --> |
| `-solo` | Leave coordinator mode: remove `tmpAI/coordinator/<this session's id>` and work as a normal session. |
| `-review` | Review session (Eve's interactive partner: relays her decisions, asks one question at a time): read `.claude/workflows/review_session.md`, then `tmpAI/start/REVIEW_START.md`, and work as they say. It never edits `CLAUDE.md`, the guard hook or the agent lists without Eve's yes. |

---

## 5. Temporary Workspace Governance

- **`./tmpAI/`** — Agent-exclusive scratch. Internal testing, exploratory runs, headless validation. No user consent required.
- **`./tmp/`** — User-review evidence. Reserved for final `@verify` outputs only. Writing scratch here is a protocol violation.
- **Promotion rule**: validate in `tmpAI/` first, copy to `tmp/` before `@verify`.
- **`./USER_DIRECTORY/`** — Eve's simulated user place (git-ignored). Agents may read it, never write it, and never put its content in git without her yes (standing permit 2026-11-30, `rules_runtime_environment.md` section 2).

---

## 6. Verification Gate (@verify)

All significant logic changes require the **Evidence Loop**:
Contract → CLI Execution → Materialize to `tmpAI/` → Validate → Copy to `tmp/` → Halt for User.

---

## 7. Communication & Handoff

- **State file**: `.claude/logs/handoffs/handoff_active.md`
- Before stopping: write current status, modified file paths, and next step to the handoff file
- Upon starting: read the TOP of `handoff_active.md` (the open state), not the whole file, to resume context
- **Agent channel** (several sessions work in this repo at the same time): read `tmpAI/agent_channel.md` at the start, keep your row of "Working on now" current, post and delete messages, stage and commit by file name. Rule: `.claude/rules/rules_agent_channel.md` (this repository only; Eve 2026-11-13)
- If chat instructions conflict with this file: HALT and request `@sync`

---

## 8. Deployment Rules (ADR-071)

1. **No CDN links anywhere** — all frontend assets must be vendored locally in `app/src/www/vendor/`
2. **Positive inclusion** — only register/initialise modules explicitly enabled in the app features file
3. **No secrets in source** — credentials via environment variables or KDE Wallet only
4. **Cross-panel prohibition** — a module's UI outputs must be mounted inside that module's own gated panel
5. **Vendor manifest** — update `app/src/www/vendor/VENDOR_MANIFEST.md` when adding/upgrading any vendored asset

---

## 9. Working Rules: No Guessing

- **Never guess intent:** If a request has any ambiguity, missing requirements, or multiple valid architectural approaches, DO NOT write code or edit files yet.
- **Ask first:** List your specific clarifying questions (bulleted, concise) and state any assumptions you are making. Wait for Eve's confirmation before executing changes.
- **Never speculate:** Detect discrepancies, ask questions, and proceed only when everything is clear.
