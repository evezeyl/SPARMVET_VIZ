# TEST_LAB Rules (rules_test_lab.md)

**Authority:** @dasharch
**Status:** ACTIVE — enforced immediately (2026-05-21, ADR-084).
**Companion ADR:** ADR-084 (architecture_decisions.md)
**Design spec:** `.claude/design/spaces/TEST_LAB.md`

---

## Absolute Prohibitions

1. **NEVER import Shiny in `libs/test_lab/`.** The library stays usable without the app; Shiny wiring belongs in `app/testlab/` and `app/handlers/` (ADR-045).
2. **A file that a TEST_LAB tool writes about its own run (`dummy_data.yaml`, `decisions.yaml`) is never a recipe:** its first line says so, it has no `id:` with `data_schemas:`, and only TEST_LAB reads it, so that it is never loaded as one.
3. **NEVER generate composite-key join logic from TEST_LAB.** Keys of several columns belong to BLUEPRINT's Join Designer. No name of an id column is assumed (D-1181).
4. (Removed 2026-12-23 with the recipe scaffolding of TEST_LAB.)
5. **`libs/test_lab/` imports only `utils`** of the repository's libraries (the exception of `rules_runtime_environment.md` section 4 still names `ingestion`; it is not used).
6. **NEVER persist T3-style ghost state in TEST_LAB.** Tools are stateless. Only named files the user saves persist (decision records, the dummy data record and id map). No ghost saves, no `_autosave_*.json`.
7. **NEVER mount TEST_LAB UI without `test_lab_enabled: true`.** Positive inclusion (ADR-071): the TEST_LAB panel must not exist in the DOM unless the flag is active.
8. **NEVER use `sys.path.append/insert` in `libs/test_lab/` tests.** All imports resolve via `pip install -e` (ADR-011/016; the rule for every test: `rules_runtime_environment.md` section 3).

---

## 1. Stateless Tool Principle (ADR-084 §1)

TEST_LAB is a **toolbox**, not a workspace with session continuity.

- Each tool (Prepare and check files, Dummy data, Anonymise) runs to completion and returns a downloadable file.
- Between runs, tools hold no state. Closing a tool panel resets it to empty state.
- **Named files only persist**: the files the user saves from a run.
- Unsaved results (match tables, preview rows, progress messages) are in-memory and lost on panel close or browser refresh.

**Implementation rule:** TEST_LAB handlers MUST NOT create `reactive.Value` stores that accumulate state beyond the current tool interaction. A tool's reactive graph resolves from inputs to outputs with no side effects outside the panel.

---

## 2. Shared matching code

A matching primitive that two domain libraries need goes in `libs/utils/` (today `utils.value_variants`).

---

## 3. Records of a tool

See prohibition 2.

---

## 4. (Removed 2026-12-23)

TEST_LAB has no recipe scaffolding. A recipe from data files is made in BLUEPRINT: `.claude/design/spaces/TEST_LAB.md` section 12.4.

---

## 5. One id column per file

TEST_LAB compares ids across a set of files with the one id column the user names in each file (D-1147, D-1160; `.claude/design/spaces/TEST_LAB.md` section 6.8). Keys of several columns belong to BLUEPRINT.

- **A pair of ids that differ only in their numbers is offered, as a guess, only when neither id has a match and they differ by one digit or by two swapped neighbouring digits** (D-1930; TEST_LAB and the id warning of HOME use the one rule `utils.value_variants.numbers_pair_suggested`). The format is often alike while the numbers usually mean different samples; a likely typing error is seen without treating two samples as one. Nothing is changed unless the user accepts it, and a wrong number that is another real id cannot be found by the app. The user can turn the check off in TEST_LAB (D-1932; it is on at the start; HOME has no switch).
- **The guess of a search pattern from example ids has a screen of its own in TEST_LAB** (D-1889; decided, NOT built: there is no screen; `utils.id_patterns.suggest_regex` guesses from one example and no screen calls it).

---

## 6. Two-Category Law for TEST_LAB (ADR-045 applied)

The law: `rules_app_structure.md` section 1. Where each side lives in TEST_LAB:

| Category | Where it lives | Rule |
|---|---|---|
| Pure logic | `libs/test_lab/`, `libs/utils/src/utils/value_variants.py` | Zero Shiny imports. Importable from headless scripts and tests. |
| Shiny reactive wiring | `app/testlab/`, `app/handlers/test_lab_handlers.py` | `@render.*`, `@reactive.Effect`, `@reactive.Calc` only. |

`test_lab_studio.py` (under `app/modules/`) is a module-level orchestrator class. It may hold Python state but MUST NOT import `shiny.reactive` or register `@render.*` functions. Those belong in `test_lab_handlers.py`.

`libs/test_lab/` classes (`Anonymiser`) must not reference Shiny types, including in `TYPE_CHECKING` blocks. There is no `TestLabSession` class in the library — `TestLabStudio` (`app/modules/test_lab_studio.py`, Tier 3) plays that per-interaction coordinator role, outside the library and outside the Two-Category Law boundary by design.

---

## 7. App features Gate: `test_lab_enabled` (ADR-071, ADR-084 §7)

TEST_LAB is a developer-app features feature gated by `test_lab_enabled`.

**Flag values:** the values per app features file are in `.claude/rules/rules_app_features_flags.md`; the decided state of the gate (on in the release for scientists and developers, off in web-demo and the pipeline deployments) is `.claude/design/spaces/TEST_LAB.md` section 14 (D-1158, D-1185).

The TEST_LAB nav pill and all panel DOM nodes MUST be conditionally created:

```python
# Correct
if bootloader.is_enabled("test_lab_enabled"):
    yield ui.nav_panel("Test Lab", ...)

# Wrong — CSS-hiding an always-created element
yield ui.nav_panel("Test Lab", ..., style="display:none")
```

Code MUST NOT check `app features in ("developer", "qa")`. Standard anti-pattern prohibition from `rules_app_features_flags.md`.

---

## 8. File Layout

Design: the layers, where each piece lives and the names of the new libraries: `.claude/design/spaces/TEST_LAB.md` section 3.1 and 3.2. An older layout is archived in `.claude/outdated/rules/rules_test_lab_old_design_2026-12-12.md`.

---

## 9. Debug and Testing Protocol

TEST_LAB libraries follow the standard protocol (rules_verification_testing.md §1-3). Additions:

- Test outputs go to `tmpAI/test_lab/` (agent scratch), never `tmp/test_lab/` (reserved for @verify).
- The record of Dummy data (`dummy_data.yaml`) and of the decisions (`decisions.yaml`) is tested by writing it, reading it back and comparing.

---

## 10. Audit Checklist

Run at session end when any TEST_LAB file was modified:

```bash
# No Shiny imports in the library
grep -rn "from shiny\|import shiny" libs/test_lab/ --include="*.py"

# No app features name checks in the TEST_LAB screens
grep -rn "app features.*developer\|app features.*qa" app/handlers/test_lab_handlers.py app/testlab/ 2>/dev/null

# No sys.path in test files
grep -rn "sys\.path" libs/test_lab/tests/ 2>/dev/null
```

All commands must return zero output. Any hit is a protocol violation — fix before ending the session.
