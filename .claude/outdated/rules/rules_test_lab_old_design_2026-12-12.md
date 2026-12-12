Replaced by D-1163, D-1175, D-1187, D-1158, D-1185 and the page `.claude/design/spaces/TEST_LAB.md` sections 3, 6.8, 12 and 14 (CONSOL-RULES-SPLIT, D-1260, 2026-12-12). Old wording of `.claude/rules/rules_test_lab.md`, not a rule; sections 2a, 2c, 2d, 3d and 4 are live again in the rules file until the retirement (TL10) is built, so they are not here.

## Section 8: file layout (old lines 212-263 of the file)

## 8. File Layout

```
libs/utils/
  src/utils/
    id_patterns.py            # PatternSuggestion, detect_patterns, apply_pattern, suggest_regex

libs/id_reconciliation/
  pyproject.toml              # polars, utils, rapidfuzz
  README.md
  src/id_reconciliation/
    __init__.py               # public API exports
    core.py                   # IDReconciliationEngine orchestrator
    matcher.py                # exact / fuzzy / pattern matching engines
    pattern_detector.py       # thin re-export shim → utils.id_patterns
    id_transformation.py      # IdTransformation YAML persistence
    data_structures.py        # IDPair, MatchResult, IdTransformation
  tests/
    conftest.py
    test_core.py
    test_matcher.py
    test_pattern_detector.py
    test_transformation.py
    id_reconciliation_integrity_suite.py

libs/test_lab/
  pyproject.toml              # polars, numpy, openpyxl, pyyaml (id_reconciliation/ingestion permitted, rules_runtime_environment.md Tier 2 exception — not currently used)
  README.md
  scenarios/                  # named scenario YAMLs (user-created, git-ignored)
  src/test_lab/
    __init__.py
    bootstrapper.py           # DataAnalysisRecipeBootstrapper
    aqua_synthesizer.py       # AquaSynthesizer
    anonymiser.py             # Anonymiser
    reformatter.py            # DataReformatter
    scaffolder.py             # DataAnalysisRecipeScaffolder
    extractor.py               # XlsxExtractor
  tests/
    test_bootstrapper.py
    test_synthesizer.py
    test_anonymiser.py
    test_reformatter.py
    test_scaffolder.py
    test_extractor.py
```

There is no `TestLabSession` class and no `conftest.py` in `libs/test_lab/tests/` today — see §6 for the coordinator role actually in place (`TestLabStudio`, Tier 3).

`libs/test_lab/` may depend on `libs/id_reconciliation/` and `libs/ingestion/` (named exception to the Clear Lines policy, `rules_runtime_environment.md` Tier 2) but as of 2026-11-07 uses neither at runtime. MUST NOT depend on transformer, viz_factory, blueprint_arch, or connector.

---


## Section 7: flag values line (old lines 195-195 of the file)

**Flag values:** pipeline-static=false, pipeline-exploration-simple=false, pipeline-exploration-advanced=false, standalone=false, **developer=true**, **qa=true**.

## Section 5: what TEST_LAB handles and does not handle (old lines 163-173 of the file)

**What TEST_LAB handles:** two files, one key column each; exact match detection; pattern-based transformation suggestion (prefix/suffix removal, case normalization, delimiter extraction); fuzzy matching for remaining unmatched IDs; `IdTransformation` YAML generation.

**What TEST_LAB does NOT handle:**

| Out of scope | Belongs in |
|---|---|
| Composite join keys (`on: [col1, col2]`) | BLUEPRINT Join Designer |
| Three-way or n-way matching | Run pairwise in TEST_LAB, combine in BLUEPRINT |
| Join strategy (inner/left/outer) | BLUEPRINT Join Designer |
| Post-join wrangling | BLUEPRINT / data analysis recipe `tier2:` |


