# engine: python-polars (reads uploaded files with Polars for the TEST_LAB tools)
# @deps
# provides: function:define_server (test_lab_handlers)
# consumes: app/modules/test_lab_studio.py (scaffold_from_uploads), libs/utils/src/utils/error_notice.py (notice — VERIF-FIX-2), shiny, libs/test_lab/src/test_lab/reformatter.py, libs/test_lab/src/test_lab/aqua_synthesizer.py, libs/test_lab/src/test_lab/dummy.py, libs/test_lab/src/test_lab/anonymiser.py, libs/id_reconciliation/
# consumed_by: app/src/server.py
# doc: .claude/rules/rules_test_lab.md §6, .claude/design/spaces/TEST_LAB.md
# @end_deps
"""
TEST_LAB Shiny reactive wiring (test_lab_handlers.py).

Owns all @render.* and @reactive.* for the TEST_LAB workspace.
Two-Category Law (ADR-045): no pure-logic code here — all data operations
live in libs/test_lab/ and are called from render functions below.

Individual tool panel handlers are added by:
  TL-UI-RECONCILE-1, TL-UI-SCAFFOLD-1, TL-UI-SYNTH-1,
  TL-UI-ANON-1, TL-UI-REFORMAT-1, DUMMY-DATA-SHARED-IDS (dummy data).
"""

import io
import tempfile
from pathlib import Path

import polars as pl
from shiny import render, reactive, ui
from shiny import Inputs, Outputs, Session
from shiny.types import SilentException

from utils.error_notice import notice


