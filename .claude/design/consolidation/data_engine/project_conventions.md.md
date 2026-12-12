# Checklist: `.claude/knowledge/project_conventions.md, engine parts only`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes (engine parts)**

Engine rows of the file registry and of sections 5, 6, 10 and 12. The other sections (UI shell, path authority, Blueprint, Viz Factory, Gallery, notifications, deployment errors, palette, agent adapter) are not the data engine and stay.

| Element of the source (lines) | Where it went |
|---|---|
| 30 `orchestrator.py`: HOME's build | DE sections 8 and 13 |
| 31 `app/shared/build.py`: the shared build, read, completion of the ids (D-0613, D-1137) | DE section 8 |
| 32 `app/shared/engines.py`: the one place that imports the engine entry files; choice by `data_engine` / `plot_engine` (D-0219, D-0247) | DE section 5.1 |
| 33 `table_keys.py`: keys, a series of labelled parts (ADR-089, ADR-101, D-0240) | DE section 7 |
| 34-37 `ingestor.py`, `data_wrangler.py` (layer 1), `data_assembler.py` (layer 2, `sink_parquet`), `config_loader.py` | DE section 13 (code map) and section 5.2 (one registry). `sink_parquet` of the assembler is stale: the anchor is written by `anchor.py` (DE section 6) |
| 45 `protocol_tiered_data.md` "Short-Circuit, Predicate Pushdown" | Replaced by DE section 4 (see `protocol_tiered_data.md.md`) |
| 46 `test_action_recipe_pairs.py` (1:1:1) | DE section 5.2 and 12 |
| 51-52 `debug_assembler.py` (mirrors the orchestrator), `debug_gallery.py` | DE section 12 (the assembler runner); `debug_gallery.py` belongs to the plot engine (CONSOL-PLOT-ENGINE) |
| 112-118 section 4 locations: stored tables in Location 3 | Replaced: the stored tables are in `SPARMVET-VIZ_APP/tables` (D-0739, D-0731): DE section 6 |
| 121-125 section 5 tiered lifecycle: T1 via `sink_parquet` in `DataAssembler`, T3 "reactive transient view" | Stale; replaced by DE sections 4 and 6 (D-0343: T3 stored when the plot has own steps) |
| 173-177 section 6 logic authority: registry recognition, contract boundary (last `polars_select`) | DE sections 5.2 and 4 |
| 227-235 section 10 pipeline stability and YAML resilience (ADR-042): `on` as boolean `True`, `isinstance(k, str)`, type-safety in recoding, contract mapping | The unquoted `on` is refused by the checker now (ADR-042 note, DEC02): spec. The published columns: DE section 4. "recode_values" is not a registered action name today (`polars_*` list): dropped |
| 237-262 section 12 `data_refresh_trigger`: the one broadcast signal "source data changed, rebuild everything"; cache bust sequence on import (delete `{anchors_dir}/{ds_id}.parquet`, clear the LF cache entry, increment the trigger) | The reactive signal belongs to HOME (`home_theater.py` and the handlers listed by grep use it). The file deletion of the bust sequence is replaced: a stored table is invalid when its key differs (D-0025), DE sections 6 and 7 |
