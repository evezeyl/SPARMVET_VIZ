# engine: python-polars (reads uploaded files with Polars for the TEST_LAB tools)
# @deps
# provides: function:define_server (test_lab_handlers)
# consumes: libs/utils/src/utils/error_notice.py (notice — VERIF-FIX-2), shiny, libs/test_lab/src/test_lab/dummy.py, libs/test_lab/src/test_lab/anonymiser.py, libs/utils/src/utils/read_note.py (SeparatorMisread), libs/utils/src/utils/zip_write.py (ZipWriter)
# consumed_by: app/src/server.py
# doc: .claude/rules/rules_test_lab.md §6, .claude/design/spaces/TEST_LAB.md
# @end_deps
"""
TEST_LAB Shiny reactive wiring (test_lab_handlers.py).

Owns all @render.* and @reactive.* for the TEST_LAB workspace.
Two-Category Law (ADR-045): no pure-logic code here — all data operations
live in libs/test_lab/ and are called from render functions below.

Individual tool panel handlers are added by:
  TL-UI-ANON-1, DUMMY-DATA-SHARED-IDS (dummy data).
"""

import io
import logging
import shutil
import tempfile
from pathlib import Path
from typing import Optional

import polars as pl
from shiny import render, reactive, ui
from shiny import Inputs, Outputs, Session
from shiny.types import SilentException

from app.shared.file_check import size_refusal
from app.testlab import choices, first_lines, outdated, words
from utils.error_notice import notice
from utils.read_note import SeparatorMisread
from utils.zip_write import ZipWriter

_log = logging.getLogger(__name__)


