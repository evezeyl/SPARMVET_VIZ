# UML model of SPARMVET_VIZ: plan (TOOLS-UML-3)

**Status:** in use (Eve, 2026-11-07). The UML is for the app.
**Model file:** `docs/UML/app.mdj` (StarUML). **Tool:** `OBSWORK/_bin/staruml/` (usage: `OBSWORK/_HELP/7_StarUML_Modeling_Workflow.md`).
**Findings:** `.claude/tasks/uml_findings.md`.

## 1. Scope (Eve, 2026-11-07)

The model describes the app, on one machine today; Galaxy, IRIDA and a container are shown as not implemented yet. It goes from wide to narrow: the whole app first, then each user space, HOME first, then GALLERY, BLUEPRINT and TEST_LAB.

## 1b. Goals, for now

1. Understand the key points: how the app is built and what a user does on HOME.
2. Find discrepancies between code, rules and documents, so the fixes are the right ones.

Documentation is a side effect, not the aim. A diagram exists only if it answers a question in section 3. No diagram of every function, no code generation. Eve does not review each diagram: she sees the findings that need a decision.

## 2. Decisions

- **D1. All diagrams are in StarUML, built as native elements; the model file is the single source of truth.** One element appears in many diagrams and is renamed once; for example the lifelines of the sequence diagrams point to the elements of the architecture diagrams. The Mermaid importer is not used, because it makes separate copies. The file is JSON, so a script can read it without StarUML. No Mermaid: the existing Mermaid diagrams in 8 `docs/` pages render badly and are replaced by StarUML images later (TOOLS-UML-4, after the licence, because of the trial watermark).
- **D2. The model shows what the app does today and what it is supposed to do, with a status. No history.** Every element has a `status` tag: `implemented`, `partial` or `planned`. Anything not `implemented` is grey in the diagrams and says so. No superseded ADRs and no old designs: the ADR log keeps the history as text.
- **D3. Elements carry tags that a script can check:** `status`, `code` (file and symbol), `adr` (only the ADR that governs it today), `rule`, `test`, `flag`. Names are the code's names. Views hide the tags, so diagrams stay readable. Vocabulary follows `CLAUDE.md` section 1.
- **D4. Requirements only where they prevent a wrong result.** Drafted from current ADRs and rules, each naming its source. Eve is asked only when sources conflict or none exists.

## 3. Diagrams, first set

Order is wide to narrow, and the table is in working order: context and containers, then how it is
built and run, then the parts, then the key flows. Code level is left out.

**Reordered 2026-11-08 (Eve: make the order human-navigable, not just complete)** — both the table
below and the live model (`docs/UML/app.mdj`) now follow the same logic: general functioning first
(Architecture — nothing user-space-specific belongs here), then one block per user space, each
internally ordered **what the user does → the screen → how it works**: use case, then wireframe,
then the component/reactive/sequence/state diagrams that explain the mechanism behind what was
just shown. The live StarUML project previously grouped diagrams by *diagram type* (every C4
diagram under one "Shiny app" folder, every wireframe under one "Wireframe1" folder, every
flowchart under one "Flowchart1" folder, every sequence under its own single-diagram folder) —
structurally accurate but not how a person looks for "everything about HOME." Each space's
diagrams are now reparented into that space's own top-level package in the model (`HOME`,
`GALLERY`, `BLUEPRINT`, `TEST_LAB`), so opening one node in the Model Explorer shows everything
about that space together. Diagram content, tags and exported filenames are unchanged — confirmed
diagram-by-diagram after reparenting (render check) and via `audit_uml_model.py` (0 violations)
after saving.