def define_server(
    input: Inputs,
    output: Outputs,
    session: Session,
    *,
    dev_studio,
    bootloader,
) -> None:
    """Register all @render.* and @reactive.* for the TEST_LAB workspace."""

    # ── ID Reconciliation (TL-UI-RECONCILE-1) ────────────────────────────

    def _recon_read_cols(info: dict) -> list[str]:
        try:
            sep = "\t" if Path(info["name"]).suffix.lower() == ".tsv" else ","
            return pl.read_csv(info["datapath"], separator=sep, n_rows=0).columns
        except Exception:
            return []

    def _recon_read_ids(info: dict, col: str) -> list[str]:
        sep = "\t" if Path(info["name"]).suffix.lower() == ".tsv" else ","
        df = pl.read_csv(info["datapath"], separator=sep, infer_schema_length=0)
        return df[col].drop_nulls().cast(pl.Utf8).unique().to_list()

    @output
    @render.ui
    def tl_reconcile_ui():
        return ui.div(
            ui.p(
                "Upload two TSV/CSV files to reconcile their ID columns (pairwise matching).",
                class_="text-muted small",
            ),
            ui.input_file(
                "tl_recon_file1", "Reference file",
                accept=[".tsv", ".csv", ".txt"], multiple=False,
            ),
            ui.input_file(
                "tl_recon_file2", "Target file",
                accept=[".tsv", ".csv", ".txt"], multiple=False,
            ),
            ui.output_ui("tl_recon_columns_ui"),
            ui.input_action_button(
                "tl_recon_precheck", "PRE-CHECK",
                class_="btn btn-primary btn-sm mt-2",
            ),
            ui.output_ui("tl_recon_precheck_result_ui"),
            ui.input_action_button(
                "tl_recon_run", "Reconcile",
                class_="btn btn-primary btn-sm mt-1",
            ),
            ui.output_ui("tl_recon_status_ui"),
            ui.output_ui("tl_recon_m2m_ui"),
            ui.output_ui("tl_recon_patterns_ui"),
            ui.output_ui("tl_recon_threshold_ui"),
            ui.output_data_frame("tl_recon_table"),
            ui.download_button(
                "tl_recon_download", "Download Id transformation YAML",
                class_="btn btn-primary btn-sm mt-2",
            ),
            class_="p-2",
        )

    @reactive.Calc
    def _recon_file1_info():
        f = input.tl_recon_file1()
        return f[0] if f else None

    @reactive.Calc
    def _recon_file2_info():
        f = input.tl_recon_file2()
        return f[0] if f else None

    @reactive.Calc
    def _recon_cols1():
        info = _recon_file1_info()
        return _recon_read_cols(info) if info is not None else []

    @reactive.Calc
    def _recon_cols2():
        info = _recon_file2_info()
        return _recon_read_cols(info) if info is not None else []

    @output
    @render.ui
    def tl_recon_columns_ui():
        cols1 = _recon_cols1()
        cols2 = _recon_cols2()
        if not cols1 or not cols2:
            return ui.p("Upload both files to select ID columns.", class_="text-muted small")
        return ui.div(
            ui.input_select(
                "tl_recon_ref_col", "Reference ID column",
                choices=cols1, selected=cols1[0],
            ),
            ui.input_select(
                "tl_recon_target_col", "Target ID column",
                choices=cols2, selected=cols2[0],
            ),
        )

    @reactive.Calc
    @reactive.event(input.tl_recon_precheck)
    def _recon_precheck():
        from id_reconciliation import IDReconciliationEngine
        info1 = _recon_file1_info()
        info2 = _recon_file2_info()
        if info1 is None or info2 is None:
            return None
        try:
            ref_col = input.tl_recon_ref_col()
            target_col = input.tl_recon_target_col()
        except Exception:
            return None
        ref_ids = _recon_read_ids(info1, ref_col)
        target_ids = _recon_read_ids(info2, target_col)
        return IDReconciliationEngine().precheck_compatibility(ref_ids, target_ids)

    @output
    @render.ui
    def tl_recon_precheck_result_ui():
        if input.tl_recon_precheck() == 0:
            return ui.div()
        chk = _recon_precheck()
        if chk is None:
            return ui.p(
                "Upload both files and select columns first.",
                class_="text-warning small mt-1",
            )
        cleaning = "yes" if chk["needs_cleaning"] else "no"
        n_sugg = len(chk["top_suggestions"])
        msg = (
            f"Pre-check: {chk['overlap_count']} / {chk['total_ref']} IDs overlap "
            f"({chk['overlap_pct']}%). "
            f"Unmatched: {chk['unmatched_count']}. "
            f"Cleaning needed: {cleaning}. "
            f"Pattern suggestions: {n_sugg}."
        )
        return ui.p(msg, class_="text-muted small mt-1")

    @reactive.Calc
    @reactive.event(input.tl_recon_run)
    def _recon_results():
        from id_reconciliation import IDReconciliationEngine
        info1 = _recon_file1_info()
        info2 = _recon_file2_info()
        if info1 is None or info2 is None:
            return None
        try:
            ref_col = input.tl_recon_ref_col()
            target_col = input.tl_recon_target_col()
        except Exception:
            return None
        ref_ids = _recon_read_ids(info1, ref_col)
        target_ids = _recon_read_ids(info2, target_col)
        return IDReconciliationEngine().reconcile(ref_ids, target_ids)

    @output
    @render.ui
    def tl_recon_status_ui():
        if input.tl_recon_run() == 0:
            return ui.div()
        results = _recon_results()
        if results is None:
            return ui.p(
                "Upload both files and select columns first.",
                class_="text-warning small mt-1",
            )
        from collections import Counter
        counts = Counter(r.match_type for r in results)
        parts = " | ".join(f"{t}: {n}" for t, n in sorted(counts.items()))
        return ui.p(
            f"Reconciliation complete — {len(results)} ref IDs. {parts}.",
            class_="text-muted small mt-1",
        )

    @output
    @render.ui
    def tl_recon_m2m_ui():
        if input.tl_recon_run() == 0:
            return ui.div()
        results = _recon_results()
        if not results:
            return ui.div()
        from id_reconciliation import detect_many_to_many
        m2m = detect_many_to_many(results)
        if not m2m:
            return ui.div()
        preview = ", ".join(list(m2m.keys())[:5])
        extra = f" and {len(m2m) - 5} more" if len(m2m) > 5 else ""
        return ui.div(
            ui.p(
                f"Warning: {len(m2m)} ref IDs match multiple targets ({preview}{extra}). "
                "A written reason is required before downloading the id transformation.",
                class_="text-warning small mt-1",
            ),
            ui.input_text_area(
                "tl_recon_m2m_reason",
                "Reason for accepting many-to-many matches",
                placeholder="Explain why these IDs match multiple targets...",
                rows=3,
            ),
        )

    @output
    @render.ui
    def tl_recon_patterns_ui():
        if input.tl_recon_run() == 0:
            return ui.div()
        results = _recon_results()
        if not results:
            return ui.div()
        applied = list(dict.fromkeys(
            r.transform_applied for r in results
            if r.match_type == "pattern" and r.transform_applied
        ))
        if not applied:
            return ui.div()
        items = [ui.tags.li(t, class_="small") for t in applied]
        return ui.div(
            ui.p("Patterns applied during matching:", class_="text-muted small mt-2"),
            ui.tags.ul(*items, class_="text-muted"),
        )

    @output
    @render.ui
    def tl_recon_threshold_ui():
        if input.tl_recon_run() == 0:
            return ui.div()
        results = _recon_results()
        if not results:
            return ui.div()
        return ui.div(
            ui.input_slider(
                "tl_recon_threshold",
                "Minimum certainty to include in id transformation (1.0 = exact matches only)",
                min=0.5, max=1.0, value=0.7, step=0.05,
            ),
            class_="mt-2",
        )

    @output
    @render.data_frame
    def tl_recon_table():
        if input.tl_recon_run() == 0:
            return None
        results = _recon_results()
        if not results:
            return None
        from id_reconciliation import format_match_table
        return render.DataGrid(format_match_table(results).to_pandas(), width="100%")

    @render.download(filename=lambda: "id_transformation.yaml")
    async def tl_recon_download():
        from id_reconciliation import IDReconciliationEngine, detect_many_to_many
        results = _recon_results()
        if not results:
            yield b""
            return
        try:
            threshold = float(input.tl_recon_threshold())
        except Exception:
            threshold = 0.7
        try:
            ref_col = input.tl_recon_ref_col()
            target_col = input.tl_recon_target_col()
        except Exception:
            ref_col = "ref_id"
            target_col = "target_id"
        filtered = [r for r in results if r.certainty >= threshold]
        engine = IDReconciliationEngine()
        id_transformation = engine.generate_transformation(filtered, ref_col, target_col)
        m2m = detect_many_to_many(results)
        if m2m:
            try:
                reason = input.tl_recon_m2m_reason()
                if reason:
                    id_transformation.metadata["many_to_many_reason"] = reason
            except Exception:
                pass
        yield id_transformation.to_yaml().encode()

    # ── end TL-UI-RECONCILE-1 ────────────────────────────────────────────

    # ── Data analysis recipe Scaffolding (TL-UI-SCAFFOLD-1) ──────────────────────────

    @output
    @render.ui
    def tl_scaffold_ui():
        return ui.div(
            ui.input_text(
                "tl_scaffold_data_analysis_recipe_id",
                "Data analysis recipe ID (snake_case)",
                placeholder="my_data_analysis_recipe",
            ),
            ui.input_file(
                "tl_scaffold_files",
                "Data TSV/CSV files (one or more)",
                accept=[".tsv", ".csv", ".txt"],
                multiple=True,
            ),
            ui.input_file(
                "tl_scaffold_meta_file",
                "Metadata TSV (optional — generates metadata_schema stub)",
                accept=[".tsv", ".csv", ".txt"],
                multiple=False,
            ),
            ui.input_text(
                "tl_scaffold_join_key",
                "Join key column",
                value="sample_id",
                placeholder="e.g. sample_id",
            ),
            ui.output_ui("tl_scaffold_recon_ui"),
            ui.input_action_button(
                "tl_scaffold_run", "Scaffold Data analysis recipe",
                class_="btn btn-primary btn-sm mt-2",
            ),
            ui.output_ui("tl_scaffold_status_ui"),
            ui.download_button(
                "tl_scaffold_download", "Download data analysis recipe ZIP",
                class_="btn btn-primary btn-sm mt-1",
            ),
            class_="p-2",
        )

    @reactive.Calc
    def _scaffold_file_infos():
        files = input.tl_scaffold_files()
        return list(files) if files else []

    @reactive.Calc
    def _scaffold_meta_info():
        f = input.tl_scaffold_meta_file()
        return f[0] if f else None

    @output
    @render.ui
    def tl_scaffold_recon_ui():
        """Show bake-in-reconciliation controls only when reconciliation results exist."""
        results = _recon_results()
        if not results:
            return ui.div()
        return ui.div(
            ui.input_checkbox(
                "tl_scaffold_use_recon",
                "Bake in ID Reconciliation steps from above",
                value=False,
            ),
            ui.output_ui("tl_scaffold_recon_dataset_ui"),
            class_="mt-2 border-top pt-2",
        )

    @output
    @render.ui
    def tl_scaffold_recon_dataset_ui():
        try:
            use = bool(input.tl_scaffold_use_recon())
        except Exception:
            return ui.div()
        if not use:
            return ui.div()
        infos = _scaffold_file_infos()
        if not infos:
            return ui.p("Upload files above to select target dataset.", class_="text-muted small")
        names = [fi["name"] for fi in infos]
        return ui.input_select(
            "tl_scaffold_recon_dataset",
            "Write the ID cleaning steps into the recipe of this file (the reference file of the reconciliation)",
            choices={n: n for n in names},
            selected=names[0],
        )

    @reactive.Calc
    @reactive.event(input.tl_scaffold_run)
    def _scaffold_result():
        from app.modules.test_lab_studio import scaffold_from_uploads

        try:
            data_analysis_recipe_id = (input.tl_scaffold_data_analysis_recipe_id() or "").strip()
        except Exception:
            data_analysis_recipe_id = ""
        if not data_analysis_recipe_id:
            return {"error": "Enter a data analysis recipe ID before scaffolding."}

        infos = _scaffold_file_infos()
        if not infos:
            return {"error": "Upload at least one data file before scaffolding."}

        meta_info = _scaffold_meta_info()

        try:
            join_key = (input.tl_scaffold_join_key() or "sample_id").strip()
        except Exception:
            join_key = "sample_id"

        # The ID transformation of the reconciliation above, and the uploaded file that takes its steps, if requested
        id_transformation = None
        id_file_name = None
        notes: list[str] = []      # what the form did that the user did not choose; shown under the result (D-0050)
        try:
            use_recon = bool(input.tl_scaffold_use_recon())
        except Exception:
            use_recon = False

        if use_recon:
            results = _recon_results()
            if results:
                from id_reconciliation import IDReconciliationEngine
                try:
                    threshold = float(input.tl_recon_threshold())
                except Exception:
                    threshold = 0.7
                try:
                    ref_col = input.tl_recon_ref_col()
                    target_col = input.tl_recon_target_col()
                except Exception:
                    ref_col = join_key
                    target_col = join_key
                filtered = [r for r in results if r.certainty >= threshold]
                if filtered:
                    try:
                        id_file_name = input.tl_scaffold_recon_dataset()
                    except Exception as exc:
                        id_file_name = infos[0]["name"]
                        notes.append(notice(
                            "The choice of the file that takes the ID cleaning steps could not be read, so the first uploaded "
                            f"file '{id_file_name}' was used",
                            "choose the file in the box 'Write the ID cleaning steps into the recipe of this file' and "
                            "scaffold again if it is not the right one",
                            None if isinstance(exc, SilentException) else exc))
                    engine = IDReconciliationEngine()
                    id_transformation = engine.generate_transformation(filtered, ref_col, target_col)

        # The steps reach the recipe as format 1 steps (scaffold_from_uploads); a file that cannot take them is an
        # error shown to the user, never a recipe without the steps.
        try:
            zip_bytes = scaffold_from_uploads(
                infos, data_analysis_recipe_id, join_key,
                meta_info=meta_info,
                id_transformation=id_transformation,
                id_file_name=id_file_name,
            )
        except ValueError as error:
            return {"error": str(error)}
        return {
            "zip_bytes": zip_bytes,
            "data_analysis_recipe_id": data_analysis_recipe_id,
            "n_files": len(infos),
            "with_meta": meta_info is not None,
            "id_steps_file": id_file_name,
            "n_id_steps": len(id_transformation.steps) if id_transformation is not None else 0,
            "notes": notes,
        }

    @output
    @render.ui
    def tl_scaffold_status_ui():
        if input.tl_scaffold_run() == 0:
            return ui.p(
                "Fill in the form and click Scaffold data analysis recipe.",
                class_="text-muted small mt-1",
            )
        result = _scaffold_result()
        if result is None:
            return ui.p("No result — check inputs.", class_="text-warning small mt-1")
        if "error" in result:
            return ui.p(result["error"], class_="text-warning small mt-1")
        n = result["n_files"]
        pid = result["data_analysis_recipe_id"]
        meta_note = " + metadata schema stub" if result["with_meta"] else ""
        if result["id_steps_file"] is None:
            recon_note = ""
        elif result["n_id_steps"]:
            recon_note = f" {result['n_id_steps']} ID cleaning step(s) written into the recipe of '{result['id_steps_file']}'."
        else:
            recon_note = " The ID reconciliation gave no cleaning step, so none was written."
        return ui.TagList(
            ui.p(
                f"Scaffolded '{pid}' — {n} data schema(s){meta_note}.{recon_note} "
                "Download the ZIP and open in BLUEPRINT to continue.",
                class_="text-muted small mt-1",
            ),
            *[ui.p("⚠️ " + note, class_="text-warning small mt-1") for note in result.get("notes", [])],
        )

    @render.download(filename=lambda: _scaffold_download_filename())
    async def tl_scaffold_download():
        result = _scaffold_result()
        if result is None or "error" in result:
            yield b""
            return
        yield result["zip_bytes"]

    def _scaffold_download_filename():
        result = _scaffold_result()
        if result is None or "error" in result:
            return "data_analysis_recipe_scaffold.zip"
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        pid = result.get("data_analysis_recipe_id", "scaffold")
        return f"{ts}_{pid}_data_analysis_recipe.zip"

    # ── end TL-UI-SCAFFOLD-1 ─────────────────────────────────────────────

    # ── Synthetic Data (TL-UI-SYNTH-1) ──────────────────────────────────

    @output
    @render.ui
    def tl_synth_ui():
        return ui.div(
            ui.output_ui("tl_dummy_ui"),
            ui.hr(),
            ui.h6("Older tool: one file or a list of column names (demo and stress test)"),
            ui.input_file(
                "tl_synth_file",
                "Upload reference TSV (optional — schema inferred from headers)",
                accept=[".tsv", ".csv", ".txt"],
                multiple=False,
            ),
            ui.input_text(
                "tl_synth_columns",
                "Or enter column names (comma-separated)",
                placeholder="sample_id, species, year, country",
            ),
            ui.output_ui("tl_synth_source_status_ui"),
            ui.input_numeric("tl_synth_n_rows", "Number of rows", value=50, min=10, max=5000, step=10),
            ui.input_select(
                "tl_synth_mode",
                "Mode",
                choices={"demo": "Demo (clean data)", "stress_test": "Stress test (with errors)"},
                selected="demo",
            ),
            ui.output_ui("tl_synth_error_ui"),
            ui.input_action_button(
                "tl_synth_generate", "Generate",
                class_="btn btn-primary btn-sm mt-2",
            ),
            ui.output_ui("tl_synth_status_ui"),
            ui.output_data_frame("tl_synth_preview_table"),
            ui.download_button(
                "tl_synth_download", "Download TSV",
                class_="btn btn-primary btn-sm mt-1",
            ),
            class_="p-2",
        )

    # ── Dummy data with shared ids (DUMMY-DATA-SHARED-IDS; D-1352 to D-1355) ──
    # All the logic is `test_lab.dummy` (pure, seeded). Here: the files and the choices go in, the plan and the zip come out; nothing is kept between runs.

    group_slots = 3

    def _dummy_value(name, default=None):
        try:
            return input[name]()
        except Exception:
            return default

    @output
    @render.ui
    def tl_dummy_ui():
        import secrets
        return ui.div(
            ui.h6("Dummy data from your files (the same fake ids in every file)"),
            ui.p(
                "Upload one or more files (for example three data tables and one metadata table). You choose the id column of each file: one real id gets the "
                "same fake id (ID0001, ...) in every file, so the files can still be joined. Every other column is picked at random from the distinct values of "
                "that column in your file, so the values are YOUR real values: this is not anonymisation. Headers are kept.",
                class_="text-muted small",
            ),
            ui.input_file("tl_dummy_files", "Files (tab-separated, or .csv, UTF-8)", accept=[".tsv", ".csv", ".txt"], multiple=True),
            ui.output_ui("tl_dummy_options_ui"),
            ui.row(
                ui.column(4, ui.input_text("tl_dummy_seed", "Seed (a whole number; the same files, choices and seed give the same files)",
                                           value=str(secrets.randbelow(10 ** 6)))),
                ui.column(4, ui.input_text("tl_dummy_prefix", "A fake id starts with", value="ID")),
            ),
            ui.input_file("tl_dummy_ids_from", "Optional: reuse the fake ids of an earlier run (its dummy_id_map.tsv)", accept=[".tsv", ".txt"], multiple=False),
            ui.input_checkbox("tl_dummy_keep_map", "Also give the id map (real id, fake id). It holds REAL ids: keep it with your real data, do not share it.", value=False),
            ui.output_ui("tl_dummy_plan_ui"),
            ui.input_action_button("tl_dummy_generate", "Generate dummy data", class_="btn btn-primary btn-sm mt-2"),
            ui.output_ui("tl_dummy_status_ui"),
            ui.download_button("tl_dummy_download", "Download the files (zip)", class_="btn btn-primary btn-sm mt-1"),
            class_="p-2",
        )

    @reactive.Calc
    def _dummy_read():
        """The uploaded files as text cells (no choices yet): (list of TableIn, error text)."""
        from test_lab import dummy
        files = input.tl_dummy_files()
        if not files:
            return [], None
        tables = []
        for info in files:
            sep = "," if info["name"].lower().endswith(".csv") else "\t"
            try:
                tables.append(dummy.read_table(Path(info["datapath"]), name=info["name"], separator=sep))
            except (dummy.DummyRefused, OSError) as exc:
                return [], str(exc)
        return tables, None

    @output
    @render.ui
    def tl_dummy_options_ui():
        tables, error = _dummy_read()
        if error:
            return ui.p(error, class_="text-warning small")
        cards = []
        for i, t in enumerate(tables):
            heads = {str(j): h for j, h in enumerate(t.headers) if h != ""}
            cards.append(ui.div(
                ui.strong(t.name), ui.span(f"  ({len(t.rows)} lines, {len(t.headers)} columns)", class_="text-muted small"),
                ui.input_select(f"tl_dummy_id_{i}", "Id column (optional; never guessed from its name)", choices={"": "(none: made column by column)", **heads}),
                ui.input_selectize(f"tl_dummy_inv_{i}", "Columns to invent from their type (no real value is copied)", choices=heads, multiple=True),
                ui.input_text(f"tl_dummy_lines_{i}", f"Lines to make (empty: {len(t.rows)}, as many as the file has)", value=""),
                ui.tags.details(
                    ui.tags.summary("Columns that belong together (linked)"),
                    ui.p("A linked group is picked as one unit from the real combinations of its columns.", class_="text-muted small"),
                    *[ui.input_selectize(f"tl_dummy_g_{i}_{k}", f"Group {k + 1}", choices=heads, multiple=True) for k in range(group_slots)],
                ),
                class_="border rounded p-2 mb-2",
            ))
        return ui.TagList(*cards)

    @reactive.Calc
    def _dummy_tables():
        """The tables with the user's choices: (list of TableIn, error text)."""
        import dataclasses
        tables, error = _dummy_read()
        if error:
            return [], error
        out = []
        for i, t in enumerate(tables):
            def header_of(v, t=t):
                return t.headers[int(v)]
            idv = _dummy_value(f"tl_dummy_id_{i}", "")
            inv = tuple(header_of(v) for v in (_dummy_value(f"tl_dummy_inv_{i}", ()) or ()))
            groups = tuple(g for g in (tuple(header_of(v) for v in (_dummy_value(f"tl_dummy_g_{i}_{k}", ()) or ())) for k in range(group_slots)) if g)
            raw = (_dummy_value(f"tl_dummy_lines_{i}", "") or "").strip()
            if raw and not raw.isdigit():
                return [], f"{t.name}: the number of lines must be a whole number, zero or more (or empty)."
            out.append(dataclasses.replace(t, id_column=header_of(idv) if idv != "" else None, invented=inv, groups=groups, lines=int(raw) if raw else None))
        return out, None

    @reactive.Calc
    def _dummy_plan():
        from test_lab import dummy
        tables, error = _dummy_tables()
        if error or not tables:
            return None, error
        try:
            return dummy.plan(tables), None
        except dummy.DummyRefused as exc:
            return None, str(exc)

    @output
    @render.ui
    def tl_dummy_plan_ui():
        p, error = _dummy_plan()
        if error:
            return ui.p(error, class_="text-warning small mt-1")
        if p is None:
            return ui.p("Upload the files to see what each column will become.", class_="text-muted small mt-1")
        rows = [ui.tags.tr(*[ui.tags.td(x) for x in (c.file, c.column, c.kind.upper() if c.kind in ("real", "real (linked)") else c.kind, str(c.distinct), c.note)])
                for c in p.columns]
        real = p.real_columns()
        return ui.div(
            ui.h6("What will happen to each column"),
            ui.tags.table(
                ui.tags.thead(ui.tags.tr(*[ui.tags.th(x) for x in ("File", "Column", "Becomes", "Distinct", "How")])),
                ui.tags.tbody(*rows),
                class_="table table-sm small",
            ),
            ui.p(
                f"{len(real)} column(s) will hold REAL values of your files, copied as they are. This tool does not anonymise.",
                class_="fw-bold small",
            ) if real else ui.p("No column will hold a real value.", class_="small"),
            *[ui.p("New ids: " + note, class_="small mb-1") for note in p.notes],
            *[ui.p("Warning: " + w, class_="text-warning small mb-1") for w in p.warnings],
        )

    @reactive.Calc
    @reactive.event(input.tl_dummy_generate)
    def _dummy_result():
        from test_lab import dummy
        tables, error = _dummy_tables()
        if error or not tables:
            return {"error": error or "Upload the files first."}
        seed_text = (input.tl_dummy_seed() or "").strip()
        if not seed_text.lstrip("-").isdigit():
            return {"error": "The seed must be a whole number."}
        try:
            known, ids_from = None, None
            ids_file = input.tl_dummy_ids_from()
            if ids_file:
                known, sha = dummy.read_id_map(Path(ids_file[0]["datapath"]))
                ids_from = {"name": ids_file[0]["name"], "sha256": sha}
            result = dummy.make_dummy(tables, int(seed_text), id_prefix=(input.tl_dummy_prefix() or dummy.DEFAULT_PREFIX), id_map=known)
            files = dummy.output_files(result, tables, keep_id_map=bool(input.tl_dummy_keep_map()), ids_from=ids_from)
        except (dummy.DummyRefused, OSError) as exc:
            return {"error": str(exc)}
        return {"files": files, "zip": dummy.zip_bytes(files), "seed": int(seed_text), "result": result}

    @output
    @render.ui
    def tl_dummy_status_ui():
        if input.tl_dummy_generate() == 0:
            return ui.p("Choose the id columns, then click Generate.", class_="text-muted small mt-1")
        r = _dummy_result()
        if "error" in r:
            return ui.p(r["error"], class_="text-warning small mt-1")
        lines = [f"{t.name}: {len(t.rows)} lines" for t in r["result"].tables]
        return ui.div(
            ui.p(f"Made with seed {r['seed']}: " + "; ".join(lines) + ". The record file (dummy_data.yaml) is in the zip.", class_="text-muted small mt-1"),
            ui.p("The id map is in the zip and holds REAL ids: do not share it.", class_="text-warning small") if "dummy_id_map.tsv" in r["files"] else ui.div(),
            *[ui.p("New ids: " + note, class_="small mb-1") for note in r["result"].plan.notes],
            *[ui.p("Warning: " + w, class_="text-warning small mb-1") for w in r["result"].plan.warnings],
        )

    @render.download(filename=lambda: _dummy_download_filename())
    async def tl_dummy_download():
        r = _dummy_result()
        if "error" in r:
            yield b""
            return
        yield r["zip"]

    def _dummy_download_filename():
        r = _dummy_result()
        if "error" in r:
            return "dummy_data.zip"
        return f"dummy_data_seed{r['seed']}.zip"

    # ── end DUMMY-DATA-SHARED-IDS ────────────────────────────────────────

    @reactive.Calc
    def _synth_file_info():
        f = input.tl_synth_file()
        if not f:
            return None
        return f[0]

    @output
    @render.ui
    def tl_synth_source_status_ui():
        info = _synth_file_info()
        if info is not None:
            return ui.p(
                f"Source: {info['name']} (column names input ignored)",
                class_="text-muted small",
            )
        return ui.div()

    @output
    @render.ui
    def tl_synth_error_ui():
        if input.tl_synth_mode() != "stress_test":
            return ui.div()
        return ui.div(
            ui.input_slider(
                "tl_synth_missing_rate", "Missing values rate",
                min=0.0, max=0.5, value=0.05, step=0.01,
            ),
            ui.input_slider(
                "tl_synth_dup_rate", "Duplicate ID rate",
                min=0.0, max=0.3, value=0.05, step=0.01,
            ),
            class_="mt-1",
        )

    @reactive.Calc
    @reactive.event(input.tl_synth_generate)
    def _synth_result():
        from test_lab.aqua_synthesizer import AquaSynthesizer
        info = _synth_file_info()
        if info is not None:
            source = Path(info["datapath"])
        else:
            try:
                cols_text = input.tl_synth_columns()
            except Exception:
                return None
            cols = [c.strip() for c in (cols_text or "").split(",") if c.strip()]
            if not cols:
                return None
            source = cols

        n_rows = int(input.tl_synth_n_rows() or 50)
        mode = input.tl_synth_mode() or "demo"

        synth = AquaSynthesizer()
        config = synth.propose_config(source, n_rows=n_rows, mode=mode)

        if mode == "stress_test":
            try:
                config["error_injection"]["missing_values"]["rate"] = float(input.tl_synth_missing_rate())
                config["error_injection"]["duplicate_ids"]["rate"] = float(input.tl_synth_dup_rate())
            except Exception:
                pass

        return synth.generate(config)

    @output
    @render.ui
    def tl_synth_status_ui():
        if input.tl_synth_generate() == 0:
            return ui.p("Configure and click Generate.", class_="text-muted small mt-1")
        df = _synth_result()
        if df is None:
            return ui.p(
                "Enter column names or upload a file, then click Generate.",
                class_="text-warning small mt-1",
            )
        return ui.p(
            f"Generated {df.height} rows x {df.width} columns (preview: first 10 rows).",
            class_="text-muted small mt-1",
        )

    @output
    @render.data_frame
    def tl_synth_preview_table():
        if input.tl_synth_generate() == 0:
            return None
        df = _synth_result()
        if df is None:
            return None
        return render.DataGrid(df.head(10).to_pandas(), width="100%")

    @render.download(filename=lambda: _synth_download_filename())
    async def tl_synth_download():
        df = _synth_result()
        if df is None:
            yield b""
            return
        buf = io.BytesIO()
        df.write_csv(buf, separator="\t")
        yield buf.getvalue()

    def _synth_download_filename():
        from datetime import datetime
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"synthetic_{ts}.tsv"

    # ── end TL-UI-SYNTH-1 ────────────────────────────────────────────────

    # ── Anonymisation (TL-UI-ANON-1) ─────────────────────────────────────

    @output
    @render.ui
    def tl_anon_ui():
        return ui.div(
            ui.input_file(
                "tl_anon_file",
                "Upload TSV/CSV to anonymise",
                accept=[".tsv", ".csv", ".txt"],
                multiple=False,
            ),
            ui.output_ui("tl_anon_columns_ui"),
            ui.input_select(
                "tl_anon_pattern",
                "Anonymisation pattern",
                choices={
                    "sequential": "Sequential (ANON_0001)",
                    "hash": "Hash (ANON_A3F2B9C1)",
                    "custom": "Custom format string",
                },
                selected="sequential",
            ),
            ui.output_ui("tl_anon_prefix_ui"),
            ui.output_ui("tl_anon_custom_ui"),
            ui.input_action_button(
                "tl_anon_run", "Anonymise",
                class_="btn btn-primary btn-sm mt-2",
            ),
            ui.output_ui("tl_anon_status_ui"),
            ui.output_data_frame("tl_anon_preview_table"),
            ui.download_button(
                "tl_anon_download",
                "Download ZIP (anonymised + mapping + config)",
                class_="btn btn-primary btn-sm mt-1",
            ),
            class_="p-2",
        )

    @reactive.Calc
    def _anon_file_info():
        f = input.tl_anon_file()
        if not f:
            return None
        return f[0]

    @reactive.Calc
    def _anon_columns():
        info = _anon_file_info()
        if info is None:
            return []
        try:
            sep = "\t" if Path(info["name"]).suffix.lower() == ".tsv" else ","
            return pl.read_csv(info["datapath"], separator=sep, n_rows=0).columns
        except Exception:
            return []

    @output
    @render.ui
    def tl_anon_columns_ui():
        info = _anon_file_info()
        if info is None:
            return ui.p("Upload a file to configure columns.", class_="text-muted small")
        cols = _anon_columns()
        if not cols:
            return ui.p("Could not read columns.", class_="text-muted small")
        return ui.div(
            ui.input_select(
                "tl_anon_id_column",
                "ID column to anonymise",
                choices=cols,
                selected=cols[0],
            ),
            ui.input_checkbox_group(
                "tl_anon_personal_cols",
                "Personal columns to strip (moved to mapping TSV)",
                choices=cols,
                selected=[],
            ),
        )

    @output
    @render.ui
    def tl_anon_prefix_ui():
        if input.tl_anon_pattern() == "custom":
            return ui.div()
        return ui.input_text(
            "tl_anon_prefix", "Prefix", value="ANON",
            placeholder="e.g. SUBJ",
        )

    @output
    @render.ui
    def tl_anon_custom_ui():
        if input.tl_anon_pattern() != "custom":
            return ui.div()
        return ui.input_text(
            "tl_anon_custom_fmt", "Custom format string",
            value="SUBJ_{:05d}",
            placeholder="e.g. SUBJ_{:05d} or P{i:03d}",
        )

    @reactive.Calc
    @reactive.event(input.tl_anon_run)
    def _anon_result():
        from test_lab.anonymiser import Anonymiser
        info = _anon_file_info()
        if info is None:
            return None
        try:
            id_col = input.tl_anon_id_column()
        except Exception:
            return None
        try:
            personal = list(input.tl_anon_personal_cols() or [])
        except Exception:
            personal = []

        pattern = input.tl_anon_pattern() or "sequential"
        if pattern == "custom":
            try:
                pattern = input.tl_anon_custom_fmt() or "SUBJ_{:05d}"
            except Exception:
                pattern = "SUBJ_{:05d}"
        try:
            prefix = input.tl_anon_prefix() or "ANON"
        except Exception:
            prefix = "ANON"

        anon = Anonymiser()
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            anon_df, mapping_df = anon.anonymise(
                info["datapath"],
                id_column=id_col,
                personal_columns=personal,
                pattern=pattern,
                prefix=prefix,
                out_dir=tmp_path,
            )
            # Collect all written files into a zip in-memory
            import zipfile
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for f in sorted(tmp_path.iterdir()):
                    zf.write(f, f.name)
            return {
                "anon_df": anon_df,
                "mapping_df": mapping_df,
                "zip_bytes": buf.getvalue(),
                "stem": Path(info["name"]).stem,
            }

    @output
    @render.ui
    def tl_anon_status_ui():
        if input.tl_anon_run() == 0:
            return ui.p("Upload a file and click Anonymise.", class_="text-muted small mt-1")
        result = _anon_result()
        if result is None:
            return ui.p("Upload a file first.", class_="text-warning small mt-1")
        df = result["anon_df"]
        mapping = result["mapping_df"]
        return ui.p(
            f"Anonymised {df.height} rows x {df.width} columns. "
            f"Mapping: {mapping.height} unique IDs (preview: anonymised data, first 10 rows).",
            class_="text-muted small mt-1",
        )

    @output
    @render.data_frame
    def tl_anon_preview_table():
        if input.tl_anon_run() == 0:
            return None
        result = _anon_result()
        if result is None:
            return None
        return render.DataGrid(result["anon_df"].head(10).to_pandas(), width="100%")

    @render.download(filename=lambda: _anon_download_filename())
    async def tl_anon_download():
        result = _anon_result()
        if result is None:
            yield b""
            return
        yield result["zip_bytes"]

    def _anon_download_filename():
        result = _anon_result()
        if result is None:
            return "anonymised.zip"
        return f"{result['stem']}_anonymised.zip"

    # ── end TL-UI-ANON-1 ─────────────────────────────────────────────────

    # ── File Reformatting (TL-UI-REFORMAT-1) ─────────────────────────────

    @output
    @render.ui
    def tl_reformat_ui():
        return ui.div(
            ui.input_file(
                "tl_reformat_file",
                "Upload file (XLSX, XLS, CSV, TSV)",
                accept=[".xlsx", ".xls", ".xlsm", ".csv", ".tsv", ".txt"],
                multiple=False,
            ),
            ui.output_ui("tl_reformat_sheet_ui"),
            ui.input_select(
                "tl_reformat_delimiter",
                "CSV delimiter (ignored for XLSX)",
                choices={"comma": "Comma (,)", "semicolon": "Semicolon (;)",
                         "tab": "Tab", "pipe": "Pipe (|)"},
                selected="comma",
            ),
            ui.download_button(
                "tl_reformat_download",
                "Convert & Download TSV",
                class_="btn btn-primary btn-sm mt-2",
            ),
            ui.output_ui("tl_reformat_status_ui"),
            class_="p-2",
        )

    @reactive.Calc
    def _reformat_file_info():
        f = input.tl_reformat_file()
        if not f:
            return None
        return f[0]

    @reactive.Calc
    def _reformat_is_xlsx():
        info = _reformat_file_info()
        if info is None:
            return False
        return Path(info["name"]).suffix.lower() in {".xlsx", ".xls", ".xlsm"}

    @reactive.Calc
    def _reformat_sheet_names():
        """Read sheet names from an uploaded XLSX without converting."""
        if not _reformat_is_xlsx():
            return []
        info = _reformat_file_info()
        try:
            import polars as pl
            sheets = pl.read_excel(info["datapath"], sheet_id=0)
            return list(sheets.keys())
        except Exception:
            return []

    @output
    @render.ui
    def tl_reformat_sheet_ui():
        if not _reformat_is_xlsx():
            return ui.div()
        sheets = _reformat_sheet_names()
        if not sheets:
            return ui.p("Could not read sheets.", class_="text-muted small")
        return ui.input_checkbox_group(
            "tl_reformat_sheets",
            "Sheets to extract (default: all)",
            choices=sheets,
            selected=sheets,
        )

    @output
    @render.ui
    def tl_reformat_status_ui():
        info = _reformat_file_info()
        if info is None:
            return ui.p("Upload a file to begin.", class_="text-muted small mt-1")
        if _reformat_is_xlsx():
            sheets = _reformat_sheet_names()
            return ui.p(
                f"XLSX detected — {len(sheets)} sheet(s): {', '.join(sheets)}",
                class_="text-muted small mt-1",
            )
        return ui.p(
            f"File ready: {info['name']}",
            class_="text-muted small mt-1",
        )

    @render.download(filename=lambda: _reformat_download_filename())
    async def tl_reformat_download():
        from test_lab.reformatter import DataReformatter
        info = _reformat_file_info()
        if info is None:
            yield b""
            return
        reformatter = DataReformatter()
        src = Path(info["datapath"])
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            if _reformat_is_xlsx():
                chosen = list(input.tl_reformat_sheets()) or None
                sheets = reformatter.convert_xlsx(src, out_dir=tmp_path, sheet_names=chosen)
                # Zip multiple TSVs into one archive
                import zipfile
                buf = io.BytesIO()
                with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                    for tsv_file in sorted(tmp_path.glob("*.tsv")):
                        zf.write(tsv_file, tsv_file.name)
                yield buf.getvalue()
            else:
                delim_map = {"comma": ",", "semicolon": ";", "tab": "\t", "pipe": "|"}
                delim = delim_map.get(input.tl_reformat_delimiter(), ",")
                df = reformatter.convert_csv(src, delimiter=delim, out_dir=tmp_path)
                out_file = tmp_path / f"{src.stem}.tsv"
                yield out_file.read_bytes()

    def _reformat_download_filename():
        info = _reformat_file_info()
        if info is None:
            return "converted.tsv"
        stem = Path(info["name"]).stem
        return f"{stem}_converted.zip" if _reformat_is_xlsx() else f"{stem}.tsv"

    # ── end TL-UI-REFORMAT-1 ─────────────────────────────────────────────

    @output
    @render.ui
    def test_lab_workspace_ui():
        return ui.div()