def define_server(
    input: Inputs,
    output: Outputs,
    session: Session,
    *,
    dev_studio,
    bootloader,
) -> None:
    """Register all @render.* and @reactive.* for the TEST_LAB workspace."""

    # ── Dummy data with shared ids (DUMMY-DATA-SHARED-IDS; D-1352 to D-1355) ──
    # All the logic is `test_lab.dummy` (pure, seeded). Here: the files and the choices go in, the plan and the zip come out; nothing is kept between runs.

    group_slots = choices.GROUP_SLOTS
    absent = object()      # "the control has not reached the app", which is not the same as a control that holds nothing (an empty list, an empty box)

    def _closed_download(label, why):
        return ui.div(ui.tags.button(label, type="button", class_="btn btn-default spv-tl-btn spv-tl-primary", disabled=True), ui.p(why, class_="text-muted small mt-1"), class_="mt-1 spv-tl-closed-download")

    def _control_value(name, default=None):
        try:
            return input[name]()
        except Exception:
            return default

    @output(suspend_when_hidden=False)      # the form of a tool is a click in the menu away, kept by the page: drawn in advance, so it is there while a recipe opens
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
            ui.p(words.CLOSES_ON_CHANGE, class_="text-muted small mt-1"),
            ui.output_ui("tl_dummy_status_ui"),
            ui.output_ui("tl_dummy_download_ui"),
            class_="p-2",
        )

    def _not_utf8(info):
        """The line for a file that these tools cannot read, else None: a file that is too large (asked first, nothing is read), or a text file that is not
        UTF-8 (they read UTF-8 only and have no box for the encoding)."""
        if (too_large := size_refusal(info["datapath"], info["name"])) is not None:
            return too_large
        if Path(info["name"]).suffix.lower() not in (".csv", ".tsv", ".txt"):
            return None
        try:
            Path(info["datapath"]).read_bytes().decode("utf-8")
        except UnicodeDecodeError:
            return words.NOT_UTF8.format(file=info["name"])
        except OSError:
            return None      # the reader itself says why
        return None

    def _anon_why(info) -> Optional[str]:
        """Why the columns of the Anonymise file cannot be taken, in the reader's words (a wrong separator, an empty file), else None."""
        from test_lab.anonymiser import column_names
        from test_lab.reading import ReadRefused
        if (other := _not_utf8(info)) is not None:
            return other
        try:
            column_names(info["datapath"], info["name"])
        except ReadRefused as exc:
            return exc.message
        except SeparatorMisread as exc:
            return str(exc)
        except Exception:
            return None
        return None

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
            if (other := _not_utf8(info)) is not None:
                return [], other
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
        u = choices.upload_token(input.tl_dummy_files())      # every control of a file is named for this upload
        for i, t in enumerate(tables):
            heads = {str(j): h for j, h in enumerate(t.headers) if h != ""}
            cards.append(ui.div(
                ui.strong(t.name), ui.span(f"  ({len(t.rows)} lines, {len(t.headers)} columns)", class_="text-muted small"),
                first_lines.box(t.name, t.headers, t.rows, encoding=words.encoding_label("utf-8"), separator=words.SEPARATOR_NAMES[t.separator]),
                ui.input_select(f"tl_dummy_id_{u}_{i}", "Id column (optional; never guessed from its name)", choices={"": "(none: made column by column)", **heads}),
                ui.input_selectize(f"tl_dummy_inv_{u}_{i}", "Columns to invent from their type (no real value is copied)", choices=heads, multiple=True),
                ui.input_text(f"tl_dummy_lines_{u}_{i}", f"Lines to make (empty: {len(t.rows)}, as many as the file has)", value=""),
                ui.tags.details(
                    ui.tags.summary("Columns that belong together (linked)"),
                    ui.p("A linked group is picked as one unit from the real combinations of its columns.", class_="text-muted small"),
                    *[ui.input_selectize(f"tl_dummy_g_{u}_{i}_{k}", f"Group {k + 1}", choices=heads, multiple=True) for k in range(group_slots)],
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
        u = choices.upload_token(input.tl_dummy_files())
        for i, t in enumerate(tables):
            def header_of(v, t=t):
                return t.headers[int(v)]
            idv = _control_value(f"tl_dummy_id_{u}_{i}", "")
            inv = tuple(header_of(v) for v in (_control_value(f"tl_dummy_inv_{u}_{i}", ()) or ()))
            groups = tuple(g for g in (tuple(header_of(v) for v in (_control_value(f"tl_dummy_g_{u}_{i}_{k}", ()) or ())) for k in range(group_slots)) if g)
            raw = (_control_value(f"tl_dummy_lines_{u}_{i}", "") or "").strip()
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
            return dummy.plan(tables, seed=dummy.parse_seed(input.tl_dummy_seed())), None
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
            *[ui.p(note, class_="small mb-1") for note in p.written_as],
            *[ui.p("New ids: " + note, class_="small mb-1") for note in p.notes],
            *[ui.p("Warning: " + w, class_="text-warning small mb-1") for w in p.warnings],
        )

    # ── Is the download still made from what is on the screen? (item 469) ─────
    # The one comparison is `app/testlab/outdated.py`. A run that was once found changed stays closed until the next run, also when the setting is put back.
    _changed_run = {"dummy": reactive.Value(0), "anonymise": reactive.Value(0)}      # the number of the run that a change closed

    def _settings(tool):
        return outdated.snapshot(tool, _control_value)

    def _is_outdated(tool, button, result):
        run = input[button]()
        if run == 0:
            return False
        differs = result()["made_from"] != _settings(tool)      # also before the effect below has run: a download request that arrives now is refused
        return _changed_run[tool].get() == run or differs

    def _not_drawn(tool, button, result):
        """The line of a run that was asked before the controls of the file on the screen had reached the app (nothing was made); None for any other run, and when another file is on the screen now."""
        if input[button]() == 0:
            return None
        r = result()
        current = choices.upload_token(input[outdated.SETTINGS[tool][0]]())
        return r["error"] if r.get("not_drawn") and r["not_drawn"] == current else None

    def _dummy_outdated():
        return _is_outdated("dummy", "tl_dummy_generate", _dummy_result)

    def _anon_outdated():
        return _is_outdated("anonymise", "tl_anon_run", _anon_result)

    def _close_on_change(tool, button, result):
        @reactive.Effect
        def _():
            run = input[button]()
            if run and result()["made_from"] != _settings(tool):
                with reactive.isolate():
                    known = _changed_run[tool].get()
                if known != run:
                    _changed_run[tool].set(run)

    @reactive.Calc
    @reactive.event(input.tl_dummy_generate)
    def _dummy_result():
        made_from = _settings("dummy")
        return {**_dummy_make(), "made_from": made_from}

    def _dummy_make():
        from test_lab import dummy
        tables, error = _dummy_tables()
        if error or not tables:
            return {"error": error or "Upload the files first."}
        u = choices.upload_token(input.tl_dummy_files())
        controls = [f"tl_dummy_{kind}_{u}_{i}" for i in range(len(tables)) for kind in ("id", "inv", "lines")]
        controls += [f"tl_dummy_g_{u}_{i}_{k}" for i in range(len(tables)) for k in range(group_slots)]
        if any(_control_value(name, absent) is absent for name in controls):      # one that is missing would be taken as "none chosen": real values would be copied
            return {"error": words.CHOICES_NOT_SHOWN_DUMMY, "not_drawn": u}
        seed = dummy.parse_seed(input.tl_dummy_seed())
        if seed is None:
            return {"error": "The seed must be a whole number."}
        try:
            known, ids_from = None, None
            ids_file = input.tl_dummy_ids_from()
            if ids_file:
                if (too_large := size_refusal(ids_file[0]["datapath"], ids_file[0]["name"])) is not None:
                    return {"error": too_large}
                known, sha = dummy.read_id_map(Path(ids_file[0]["datapath"]))
                ids_from = {"name": ids_file[0]["name"], "sha256": sha}
            prefix, prefix_empty = choices.used_value(input.tl_dummy_prefix(), dummy.DEFAULT_PREFIX)
            result = dummy.make_dummy(tables, seed, id_prefix=prefix, id_map=known)
            files = dummy.output_files(result, tables, keep_id_map=bool(input.tl_dummy_keep_map()), ids_from=ids_from)
        except (dummy.DummyRefused, OSError) as exc:
            return {"error": str(exc)}
        except Exception as exc:
            _log.exception("dummy data: the files could not be made")
            return {"error": notice("The dummy files were not made", "check your files and choices, then click Generate dummy data again", exc)}
        return {"files": files, "zip": dummy.zip_bytes(files), "seed": seed, "result": result,
                "defaults": [words.used_default("A fake id starts with", prefix)] if prefix_empty else []}

    @output
    @render.ui
    def tl_dummy_status_ui():
        if input.tl_dummy_generate() == 0:
            return ui.p("Choose the id columns, then click Generate.", class_="text-muted small mt-1")
        if (line := _not_drawn("dummy", "tl_dummy_generate", _dummy_result)) is not None:
            return ui.p(line, class_="text-warning small mt-1")
        if _dummy_outdated():
            return ui.div()      # one line only, at the closed download
        r = _dummy_result()
        if "error" in r:
            return ui.p(r["error"], class_="text-warning small mt-1")
        from test_lab import dummy

        lines = [f"{t.name}: {len(t.rows)} lines" for t in r["result"].tables]
        return ui.div(
            ui.p(f"Made with seed {r['seed']}: " + "; ".join(lines) + ". The record file (dummy_data.yaml) is in the zip.", class_="text-muted small mt-1"),
            ui.p(dummy.REAL_IDS_ELSEWHERE, class_="text-muted small mb-1"),
            ui.p("The id map is in the zip and holds REAL ids: do not share it.", class_="text-warning small") if "dummy_id_map.tsv" in r["files"] else ui.div(),
            *[ui.p(note, class_="small mb-1") for note in r["defaults"]],
            *[ui.p(note, class_="small mb-1") for note in r["result"].plan.written_as],
            *[ui.p("New ids: " + note, class_="small mb-1") for note in r["result"].plan.notes],
            *[ui.p("Warning: " + w, class_="text-warning small mb-1") for w in r["result"].plan.warnings],
        )

    @output
    @render.ui
    def tl_dummy_download_ui():
        """The download is open only when Generate gave files; until then it is shown closed, with the reason (D-1799)."""
        if input.tl_dummy_generate() == 0:
            return _closed_download(words.DOWNLOAD_DUMMY, words.DOWNLOAD_CLOSED_DUMMY)
        if _not_drawn("dummy", "tl_dummy_generate", _dummy_result) is not None:
            return _closed_download(words.DOWNLOAD_DUMMY, words.DOWNLOAD_CLOSED_FAILED)
        if _dummy_outdated():
            return _closed_download(words.DOWNLOAD_DUMMY, words.CHANGED_RUN_AGAIN)
        if "error" in _dummy_result():
            return _closed_download(words.DOWNLOAD_DUMMY, words.DOWNLOAD_CLOSED_FAILED)
        return ui.div(ui.download_button("tl_dummy_download", words.DOWNLOAD_DUMMY, class_="spv-tl-btn spv-tl-primary"), class_="mt-1")

    @render.download(filename=lambda: f"dummy_data_seed{_dummy_result()['seed']}.zip")
    def tl_dummy_download():
        _refuse_outdated(_dummy_outdated())
        return iter([_dummy_result()["zip"]])      # the button is there only when this exists; never an empty file

    # ── end DUMMY-DATA-SHARED-IDS ────────────────────────────────────────

    # ── Anonymisation (TL-UI-ANON-1) ─────────────────────────────────────

    @output(suspend_when_hidden=False)      # the form of a tool is a click in the menu away, kept by the page: drawn in advance, so it is there while a recipe opens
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
            # shown and hidden by the page, never drawn again: what was typed stays when the pattern changes
            ui.panel_conditional(
                "input.tl_anon_pattern !== 'custom'",
                ui.input_text("tl_anon_prefix", "Prefix", value=choices.ANON_PREFIX, placeholder="e.g. SUBJ"),
            ),
            ui.panel_conditional(
                "input.tl_anon_pattern === 'custom'",
                ui.input_text("tl_anon_custom_fmt", "Custom format string", value=choices.ANON_FORMAT, placeholder="e.g. SUBJ_{:05d} or P{i:03d}"),
            ),
            ui.input_action_button(
                "tl_anon_run", "Anonymise",
                class_="btn btn-primary btn-sm mt-2",
            ),
            ui.p(words.ANON_NOTE_BEFORE, class_="text-muted small mt-1"),
            ui.p(words.CLOSES_ON_CHANGE, class_="text-muted small mt-1"),
            ui.output_ui("tl_anon_status_ui"),
            ui.output_data_frame("tl_anon_preview_table"),
            ui.output_ui("tl_anon_download_ui"),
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
        if size_refusal(info["datapath"], info["name"]) is not None:
            return []      # said by `_not_utf8`; nothing is read
        from test_lab.anonymiser import column_names
        try:
            return column_names(info["datapath"], info["name"])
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
            return ui.p(_anon_why(info) or "Could not read columns.", class_="text-muted small")
        from test_lab.anonymiser import separator_of
        u = choices.upload_token(input.tl_anon_file())      # the two controls are named for this upload
        return ui.div(
            first_lines.from_file(info["datapath"], info["name"], "utf-8", separator_of(info["name"])),
            ui.input_select(
                f"tl_anon_id_column_{u}",
                "ID column to anonymise",
                choices=cols,
                selected=cols[0],
            ),
            ui.input_checkbox_group(
                f"tl_anon_personal_cols_{u}",
                "Personal columns to strip (moved to mapping TSV)",
                choices=cols,
                selected=[],
            ),
        )

    def _refuse_outdated(outdated):
        """A request that reaches the server after a change (a slow click) gets no file.

        WHY the download functions below return their bytes and are not generators: a generator runs after the answer "200, here is the file" is sent, so a refusal
        there saves an empty file. Raised before the function returns, it is an error answer and the browser saves nothing."""
        if outdated:
            raise RuntimeError(words.CHANGED_RUN_AGAIN)

    @reactive.Calc
    @reactive.event(input.tl_anon_run)
    def _anon_result():
        made_from = _settings("anonymise")
        made = _anon_make()
        return {**(made if made is not None else {"nothing": True}), "made_from": made_from}

    def _anon_make():
        from test_lab.anonymiser import Anonymiser
        info = _anon_file_info()
        if info is None:
            return None
        if not _anon_columns():
            why = _anon_why(info)
            return {"error": f"Nothing was anonymised: {why}" if why and why != _not_utf8(info) else why or words.ANON_COLUMNS_UNREAD}
        u = choices.upload_token(input.tl_anon_file())
        id_col = _control_value(f"tl_anon_id_column_{u}")
        ticked = _control_value(f"tl_anon_personal_cols_{u}", absent)
        if id_col is None or ticked is absent:      # without either control nothing is made (a file would look safe with its personal columns in it); no tick is a choice
            return {"error": words.CHOICES_NOT_SHOWN_ANON, "not_drawn": u}
        try:
            personal = list(ticked or [])
        except Exception:
            return {"error": words.ANON_PERSONAL_UNREAD}    # never go on without them: the file would look safe with them in it

        pattern = input.tl_anon_pattern() or "sequential"
        defaults = []
        if pattern == "custom":
            try:
                typed_format = input.tl_anon_custom_fmt()
            except Exception:
                typed_format = None
            pattern, empty = choices.used_value(typed_format, choices.ANON_FORMAT)
            if empty:
                defaults.append(words.used_default("Format of the new ids", pattern))
        try:
            typed_prefix = input.tl_anon_prefix()
        except Exception:
            typed_prefix = None
        prefix, empty = choices.used_value(typed_prefix, choices.ANON_PREFIX)
        if empty and input.tl_anon_pattern() != "custom":
            defaults.append(words.used_default("A new id starts with", prefix))

        try:
            anon = Anonymiser()
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                # the run reads a copy with a neutral name, so that neither the user's file name nor the server's upload name goes into the files
                source = tmp_path / "in" / f"{words.ANON_DATA_NAME}{Path(info['name']).suffix.lower()}"
                source.parent.mkdir()
                shutil.copyfile(info["datapath"], source)
                out_dir = tmp_path / "out"
                out_dir.mkdir()
                anon_df, mapping_df = anon.anonymise(
                    source,
                    id_column=id_col,
                    personal_columns=personal,
                    pattern=pattern,
                    prefix=prefix,
                    out_dir=out_dir,
                    shown_as=info["name"],                  # messages name the user's file, never the copy
                )
                from test_lab.anonymiser import separate_outputs
                separate_outputs(out_dir)                       # two folders and a readme.md (item 347 (4))
                import zipfile
                buf = io.BytesIO()
                with ZipWriter(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                    for f in sorted(out_dir.rglob("*")):
                        if f.is_file():
                            zf.write(f, f.relative_to(out_dir).as_posix())
                return {
                    "anon_df": anon_df,
                    "mapping_df": mapping_df,
                    "zip_bytes": buf.getvalue(),
                    "stem": Path(info["name"]).stem,
                    "name": info["name"],
                    "defaults": defaults,
                }
        except Exception as exc:
            _log.exception("anonymise: the files could not be made")
            return {"error": notice("Nothing was anonymised", "check your file and the choices, then click Anonymise again", exc)}

    @output
    @render.ui
    def tl_anon_status_ui():
        if input.tl_anon_run() == 0:
            return ui.p("Upload a file and click Anonymise.", class_="text-muted small mt-1")
        if (line := _not_drawn("anonymise", "tl_anon_run", _anon_result)) is not None:
            return ui.p(line, class_="text-warning small mt-1")
        if _anon_outdated():
            return ui.div()      # one line only, at the closed download
        result = _anon_result()
        if "nothing" in result:
            return ui.p("Upload a file first.", class_="text-warning small mt-1")
        if "error" in result:
            return ui.p(result["error"], class_="text-danger small mt-1")
        df = result["anon_df"]
        mapping = result["mapping_df"]
        return ui.p(
            f"Anonymised {df.height} rows x {df.width} columns. "
            f"Mapping: {mapping.height} unique IDs (preview: anonymised data, first 10 rows). "
            + words.ANON_FILE_NAMES.format(name=result["name"], stem=words.ANON_DATA_NAME) + " " + words.ANON_NOTE_AFTER
            + "".join(" " + line for line in result["defaults"]),
            class_="text-muted small mt-1",
        )

    @output
    @render.data_frame
    def tl_anon_preview_table():
        if input.tl_anon_run() == 0:
            return None
        if _anon_outdated():
            return None
        result = _anon_result()
        if "nothing" in result or "error" in result:
            return None
        return render.DataGrid(result["anon_df"].head(10).to_pandas(), width="100%")

    @output
    @render.ui
    def tl_anon_download_ui():
        """The download is open only when Anonymise gave files; until then it is shown closed, with the reason (D-1799)."""
        if input.tl_anon_run() == 0:
            return _closed_download(words.DOWNLOAD_ANON, words.DOWNLOAD_CLOSED_ANON)
        if _not_drawn("anonymise", "tl_anon_run", _anon_result) is not None:
            return _closed_download(words.DOWNLOAD_ANON, words.DOWNLOAD_CLOSED_FAILED)
        if _anon_outdated():
            return _closed_download(words.DOWNLOAD_ANON, words.CHANGED_RUN_AGAIN)
        result = _anon_result()
        if "nothing" in result or "error" in result:
            return _closed_download(words.DOWNLOAD_ANON, words.DOWNLOAD_CLOSED_FAILED)
        return ui.download_button("tl_anon_download", words.DOWNLOAD_ANON, class_="spv-tl-btn spv-tl-primary")

    @render.download(filename=lambda: f"{_anon_result()['stem']}_anonymised.zip")
    def tl_anon_download():
        _refuse_outdated(_anon_outdated())
        return iter([_anon_result()["zip_bytes"]])      # the button is there only when this exists; never an empty file

    _close_on_change("dummy", "tl_dummy_generate", _dummy_result)
    _close_on_change("anonymise", "tl_anon_run", _anon_result)

    # ── end TL-UI-ANON-1 ─────────────────────────────────────────────────

    @output
    @render.ui
    def test_lab_workspace_ui():
        return ui.div()