**Status column:** ✅ built and in `docs/UML/app.mdj` (verified against the live project,
2026-11-08, recounted 2026-12-02: 44 diagrams, the table below lists the main ones and the HOME audit diagrams are in the sections further down; `GALLERY`/`BLUEPRINT`/`TEST_LAB` use case and
component diagrams and their `COM-REACTIVE-*` counterparts were added 2026-11-07/08, after this
table was first drafted, and are included here even though they weren't in the original row set).
⬜ not built — none currently; the table only lists diagrams that answer a question from this
section, so a planned-but-not-built diagram would show here, not in the "Later" prose below.

| ID | Question | Type | View | Status |
|---|---|---|---|---|
| **Architecture** | | | | |
| CTX-1 | Who and what does the app talk to? | C4 context | scenarios, logical | ✅ |
| C4-CONT | What runs, and which files and folders does it use? | C4 container | logical, physical | ✅ |
| PKG-TIERS | Which library may import which? | Package | development | ✅ |
| DEP-APP | How does the app run on one machine: process, folders, launch variables? | Deployment | physical | ✅ |
| UI-FRAME | What frame do the four user spaces share: left panel, centre, right panel, the drag handle, the stored width, the right panel in HOME by mode (D-0375, D-0381, D-0385)? | Wireframe | scenarios, for users and developers | ✅ (2026-11-21) |
| C4-COMP-APP | Inside the Shiny app: which handler and module serves which user space? | C4 component | logical | ✅ |
| **HOME** — what the user does, then the screen, then how it works | | | | |
| UC-HOME | What can a user do, under which flag? | Use case | scenarios | ✅ |
| UI-HOME | What is on the screen in Exploration as built today, what is each panel called in the code, and which flag shows it? (with UI-HOME-EXPLORATION and UI-HOME-AUDIT, redrawn 2026-12-02) | Wireframe | scenarios, for users and developers | ✅ |
| C4-COMP-HOME | Which handler and module owns what on HOME (step bar, trial, audit log, session register, store, opening, lineage, audit places, ids)? Edges are imports, or "receives" when the object is injected | C4 component | logical | ✅ |
| COM-REACTIVE | Which output reads which reactive value? (cause of the blank page and the sidebar bug). Direct reads found by a scan of the code | Flowchart | process | ✅ |
| SEQ-LAUNCH | How are deployment, app features and data analysis recipe resolved, and what stops the app? | Sequence | process | ✅ |
| SEQ-OPEN | Data analysis recipe to Raw stage, Result stage, plot, with the fingerprint checks — plain language, redrawn 2026-11-08 | Sequence | process, for users | ✅ |
| SEQ-AUDIT | Exploration filter against an audit step: stage, Try, Confirm and add at each place, with the audit log (redrawn 2026-12-02 to the place model; no Send to Audit, Apply or My view) | Sequence | process, for users | ✅ |
| SEQ-EXPORT | From click to bundle, with the key check | Sequence | process | ✅ |
| STM-STAGE | When is a stored stage valid, rebuilt or removed? | State machine | process | ✅ |
| **GALLERY** — what the user does, then the screen, then how it works | | | | |
| UC-GALLERY | What can a user do, under which flag? | Use case | scenarios | ✅ |
| UI-GALLERY | What is on the screen, same detail as UI-HOME | Wireframe | scenarios, for users and developers | ✅ |
| C4-COMP-GALLERY | Which handler and module owns what, same detail as C4-COMP-HOME | C4 component | logical | ✅ |
| COM-REACTIVE-GALLERY | Which output reads which reactive value, in GALLERY? | Flowchart | process | ✅ |
| GALLERY-BUNDLE | What does an example folder hold, how is it checked and indexed, and who reads each file? (added 2026-11-21, D-0388) | Flowchart | logical, process | ✅ |
| **BLUEPRINT** — what the user does, then the screen, then how it works | | | | |
| UC-BLUEPRINT | What can a user do, under which flag? Includes branching; redrawn 2026-12-17 for the new screen (ADR-109) | Use case | scenarios | ✅ |
| UI-BLUEPRINT | What is on the screen, in plain language — redrawn 2026-12-17: the map is a foldable block at the top of the centre (D-1385), Alerts are in the left panel, no Problems tab (D-1394) | Wireframe | scenarios, for users | ✅ |
| C4-COMP-BLUEPRINT | Which module of `app/blueprint/` and the library owns what (redrawn 2026-12-17, ADR-109) | C4 component | logical | ✅ |
| COM-REACTIVE-BLUEPRINT | (deleted 2026-12-17 with the old handlers, ADR-109; the new screen's wiring is not drawn) | - | - | - |
| **TEST_LAB** — what the user does, then the screen, then how it works | | | | |
| UC-TESTLAB | What can a user do, under which flag? | Use case | scenarios | ✅ |
| UI-TESTLAB | What is on the screen, same detail as UI-HOME | Wireframe | scenarios, for users and developers | ✅ |
| C4-COMP-TESTLAB | Which handler and module owns what, same detail as C4-COMP-HOME | C4 component | logical | ✅ |
| COM-REACTIVE-TESTLAB | Which output reads which reactive value, in TEST_LAB? | Flowchart | process | ✅ |
| **Data** — cross-cutting, not tied to one space | | | | |
| DM-CONFIG | Deployment, app features, launch variables, precedence | Class | logical | ✅ |
| DM-RECIPE | The data analysis recipe's own data model — Data schema, Join, Analysis group, Plot, Wrangling step | Class | logical | ✅ |
| DM-KEYS-HOME-AUDIT | What is hashed from what, from the recipe files to the audit export; what each key protects, where it is checked; each box says BUILT, DECIDED not built (ledger number) or NOT DECIDED (added 2026-11-26) | Flowchart | logical, process | ✅ partial |
| DM-SESSION | What is a session: the register, the main data records, metadata versions, audits, events, the stored copy (merged slices S1, S2, S4, S5, S8; added 2026-12-02) | Class | logical | ✅ |
| REQ-CORE | Quality goals and the requirements that protect a correct result | SysML requirement | all | ✅ |

**Later, not yet in this table** (from §3's original prose, still open): class diagrams of "the
core" and of other platforms (Galaxy/IRIDA) — deferred when UI-HOME's wireframe pattern was
worked out, not picked up since. Not rows here yet because no concrete question has been drafted
for either; add the row only once one is.

**Written (2026-11-07):** three text pages that go with the diagrams, because no diagram shows them
well, in `docs/UML/`: [`quality_goals.md`](../../docs/UML/quality_goals.md) (correct science and reproducibility
first, each goal backed by a `REQ-CORE` requirement), [`cross_cutting_concepts.md`](../../docs/UML/cross_cutting_concepts.md)
(configuration resolution, fail-fast, error handling, provenance, reactive write discipline,
flag-driven gating, the Two-Category Law, tier isolation, security deferred) and
[`risks_and_technical_debt.md`](../../docs/UML/risks_and_technical_debt.md) (the findings register, sorted by cost).

**Written (2026-11-08):** a fourth text page, written for the scientist running an analysis rather
than a developer: [`data_contract_and_failures.md`](../../docs/UML/data_contract_and_failures.md) — the two
different checks (recipe structure vs. data-vs-contract), where to run them, and plainly, what the
engine does with a mismatched column when nobody runs the check (silent skip). Prompted by Eve
asking for the "process of failures" to be explained from the user's perspective; writing it
surfaced that `validate_data_analysis_recipe_data()` (the data-vs-contract check) was built and
tested but called from nowhere in the running app — fixed the same day (`VALIDATE-UI-1`). Backed
by a new `REQ-VIZ-DATA-02` in `REQ-CORE`.

**Extended (2026-11-08, ADR-094):** Eve's follow-up clarified HOME and BLUEPRINT need opposite
failure behaviour (HOME automatic/blocking, BLUEPRINT manual/advisory) and surfaced a real gap —
no deployment had anywhere to declare a contact for a HOME user who hits a broken recipe with no
BLUEPRINT available. `data_contract_and_failures.md` rewritten to describe the final state;
`quality_goals.md`'s `REQ-VIZ-DATA-02` wording unchanged (already generic enough); `SEQ-LAUNCH`'s
`_resolve_default_data_analysis_recipe` message renamed to name the new discover+validate step
(the gate itself has no dedicated diagram — `data_contract_and_failures.md`'s prose covers it
better than a sequence diagram would, same reasoning as D1/D3's "no diagram shows this well" cases).
While wiring ADR-079 alongside this, found its own implementation was further along than its
status line or `tasks.md` said: `session_processing_issues` capture and the `report.qmd` "Pipeline
Issues During Session" section already existed (one catch point, VizFactory render failures) —
corrected both the ADR-079 status line and the stale `PIPELINE-ERROR-WIRE-1` task description
rather than re-building what was already there.

**Extended again (2026-11-08, same day):** Eve asked specifically about BLUEPRINT's own error
display ("are errors reported in blueprint... the detection and guidance text need to reach the
screen") — found all 3 BLUEPRINT catch points built a full `PipelineError` (problem + fix + who)
but only printed it server-side; the user only ever saw a generic toast. Wired `render_blueprint_inline()`
to actually render, and extended that renderer itself to include the fix text (it previously showed
only the problem). `UI-BLUEPRINT` gets two new panels (`bp_import_error_ui`, the YAML-hatch inline
error block) so the wireframe keeps matching the real screen; `COM-REACTIVE-BLUEPRINT` gets the new
`wrangle_studio.inline_errors` state and its two read edges. `cross_cutting_concepts.md`'s "Error
handling at runtime" section and `project_conventions.md`'s `pipeline_error.py` row were both still
describing the pre-ADR-094 (and in cross_cutting_concepts.md's case, pre-dating even that — it had
never been accurate) state — corrected both to name exactly which of the 7 raise points are wired
and which 4 remain open under `PIPELINE-ERROR-WIRE-2`.

**Done (2026-11-07):** GALLERY, BLUEPRINT, TEST_LAB use case diagrams (UC-GALLERY, UC-BLUEPRINT,
UC-TESTLAB) and C4 component diagrams (C4-COMP-GALLERY, C4-COMP-BLUEPRINT, C4-COMP-TESTLAB),
same level of detail as C4-COMP-HOME.

**Done (2026-11-08):** COM-REACTIVE for the other three spaces, same purpose as COM-REACTIVE-HOME
(which output reads which reactive value, by direct code scan). COM-REACTIVE-GALLERY (18 nodes,
small — one Calc, four render outputs, the clone-to-T3 handoff shown as two arrows into/out of
`home_state`). COM-REACTIVE-BLUEPRINT (46 nodes, grouped by concern — 2800-line handler, so
individual buttons/handlers inside each concern area are counted in the node label rather than
drawn one-by-one; `wrangle_studio` state is the visible hairball, every concern reads or writes
it, which is the honest picture of that file). COM-REACTIVE-TESTLAB (17 nodes) — confirms by the
total *absence* of edges between its five tool clusters that `rules_test_lab.md §1`'s stateless
tool principle holds in the real wiring, not just in the rule text. Building COM-REACTIVE-GALLERY
surfaced F-23 (`.claude/tasks/uml_findings.md`) — open, needs Eve.

**Done (2026-11-08):** wireframes UI-GALLERY (9 panels), UI-TESTLAB (8 panels), UI-BLUEPRINT (19
panels, the 3-column layout of `ui_implementation_contract.md §7` — left sidebar / central
theater / right sidebar, with the L1-L4 layer labels), same purpose as UI-HOME ("what is on the
screen, what is each panel called in the code, and which flag shows it"). The earlier blocker is
solved: `app.factory.createViewOf` on an existing model still throws the same
`getViewType`/`wireframe-factory.js:58` error headlessly, but a single
`app.factory.createModelAndView` call does not — use that, not the two-step
create-model-then-create-view pattern, for any wireframe element. Second gotcha: the `x`/`y`/
`width`/`height` options passed to `createModelAndView` are silently ignored for `WFPanel`/
`WFText` (they land at `0,0`, size `16x16`, `containerView: null`, all stacked on top of each
other) — position them in a second pass after creation by mutating `view.left`/`.top`/`.width`/
`.height`/`.containerView` directly on the view objects, then re-render; no `staruml_layout_diagram`
call (its generic auto-layout pulls wireframe children out of their frame entirely — tried once on
UI-GALLERY, `app.repository.undo()` reverted it). UI-HOME's existing structure confirmed the
pattern to replicate: one `WFPanel` (tagged `status`/`code`/`flag`) per UI region, with one
untagged `WFText` child carrying the same name as the visible label. **Later:** class diagrams of
the core and of other platforms (DM-RECIPE, the data analysis recipe data model, done 2026-11-08
below).

**Diagram export:** the model has 44 diagrams (2026-12-02). The PNGs in `docs/UML/diagrams/` were last exported when the model had 30 and are OUT OF DATE after the 2026-12-02 pass; they are to be exported again with the licence (the trial adds a watermark, ADR-096; `project:export-diagram-all-to-pngs` was not tested). PNGs are not auto-synced. **How the pictures are exported (2026-12-02, tried):** do NOT call `app.commands.execute("project:export-diagram-to-png", ...)` through `execute_script`: it opens a file dialog in StarUML, nothing answers it, and the MCP server then hangs until StarUML is closed or the dialog is dismissed by hand (this happened on 2026-12-02 and blocked StarUML). Safe ways: (1) by hand in StarUML, File > Export Diagram As > PNG, or Export All Diagrams > PNG into `docs/UML/diagrams/`; (2) `mcp__staruml__get_diagram_image_by_id` per diagram, which saves a PNG in the tool-results folder of the session that can be copied to `docs/UML/diagrams/<ID>_<Name>.png`. Names: `<ID>_<words of the name with underscores>`; the four pictures missing on 2026-12-02 are DM-KEYS-HOME-AUDIT, GALLERY-BUNDLE, UI-FRAME and DM-SESSION; `Main.png` and the older `HOME-AUDIT-CACHE_Original_cache_and_audit_cache.png` belong to diagrams that no longer exist under that name. Not done on 2026-12-02: the pictures are still the old ones.

**Done (2026-11-08, issue #33):** moved UI-HOME's "Alerts" panel+text from the right sidebar
(x=1170) to the left (x=20,y=690) — it had drifted: the actual code fix (notification_log moved
left) happened earlier the same session but the wireframe was never updated, which is exactly
what the new UML & ADR Sync Law (`workspace_standard.md §3`) now exists to catch. Added a new
"Alerts" `WFPanel`/`WFText` pair to UI-GALLERY, UI-BLUEPRINT, and UI-TESTLAB's left sidebars
(same `code`/`status` tags as Home's). Updated UI-TESTLAB's Info panel text to describe the new
`test_lab_info` placeholder, not the shared recipe-info panel. `audit_uml_model.py` clean
(0 violations) after each save.

**Tagging gotcha (new):** `app.engine.addItem(model, "tags", tag)` alone silently no-ops for a
tag created via `new type.Tag()` on an element created in the same script session — it never
registers the new object in the repository, so the push is lost on the next read even though no
error is raised. Fix: build the operation explicitly — `const ob = app.repository.getOperationBuilder(); ob.begin(...); ob.insert(tag); ob.fieldInsert(model, "tags", tag); ob.end(); app.repository.doOperation(ob.getOperation());` — `ob.insert(tag)` is what actually registers the
new element; `fieldInsert` alone only pushes a reference StarUML can't resolve later.

**Export gotcha (worked around, not fixed):** `staruml_export_diagrams` reliably fails to
refresh a diagram's PNG after a same-session edit — confirmed across 4 separate export calls on
4 diagrams, always returning the exact pre-edit file (same byte size, same mtime). The `.mdj`
model itself is correct (confirmed by direct script introspection and a clean
`audit_uml_model.py` run) — this is a stale-bitmap/caching bug in the export path, not a
model-data bug. Workaround: call `staruml_diagram_image` (returns a live render as a tool-result
image, bypassing whatever cache `staruml_export_diagrams` reads from) and copy that blob over the
stale PNG in `docs/UML/diagrams/` by hand.

**Position-vs-label desync gotcha (new, real bug this session):** when reflowing `WFPanelView`
positions in bulk (shifting several panels down to make room for an inserted one), the loop that
locates each panel's companion `WFTextView` (the visible label — see the "one `WFPanel` ... with
one untagged `WFText` child" line above) matched on `v.left === 20`, but the text views sit
*inset* from their panel (`panel.left + 6`, i.e. `26`, not `20`). Every text match silently
missed, so the panel rectangles moved to their new positions but every visible label stayed
exactly where it was — Eve caught this immediately ("the alerts are at the wrong place... nice
if visually it looks like the app, because for us it's how we detect"). Fix: match
panel-to-text pairs by `model.name` (unique per diagram here), not by `left`, and re-snap each
text to `panel.left+6, panel.top+6, panel.width-12, panel.height-12` after any bulk reposition —
don't try to preserve each panel's original bespoke inset, just standardize on 6px.

UI-HOME uses StarUML's wireframe diagrams (panels, buttons, tabs as model elements). Each widget carries its Shiny id in `code` and its gate in `flag`, so the script can check it. It replaces the hand-drawn picture in `ui_panel_map_current.md`, which is already out of date (it still shows a T1/T2/T3 toggle).

**Done (2026-11-08):** DM-RECIPE, the "Later" class diagram this section had deferred (data
analysis recipe data model — Eve asked, when picking the next task, whether this and REQ-CORE
were actually finished; both were, but this specific "Later" item was not). Five new classes
(Data schema, Join, Analysis group, Plot, Wrangling step) plus the existing "Data analysis
recipe" class reused from DM-CONFIG (D1 — one element, renamed once, shown on both diagrams).
Code tags point at the real class that owns each shape (`ConfigManager` for data_schemas and the
analysis_groups→plots flatten, `DataAssembler` for joins, `DataWrangler` for the canonical
`action:` step format, `VizFactory` for plot specs); `adr` tags needed a detour first — ADR-041,
ADR-012, ADR-024 all resolved, but trying `adr: ADR-014`/`ADR-013`/`ADR-024` on early drafts
would have failed `audit_uml_model.py`'s own check: ADR-001 through ADR-034 were all headed
`## ADR NNN:` (space) instead of `## ADR-NNN:` (hyphen), the only 34 headings in the whole file
not matching the hyphenated convention every citation elsewhere already uses. Fixed first (F-25,
pure rename, confirmed nothing parses the old form), then built DM-RECIPE on top of working
citations.

**Gotcha (2026-11-08):** a freshly created `UMLClassView` defaults `showProperty: true`, which
renders every tag as a visible `{code="...", adr="...", status="..."}` line under the class name
— directly contradicting D3 ("views hide the tags, so diagrams stay readable"). DM-CONFIG's
existing classes don't show this only because someone (or an earlier session) had already set
`showProperty: false` on each view; it is a per-view property, not a model-level or diagram-level
default, and is not touched by `createModelAndView`'s other options. Any new `UMLClass` added to
any diagram needs `app.engine.setProperty(classView, "showProperty", false)` as a follow-up step,
or it silently breaks D3 for that one element. Diagnosed by comparing `nameCompartment.subViews`
between a known-good DM-CONFIG view and a new one — the fourth `LabelView` (the tag line) existed
identically in both, differing only in `visible`, which turned out to be computed from
`showProperty`, not independently settable.

## 4. Outside check of this plan

Compared with arc42 (12 sections), the C4 model, and Kruchten's 4+1 views with ISO 42010 (each view states who it is for and what concern it answers):

- Starting with architecture, then HOME, is what C4 practice advises: context and containers first, dynamic diagrams for key flows, components selectively, code level optional. My first plan started from one export slice and drew class diagrams too broadly. Changed.
- The first plan was missing, against arc42: quality goals, constraints, cross-cutting concepts and risks. Added above. Security was missing entirely and already gave a finding (F-13).
- All four 4+1 views are covered by the set above; scenarios are UC-HOME and CTX-1.

**Fixed (2026-11-08, ADR-095, no new diagram nodes):** continuing `PIPELINE-ERROR-WIRE-2`
("keep going please") found the root cause the previous round's 2-of-7 count was built on: every
library raise site built a full `PipelineError` and then discarded it, raising a message-only
`SPARMVET_Error` instead — so the 5 remaining catch sites had nothing structured to show even if
wired. Fixed at the library contract (`SPARMVET_Error` now carries the original `PipelineError`
through the raise; `capture_entry()` reads it back), not by re-wiring symptoms. All 7 raise points
now surface fix/who: VizFactory render (both the normal and Comparison Mode paths — the latter was
found missing capture entirely, not just using an old pattern), T3 Apply's gatekeeper message (history: the separate Apply is gone since FLOW-3, 2026-11-27; the gate is now the reason at "Confirm and add") and
a session-ghost-save failure that used to fail silently, and the export bundle's error stub. This
is exception plumbing inside handlers already drawn in `COM-REACTIVE-HOME`/`COM-REACTIVE-BLUEPRINT`
— no new reactive wiring topology, so no diagram edits this round. `cross_cutting_concepts.md` and
`project_conventions.md`'s `pipeline_error.py` row corrected again to the closed state;
`PIPELINE-ERROR-WIRE-2` closed, `PIPELINE-WARNING-SURFACE-1` opened for the 4 non-raising
`severity="warning"` sites (console-only, needs a different mechanism — not started).

## 5. Discrepancy checks

**Built (2026-11-07):** `assets/scripts/audit_uml_model.py`. Run manually (`./.venv/bin/python assets/scripts/audit_uml_model.py --project-root .`) and from `scripts/run_audits.sh ondemand`. No StarUML needed: it reads `docs/UML/app.mdj` as JSON. Each check below was proven with a planted error (one mutation per check: break a code/test reference, an ADR id, a flag name, a status value) and confirmed it fails, then confirmed it recovers once the model is restored. Its first real run against the finished model caught F-21 (a 4-file citation of an ADR, "ADR-037", that was never actually written).

| Check | Finds |
|---|---|
| Every `code` tag resolves (file and symbol via `ast`, or a string literal for a Shiny widget id) | Renamed or deleted code |
| Every `test` tag resolves | A claim of proof with nothing behind it |
| Every `adr` tag exists and is not marked historical/removed/superseded | Model built on an old or missing decision |
| Every `rule` tag's file exists under `.claude/rules/` (anchor not verified — formats vary too much) | A renamed or deleted rule file |
| Every `flag` tag is a real flag or field in a shipped app features file | UI promises a flag does not gate |
| Every `status` tag is `implemented`, `partial` or `planned` | A typo in the model's own status convention |

| Every `UMLDependency` edge in PKG-TIERS matches a live `from X import` / `import X` scan of the directory its `code` tag names, in both directions | A stale arrow (import since removed) or a missing arrow (real import never drawn) |

**Built (2026-11-08):** the PKG-TIERS check above, closing the gap this section itself had
flagged as "not yet checked". First real run found F-24 (`.claude/tasks/uml_findings.md`): one
stale edge (`test_lab -> id_reconciliation`, drawn but no longer imported — matches
`rules_test_lab.md §8`'s own claim the permission is unused) and two missing edges (`app ->
viz_gallery`, `assets/scripts -> app`, both real imports never drawn). Mutation-tested on a
synthetic two-package project before trusting it against the real repo: planted a stale edge and
a missing edge, confirmed both caught, confirmed clean after restoring. Fixed all three edges in
the live model via the StarUML bridge, re-ran — 0 violations.

**Built (2026-11-08):** the `rule` tag check above. Scoped intentionally to file existence only —
a `rule` value like `rules_test_lab.md §8` or `rules_runtime_environment.md#4` mixes `§N` and
`#N` anchor conventions across rule files inconsistently, so verifying the anchor itself would
need per-file heuristics; checking the filename catches the same class of bug the `adr` check
catches (a citation surviving a rename or deletion) without that fragility. First real run against
the live model: 0 violations (all 12 existing `rule` tags resolve).

Not yet checked (left for a later pass if it turns out to matter): widget ids in `UI-HOME` beyond
what a `code` tag already names — scoping this one needs a decision first, see the open question
below.

**Open question (2026-11-08):** the UI-HOME widget-coverage check would need to pick what counts
as "coverage" for a *wireframe*, which is deliberately not exhaustive — it draws panels, not every
micro-widget (a filter row's individual input, for instance). A real scan of `home_theater.py` and
its sibling handlers (`filter_and_audit_handlers.py`, `audit_stack.py`, `session_handlers.py`,
`export_handlers.py`, `data_import_handlers.py`) for every `ui.input_*`/`ui.output_*`/
`ui.nav_panel`/`ui.accordion_panel` id, diffed against what UI-HOME's `code` tags already name,
would likely be noisy — most individual inputs were never meant to be drawn. Needs a decision on
scope (panel-level ids only? nav/accordion structure only?) before building it, so it isn't done.

**Built (2026-11-26):** the names check (section 6b). Every named element that is not a view and not a diagram has a one-line name of at most 45 characters, or the tag `longname` with a reason; `app/tests/test_audit_uml_model.py` has a planted error for each rule.

It checks names and links. It does not prove that the code runs in the order a sequence diagram shows; the tests do that. **It does not check that a box, an edge or a description is TRUE** (2026-12-02 review: it passed with 0 violations while C4-COMP-HOME and C4-COMP-BLUEPRINT held edges that no import backs, and docs that contradicted the code). Edges of the C4 component diagrams are checked by hand against the imports (`ast`); making that check a script is an open idea.

## 6. Working rules

- StarUML holds the model in memory. Save before `git commit`. After a `git checkout` or `git pull` that changes the file, reopen it, otherwise the old copy overwrites the new one on the next save.
- Commit the model file by name after each diagram.
- Every difference found goes into the findings register. Findings that need work become issues.
- Tags: `[opus/high]` for this plan and the architecture diagrams, `[sonnet/high]` for the HOME diagrams read from code, `[sonnet/medium]` for the script.

### 6b. The names rule (owner, 2026-11-26)

Why: in StarUML 8.1 a name with a line break spills over the rows below it in the Model Explorer, and a long name overflows its box. The rule, agreed by the owner after the pilot on EXP-MODES (2026-11-26, commit `001276ef`):

- **No line break in any element name, at most 45 characters** (`NAME_MAX_LENGTH` in `assets/scripts/audit_uml_model.py`). The short name says what the element is.
- **The full original text goes into the element's documentation**, under the line "Original box text:" (appended when the documentation already holds text). Nothing is lost.
- A ledger number or a file name stays in the name when it is the point of the element.
- **Boxes are resized** to the short text (centre and reading order kept; no re-layout). Changes are made through `app.engine.setProperty`, never by assigning fields.
- **Exception:** an element whose long name is the point of it carries the tag `longname` with a short reason as its value (today: the four pytest identifiers in REQ-CORE, reason `test identifier`). The tag excuses the length only, never a line break; a tag with no reason is a finding.
- **Wireframes:** the panels and texts of the UI-* diagrams are descriptions of the screen (what a panel holds, which flag gates it), not texts the screen shows, so they follow the rule and need no exception. If a wireframe box ever stands for a real text of the screen that must stay long, it takes the tag `longname` with the reason `screen text`.
- **Check:** `audit_uml_model.py` fails on a name with a line break, on a name over the limit without the tag, and on a tag without a reason; it names the element id, its type, its length, its owner chain and the diagram that shows it.
- Dated: 2026-11-26 pilot on EXP-MODES; 2026-11-26 the rest of the model (433 names over 45 characters and 50 with a line break before, 4 tagged and 0 after).

### 6c. Text on a diagram (practice, 2026-11-26)

Study with sources: `.claude/design/studies/staruml_text_practice/README.md`.
- A box is as wide as its widest label; the documentation field is never drawn. Short name in the box, detail in documentation.
- `minWidth` is re-measured only when the diagram is drawn; set widths with `app.engine.setProperty` (width and left, to keep the centre); a width below the minimum is put back at the next draw.
- Layout commands move every box: not on a hand-arranged diagram.
- **Tags on diagrams:** Show Property is OFF on every view whose element carries tags (a tag is not a name; tags stay in the model and the audit reads them there). With it on, one label holds all tags and can widen a box to 1000 or more.
- Result of the 2026-11-26 pass: Show Property switched off on 23 views in REQ-CORE (16), DEP-APP (6) and UC-BLUEPRINT (1); no other diagram had tag labels drawn.

### 6a. Embedding a diagram in the Quarto book (ADR-096, 2026-11-08)

No live fetch exists or is planned — StarUML has no headless/CLI export; the bridge needs the GUI
app running. The workflow is manual, same as any other diagram change: export via
`staruml_export_diagrams` after a model change (already routine, §3's "Diagram export" note),
commit the PNG to `docs/UML/diagrams/`, then reference it from the `.qmd` page with:

```markdown
::: {.lightbox}
![<diagram id>: <one-line question it answers>. Source: `docs/UML/app.mdj`, package `<space>`
(ADR-096 — StarUML trial mode watermarks this image; a clean re-export follows once
licensed).](../UML/diagrams/<filename>.png)
:::
```

The `::: {.lightbox}` wrapper matches the project's existing Mermaid convention
(`rules_documentation_aesthetics.md §5`) so the image gets the same click-to-zoom. Used this way
2026-11-08 to replace all 4 Mermaid blocks across 3 `.qmd` pages — Mermaid was not merely
"rendering poorly" as first reported, it was not rendering at all in this Quarto book config (0
SVGs produced, raw `graph TD` source dumped as visible text; confirmed by inspecting the rendered
HTML directly). One block (BLUEPRINT's lineage-branching diagram) had no 1:1 UML match and became
a plain table instead of a forced-fit diagram.

## Sources

[arc42 sections](https://examples.arc42.org/sections/), [C4 model](https://c4model.com/), [C4 modelling guide](https://barkingiguana.com/writing/the-workshop-c4-modelling/), [Kruchten 4+1](https://arxiv.org/pdf/2006.04975), [views and viewpoints](https://btabok.iasaglobal.org/btabok_3/capability-descriptions/views-and-viewpoints/).

### History: diagrams of 2026-11-11 that are not in the model any more (records pass 2026-11-26)

> **Current state (2026-12-02):** the paragraphs below up to the table "HOME filters and audit: status of every diagram" are HISTORY (they speak of "Send to Audit", "Apply", "My view", a pending step per plot). They are not the description of the app. The model was brought to the current app on 2026-12-02 (step bar, Try, Confirm and add per place, audit log, one plot area, session register DM-SESSION); the truth for HOME is `.claude/design/home_audit_what_is_true_now.md`. The status table that follows is also from 2026-11-11.

> **HISTORICAL (2026-11-26):** `HOME-FILTER-FLOW`, `HOME-FILTER-MATRIX`, `HOME-FILTER-SCOPING` and `HOME-AUDIT-SCOPE` named in the next three paragraphs do NOT exist in `docs/UML/app.mdj` (checked by the UML builder, 2026-11-26); they are named here for the record only. They described "My view", the propagation dialog and plot scope, which the place model replaces (D-0662; `.claude/design/home_audit_what_is_true_now.md`). Do not redraw them: the diagrams that stand are `HOME-AUDIT-FLOW` and `UI-HOME-AUDIT` (see the table below).

**Added 2026-11-11 (HOME filters, issue #56):** `HOME-FILTER-FLOW` (as built: staged and applied
filters, what each consumer does, audit and export) and `HOME-FILTER-SCOPING` (concept: lineage cases
L1 T1=T2=T3, L2 T1=T2 with T3 different, L3 all different; red nodes = scope decisions still open).
Both are flowcharts in the HOME package. Concept text: `.claude/design/outdated/home_filter_scoping_concept.md`.
`HOME-FILTER-MATRIX` (columns Raw / Result / My view against table, plot, Send to Audit, export, Compare) was added the same day; in `HOME-FILTER-FLOW` My view is a stage before the plot and before Send to Audit.
Still to draw: the lineage object diagram of `1_test_data_ST22_dummy` and the cross-dataset sequence.

**Added 2026-11-11 (audit scope, issue #58):** `HOME-AUDIT-SCOPE` (flow: staged rows -> Send to Audit ->
propagation dialog this plot / all / all except -> column check -> pending step per plot -> Apply -> My view plot
and table, export) and `HOME-AUDIT-EFFECT` (what each scope option changes in the T1 file, the T2 file, T3 and
the export). Both show the code as built; pink boxes = to fix (found: column check follows the data view,
evezeyl/SPARMVET_VIZ#58; plots sharing a dataset get separate copies). The "Audited steps" and "Send to Audit"
boxes of `HOME-FILTER-SCOPING` and `HOME-FILTER-MATRIX` carry the tag `detail = HOME-AUDIT-SCOPE`.
Eve's colour code: pink fill = to fix.

**Redrawn 2026-11-11 (issue #60), replacing the five HOME-FILTER-* / HOME-AUDIT-* diagrams of the same day:**
`HOME-EXPLORATION` (preview filters), `HOME-VIEW-MATRIX` (Exploration vs Audit workspace), `HOME-AUDIT-LINEAGE`
(levels 0-3 on real ST22 collections), `HOME-AUDIT-FLOW` (make, apply, check, remove a step), `HOME-AUDIT-EFFECT`
(what each level changes), `HOME-AUDIT-CACHE` (original vs audit cache, chained keys), `HOME-AUDIT-PANEL`
(layout sketch). They show the TARGET model of `home_preview_filters.md` and `home_audit_steps.md`; pink boxes =
to build or fix. Boxes with "(detail: X)" carry the tag `detail = X`.

**Added 2026-11-11 (later):** wireframes `UI-HOME-EXPLORATION` (audit mode off) and `UI-HOME-AUDIT` (audit mode on)
show the target screen; `UI-HOME The screen as built today` keeps the screen before the redesign. In the
wireframes light blue = new or changed, darker blue = audit mode, grey = notes. Open in them: where the mode switch
sits, and what stays of the existing right panel (Inherited Tier 2 nodes, filter inventory).

**Update 2026-11-11 (later):** `HOME-AUDIT-PANEL` removed (redundant with `UI-HOME-EXPLORATION` and `UI-HOME-AUDIT`).
In the effect and cache diagrams "rebuilt" is replaced by "recomputed"; nothing is copied, a stage is reused or
recomputed. The new-step dialog has Cancel and Apply (no draft list). Compare is a toggle gated by
`comparison_mode_enabled`.

**Consistency review 2026-11-11 (end of day):** all HOME filter and audit diagrams, both design files and the ADRs were
checked against each other and against the code and the ST22 recipe; corrections made: plot id `mlst_bar` (was a
file name), "audit mode" instead of "audit workspace", "recomputed" instead of "rebuilt", four reach options, value
filters never early, the mode switch at the left of the group-tabs row (`UI-HOME-EXPLORATION`, `UI-HOME-AUDIT`),
planned use cases added to `UC-HOME`, ADR numbering fixed (`ADR-098` = what is built, `ADR-099` = the target). The
`SEQ-AUDIT` diagram keeps its name. The page docs/appendix/data_lifecycle_theater.qmd that embedded its picture is deleted (2026-12-20), and so is the picture `SEQ-AUDIT_Exploration_and_audit.png`.
Remember: `audit_uml_model.py` checks tags against the repository only, not whether diagrams agree with each other.

**Pending after Eve confirms section 18 of `home_audit_steps.md` (stage and reach):** redraw `HOME-AUDIT-LINEAGE` and
`HOME-AUDIT-EFFECT` (levels 0-3 become stage x reach), add the review safeguards to `HOME-AUDIT-FLOW` (post-condition
check, "no effect" status, warnings), and show the entity counts in the project overview. Until then those two diagrams
show the levels of section 5 as agreed earlier.

**The `from:` change (2026-12-20, task UML-AFTER-FROM):** `HOME-AUDIT-LINEAGE` and `HOME-AUDIT-EFFECT` still show a T2 per table and a T3 per plot. Their first box says "OLD FORM, TO REDRAW" until they are redrawn with named T2 and named T3 places, a plot that reads one place with `from:`, and the place the audit makes for one plot (D-1426, D-1452, D-1456, D-1514, D-1612). The three HOME wireframes show the button "?Recipe" above the Info panel (D-1635, D-1658); add its `code` tag (`app/handlers/recipe_guide_handlers.py:guide_button_ui`) when the branch is merged.

**Added 2026-11-11 (guard rails, issue #64):** `HOME-AUDIT-GUARDRAILS` (info, warning, confirm with a reason, block, with
the check ids of `home_audit_steps.md` section 19); `HOME-AUDIT-FLOW` now shows the guard rails, the reason category, the
acknowledged warnings and the read-only lineage map (own renderer in HOME; data from `blueprint_arch`; Blueprint
unchanged); the audit wireframe dialog lists them.

**Added 2026-11-11 (developer review, `home_audit_steps.md` section 20):** `HOME-AUDIT-COMPONENTS` (planned pure components:
recipe graph, event log, step compiler, guard rails, policy, audit cache; layers; tests); `HOME-AUDIT-FLOW` is now
three steps (what, check with an effect preview, why) and ends in the pre-export review. The wireframe dialog text still
shows one dialog and is brought in line when Eve confirms D4.

## HOME filters and audit: status of every diagram (checked 2026-11-11)

Statuses: **target** (the design Eve agreed or proposed), **pending** (waits for a decision), **as built** (describes today's app, kept
until the change is built; tracked by `AUDIT-REPLACE-1` in `tasks.md`), **valid** (still true).

| Diagram | Status | Note |
|---|---|---|
| HOME-EXPLORATION, UI-HOME-EXPLORATION | target | |
| HOME-VIEW-MATRIX | OUTDATED, to redraw | to redraw to the place model: the columns Source, T1, T2, T3 and the shown place (D-0655); it still keeps the old choice |
| UI-HOME-AUDIT | AS BUILT (not the target) | the screen as built today, and its documentation says so; the target screen (toggle beside the title, no plot tabs, Compare above the plot, the step bar) is not drawn yet |
| HOME-AUDIT-FLOW | redrawn 2026-11-26 (three parts) | the flow as built, with the old parts named "(built, to go)"; the planned target flow as an amber column (choose places, show, condition on the table shown, try, verify the table at each place, reason and "Add to audit pipeline"; the step bar, D-0663; no plot tabs and Compare above the plot), each planned box with its ledger number; a grey group "Not decided" with five boxes (D-0662) |
| HOME-AUDIT-CACHE, HOME-AUDIT-COMPONENTS | redrawn 2026-11-26 | built parts marked BUILT, decided-not-built parts carry their ledger number; the 2026-11-15 draft components are marked NOT BUILT, NOT confirmed |
| HOME-AUDIT-GUARDRAILS | outdated in part (stays so) | not built; has a fourth level (confirm with a reason) that D-0026 does not show; listed for the owner |
| HOME-AUDIT-LINEAGE, HOME-AUDIT-EFFECT | redrawn 2026-11-26 | the levels 0-3 are gone; they show the places T1:<table>, T2:<table>, T3:<plot> (built, PROVISIONAL) |
| UI-HOME The screen as built today, SEQ-AUDIT, COM-REACTIVE, C4-COMP-HOME | as built | replaced when audit mode is built |
| UC-HOME | mixed | four old use cases renamed "(replaced by audit mode, ADR-099)"; four planned ones added |
| STM-STAGE, SEQ-OPEN, SEQ-EXPORT | valid | gain audit companions when built |

`audit_uml_model.py` checks tags against the repository; it does not check that diagrams agree with each other. That check is the
Checker persona of `.claude/workflows/design_review_personas.md` and is run by hand.

**Added 2026-11-12 (hash model, Eve):** `DM-KEYS` (general picture: what each hash is made from and what it answers) with the details `DM-KEYS-CHAIN`, `DM-KEYS-USE`, `DM-KEYS-EXPORT`, in the "Data and configuration" package; changed `HOME-AUDIT-CACHE`, `EXP-MODES`, `STM-STAGE`, `SEQ-EXPORT`. The general model points to the details by name ("Detail: DM-KEYS-..."). Content: `.claude/design/home_evidence/home_hash_model_2026-11-12.md`.

**Updated 2026-11-25 (owner's order, channel M691 point 4; the model describes what is built on `dev`).** `C4-COMP-HOME`: added the lineage panel (`lineage_handlers`, `lineage_view`, `lineage_step`, `lineage_view.js`, `lineage_data`, `plan_composer`), the audit places (`audit_places`, `audit_view`, `audit_copy`, `recipe_graph`) and the ids (`id_completion`, `id_check_run`, `id_warning_handlers`) with their relations. `REQ-CORE`: `REQ-VIZ-META-01` (metadata rules J16, J17, S10), `REQ-VIZ-AUDIT-02` (places; metadata is not a place), `REQ-VIZ-IDS-01` (completion of the ids). `UI-HOME-AUDIT`: the panel "Path of the data". `UC-HOME`: audit use cases now implemented, two added (small form for a result table no plot reads; the id warning). `DM-RECIPE`: `output_fields`, `final_contract` and `spec` removed, `completion`, `is_entity_id`, the metadata join rule and `ui_label` added. Retired words (My view, `tier_toggle`, Raw and Result) replaced in `UI-HOME`, `SEQ-AUDIT`, `SEQ-OPEN`, `COM-REACTIVE`, `HOME-EXPLORATION`, `HOME-AUDIT-FLOW`, `UI-HOME-EXPLORATION`. The ADR tags that pointed at the superseded ADR-098 now point at ADR-099. Status `partial` marks the PROVISIONAL first form of the audit places; PROVISIONAL words are said in the element text. Still drifted, not redrawn: `HOME-AUDIT-*` target diagrams (levels, project overview), `SEQ-AUDIT` as a whole, `STM-STAGE`, `DM-KEYS*`.

**Updated 2026-11-26 (owner's order, channel M692 part B).** Laid out: `C4-COMP-HOME` (clusters beside the code module they talk to), `UC-HOME` (three columns, no overlaps). Checked by numbers: `REQ-CORE`, `UI-HOME-AUDIT` (no overlaps of drawn elements). Redrawn to the built and decided design: `HOME-AUDIT-LINEAGE`, `HOME-AUDIT-EFFECT`, `HOME-AUDIT-FLOW`, `HOME-AUDIT-CACHE`, `HOME-AUDIT-COMPONENTS`; the old audit levels, the reach selector, "remove last / remove all", the pre-export review and the project overview are removed or replaced. Old words changed in `HOME-VIEW-MATRIX`, `UI-HOME-AUDIT`, `DM-KEYS-USE`. Not changed and listed for the owner: `DM-KEYS`, `DM-KEYS-CHAIN`, `DM-KEYS-EXPORT` (initials, event log, record hash, not built), `HOME-AUDIT-GUARDRAILS`.

**Cleaned 2026-11-26 (owner's order, channel M694; the rule: every element is the current build or a planned, accepted build with a ledger number, nothing else).**
- Removed: the five empty "Flowchart by Mermaid" packages (left by the retired `generate_diagram` shortcut, added in commit `d0d4f379` on 2026-11-09, never removed because deleting an empty diagram-owner package failed in the old StarUML; it works in 8.1), the default empty "Model" with the empty class diagram "Main", four orphan flowchart elements without a view (`TEST A`, `TEST B`, `TEST C` in EXP-MODES and one in HOME-EXPLORATION), and the node "TO CHANGE (code): one list per (view, dataset)" of HOME-EXPLORATION (never decided; the built rule is D-0311, D-0505, D-0506).
- Moved and renamed: the package of GALLERY-BUNDLE went from the project root into GALLERY; the wrappers "Flowchart1", "Flowchart2" and "Wireframe1" are named like their diagram (COM-REACTIVE-*, GALLERY-BUNDLE, UI-HOME, UI-GALLERY, UI-BLUEPRINT, UI-TESTLAB, UI-FRAME); the roles "Role1" to "Role7" of the four sequence diagrams carry the name of their lifeline.
- Stale words fixed: "Raw (T1) / Result (T2)" in HOME-EXPLORATION and UI-HOME-EXPLORATION is now "Table to view: Source, T1, T2 or T3" (D-0310); the per-table key of HOME-AUDIT-CACHE is built (ADR-101). HOME-VIEW-MATRIX keeps the old choice and carries an OUTDATED note (owner's decision: redraw or remove).
- Conventions added: (1) every diagram that holds untagged flow nodes or panels has a `status` tag of its own (`implemented` or `partial`); its nodes inherit it, and a "decided, not built" node names its ledger number in its text. (2) A component that is drawn both in C4 (Architecture) and in UML (Requirements, as the thing a requirement is satisfied by) has the same `status`, `code`, `flag`, `adr`, `test` tags on both and a tag `counterpart` that names the other copy.

**Added 2026-11-26 (owner's order, channel M698 section A point 2).** `DM-KEYS-HOME-AUDIT` (package "Data and configuration"): one diagram of the chain of keys and hashes of HOME and the audit, read from the code (`.claude/design/studies/scratch_records_2026-11/uml/keys_facts.md`, every line with file:line). Six columns: inputs, the key of one table (`E . rC . dC . [a1]`, `. [s2] . [a2]`, `. [s3] . [a3]`), session and stored tables with the places where a key is checked, audit, export, refusal/import/ids. White boxes are BUILT (`status` implemented or partial, `code` tag), grey boxes are DECIDED not built with the ledger number in the name (D-0331, D-0333, D-0345, D-0478), yellow boxes are NOT DECIDED (a hash per file, the content hash `c`, the steps hash `A` and the record hash `Rec`, the keys of the audit tables in the export); the documentation of every box starts with BUILT, PARTIAL, DECIDED not built or NOT DECIDED. The four older key diagrams were deleted on 2026-11-26 (owner's order, channel M700 point 3); see the line below.

**Convention added 2026-11-26 (records pass; UML builder):** an element whose name ends with "(built, to go)" is old thinking that is still built and is scheduled for removal (task AUDIT-OLD-SCOPE-REMOVE-1: DONE 2026-11-27 by FLOW-3; an element still named "(built, to go)" in `docs/UML/app.mdj` describes code that is gone and is to be removed from the model by the UML session); a planned element carries its ledger number (the step bar: D-0663; the removal and the one rename of the stored names: D-0665; the rest of the target flow: D-0655 to D-0657, D-0662). The model is read together with `.claude/design/home_audit_what_is_true_now.md`.

**Deleted 2026-11-26 (owner's order, channel M700 point 3).** `DM-KEYS`, `DM-KEYS-CHAIN`, `DM-KEYS-USE` and `DM-KEYS-EXPORT` (added 2026-11-12, lines above) with their wrapper elements and the 137 model elements they owned; replaced by `DM-KEYS-HOME-AUDIT`. Nothing else in the model showed those elements; pointers "Detail: DM-KEYS-..." in the documentation of the `EXP-MODES` and `HOME-AUDIT-CACHE` boxes now point to `DM-KEYS-HOME-AUDIT`. Words (owner's rule): the table a plot reads is T1, T2 or T3 depending on which tiers have steps, T3 is the last data tier, so the model says "Result data (T3)" (owner, 2026-11-26: it is the result table and what a plot reads) or "the table the plot reads", never "the plot's table" or "plot data" (one box name and one documentation line changed in `DM-KEYS-HOME-AUDIT`; no other hit in the model).

**Redrawn 2026-12-17 (task BP-D2, after BP-S21).** The retired components of the old BLUEPRINT (`wrangle_studio`, `blueprint_handlers`, the navigator, `schema_registry`, `blueprint_mapper`, `group_plot_manager`, `join_designer`, the agent modules, `widget_text`, `blueprint_plot_view`, `blueprint_tier_refusal`, `plot_defaults_form`) and `COM-REACTIVE-BLUEPRINT` with its 49 processes were deleted; `C4-COMP-BLUEPRINT` now shows `screen`, `screen_model`, `map_panel`, `helper_tab`, `check_service`, `preview_service`, `export_service` and `recipe_agent`. `lineage_view.js` is tagged `app/src/www/lineage_view.js` (moved by BP-ALERTS-ONLY, D-1396). The diagram PNGs of `docs/UML/diagrams/` were refreshed for UI, UC and C4.
