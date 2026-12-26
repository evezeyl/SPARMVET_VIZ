# engine: python-polars (shows a Polars table with the error when an example cannot load)
"""app/handlers/gallery_handlers.py
Gallery Shiny wiring (ADR-037 / ADR-045).

Entry point:
    define_server(input, output, session, *,
                  bootloader, safe_input)

Concern: Gallery filtering and preview rendering only. GALLERY is a static
reference browser (rules_ui_dashboard.md §5, "Gallery Isolation Boundary") —
it has no interactive handoff into any other user space. A prior clone-to-T3
feature was removed 2026-11-08 (F-23/F-22, uml_findings.md): T3 is HOME-only,
audited modifications to a user's own running analysis, never a place to
import recipe content from. GALLERY serves inspiration; a builder who wants
to reuse a recipe fragment copies the YAML by hand into a text file or
BLUEPRINT, same as any other file-based handoff (developer_workflow.md §7).
Two-Category Law (ADR-045): This file contains @render.* and @reactive.* decorators
only. It MUST NOT be imported by non-Shiny contexts.
"""

from __future__ import annotations

# @deps
# provides: function:define_server (gallery_handlers)
# consumes: app/shared/safe_markdown.py (plain_markdown_html), app/src/bootloader.py (rejected_gallery_examples, gallery_index_status, stale_gallery_pictures), app/modules/gallery_examples.py (example_sample), app/modules/gallery_listing.py, libs/viz_gallery/src/viz_gallery/taxonomy.py (display_axes, filter_panels)
# consumed_by: app/src/server.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-037, .claude/knowledge/architecture_decisions.md#ADR-045, .claude/rules/rules_ui_dashboard.md#5
# @end_deps

import base64
from pathlib import Path

import polars as pl
from shiny import reactive, render, ui

from app.modules.plot_error_figure import readable_error
from app.modules.gallery_examples import example_column_notes, example_sample
from app.modules.gallery_listing import (FILTER_AXES, NO_MATCH_TEXT, NOTE_LINES, GalleryListing,
                                         matching_examples, read_listing)
from app.shared import column_note_view
from app.shared.safe_markdown import plain_markdown_html
from utils.strict_yaml import load_no_shortcuts
from app.shared.recipe_text_view import recipe_text_ui
from viz_gallery.picture_key import stored_rows_lines
from viz_gallery.taxonomy import display_axes


CONTRIBUTING_URL = "https://github.com/evezeyl/SPARMVET_VIZ/blob/dev/CONTRIBUTING.md"


def define_server(input, output, session, *,
                  bootloader, safe_input, gallery_state):
    """Register all Gallery reactive handlers.

    Parameters
    ----------
    bootloader : Bootloader
        Path Authority instance (ADR-031).
    safe_input : callable
        Shared utility: safe_input(input_obj, key, default) → value.
    gallery_state : reactive.Value[dict]
        What the user left in the Gallery: `ticked` (axis -> terms), `all` (axis -> the Select all box), `applied`
        (axis -> terms, None before the first Apply), `selected` (example id), `dropped` (name of the example an Apply
        removed from the list). It outlives the sidebar shell, which is rebuilt on every switch of space, and the
        shell is built from it (gallery_viewer.build_sidebar_ui). Written only by the effects below, never by a render
        (ui_implementation_contract.md section 14).
    """

    def _listing() -> GalleryListing:
        """What the gallery lists: the stored index minus the examples that failed the check (flags G-a, G-b)."""
        return read_listing(bootloader.get_location("gallery"),
                            bootloader.rejected_gallery_examples, bootloader.gallery_index_status,
                            bootloader.stale_gallery_pictures)

    def _remember(**changes):
        """Merge changes into the Gallery state; idempotent (rule R3), and reads without taking a dependency."""
        with reactive.isolate():
            current = gallery_state.get()
            merged = {**current, **changes}
            if merged != current:
                gallery_state.set(merged)

    # --- Gallery Taxonomy 'Select All' Logic ---

    def _make_select_all_tracker(axis: str):
        """One effect per taxonomy axis; the axes come from the specification data.

        The 'Select all' box ticks or clears its group in the page (app/src/www/gallery_select_all.js), never by a
        server answer: an answer that arrives after the user ticked one term wipes that tick (finding 9). The server
        only remembers the box, so that the rebuilt shell shows it as it was left.
        """
        @reactive.Effect
        def _track_all():
            v = safe_input(input, f"gallery_all_{axis}", None)
            if v is None:
                return
            with reactive.isolate():
                known = gallery_state.get().get("all", {})
            if bool(v) != known.get(axis, True):
                _remember(all={**known, axis: bool(v)})
        return _track_all

    _select_all_trackers = [_make_select_all_tracker(item["axis"]) for item in display_axes()]

    def _make_tick_tracker(axis: str):
        """Keep the ticked terms of one group in the state (so a return to the Gallery shows them again)."""
        @reactive.Effect
        def _track_ticks():
            v = safe_input(input, f"gallery_filter_{axis}", None)
            if v is None:
                return
            with reactive.isolate():
                ticked = gallery_state.get().get("ticked", {})
            if list(v) != ticked.get(axis):
                _remember(ticked={**ticked, axis: list(v)})
        return _track_ticks

    _tick_trackers = [_make_tick_tracker(item["axis"]) for item in display_axes()]

    # --- Gallery Content Resolution (ADR-037) ---
    @reactive.Calc
    def _visible():
        """{id: name} of the examples that match the applied filters (all of them before the first Apply)."""
        return matching_examples(_listing(), gallery_state.get().get("applied"))

    @reactive.Calc
    def _current_rid():
        """The example shown: the dropdown's value when it is in the list, else the one the state holds, else the first.

        The same rule fills the dropdown's first paint (gallery_viewer builds it from the state), so the dropdown and
        every pane agree before the input value has reached the server.
        """
        visible = _visible()
        chosen = safe_input(input, "gallery_example_select", None)
        if chosen in visible:
            return chosen
        if chosen and chosen not in _listing().registry:
            return None  # an example that failed the check, or an unknown id, is never opened
        kept = gallery_state.get().get("selected")
        if kept in visible:
            return kept
        return next(iter(visible), None)

    @reactive.Effect
    def _track_selection():
        """Remember the example the user picked; a pick ends the note about a dropped example."""
        chosen = safe_input(input, "gallery_example_select", None)
        with reactive.isolate():
            if chosen not in _visible() or chosen == gallery_state.get().get("selected"):
                return
        _remember(selected=chosen, dropped=None)

    def _example_dir():
        """The folder of the example shown: the gallery folder of the deployment plus its id. The index holds no path that
        depends on where the gallery sits, so the folder is never read from it."""
        return Path(bootloader.get_location("gallery")) / _current_rid()

    @reactive.Calc
    def _gallery_active_metadata():
        rid = _current_rid()
        if not rid:
            return None
        return _listing().registry.get(rid)

    @output
    @render.ui
    def gallery_info_ui():
        """The info of the example shown, drawn by the renderer HOME uses for a recipe (D-0902, D-0917, D-0937).

        The contact is a link to the issues of the repository, which says how to get help; the words are PROVISIONAL."""
        import yaml
        from app.modules.info_view import GALLERY_INFO_LABELS, GALLERY_INFO_LINK_KEYS, info_view_ui
        rid = _current_rid()
        info = None
        if rid:
            try:
                info = (load_no_shortcuts((_example_dir() / "data_analysis_recipe.yaml").read_text(encoding="utf-8")) or {}).get("info")
            except Exception:
                info = None
        footer = ui.div(
            ui.tags.small("Need help with this example? Open an issue (the contact above); how to contribute and report is in ",
                          ui.tags.a("CONTRIBUTING.md", href=CONTRIBUTING_URL, target="_blank", rel="noopener noreferrer"), ".",
                          class_="text-muted"),
            class_="mt-2", id="gallery_info_help")
        return info_view_ui(info, empty_text="No info for this example.", link_keys=GALLERY_INFO_LINK_KEYS,
                            labels=GALLERY_INFO_LABELS, footer=footer)

    @output
    @render.ui
    def gallery_preview_img():
        meta = _gallery_active_metadata()
        if not meta:
            if gallery_state.get().get("applied") is not None and not _visible():
                return ui.div(NO_MATCH_TEXT, class_="p-5 text-muted gallery-no-match")
            return ui.div("Select an example to view preview.", class_="p-5 text-muted")
        dropped = gallery_state.get().get("dropped")
        note = (ui.div(f'"{dropped}" does not match the ticked filters, so it is not shown. '
                       "Showing the first example that matches instead.", class_="alert alert-warning m-3 gallery-dropped")
                if dropped else None)

        img_path = _example_dir() / "preview_plot.png"
        if img_path.exists():
            try:
                with open(img_path, "rb") as f:
                    encoded = base64.b64encode(f.read()).decode("utf-8")
                return ui.div(
                    note,
                    ui.div(
                        ui.img(src=f"data:image/png;base64,{encoded}",
                               style="max-width: 100%; border: 1px solid #dee2e6; border-radius: 4px; box-shadow: 0 4px 12px rgba(0,0,0,0.1);"),
                        class_="p-3 text-center"
                    ),
                    # what the picture does not draw (D-1965): recorded when it was drawn; the Gallery has no audit, so only the sentence
                    *[ui.div(line, class_="px-3 spv-text-xs text-muted gallery-rows-line") for line in stored_rows_lines(_example_dir())],
                )
            except Exception as e:
                return ui.div(f"Error loading preview: {e}", class_="text-danger")
        return ui.div("No preview image found (.png)", class_="p-5 text-muted")

    @output
    @render.table(index=False)
    def gallery_static_data():
        """Render a clean, left-aligned table without row numbers (ADR-033)."""
        meta = _gallery_active_metadata()
        if not meta:
            return None
        example_dir = _example_dir()
        if (example_dir / "example_data.tsv").exists():
            try:
                # the table the plot is drawn from, read through the declared types (one reader with the picture)
                return example_sample(example_dir)
            except Exception as e:
                # Fallback to an empty DF with error message for debugging
                return pl.DataFrame({"Error": [f"Could not load data: {readable_error(e)}"]})
        return None

    @output
    @render.ui
    def gallery_column_notes_ui():
        """The explanations of the columns of the example table, for the page script that marks its headers (items 645, 649)."""
        notes = {}
        recipe_path = _example_dir() / "data_analysis_recipe.yaml"
        if _gallery_active_metadata() and recipe_path.exists():
            try:
                notes = example_column_notes(load_no_shortcuts(recipe_path.read_text(encoding="utf-8")))
            except Exception as exc:      # the table and the recipe text say what is wrong with an example; the explanations are told as missing
                print(f"[Gallery] the explanations of the columns are not shown: {readable_error(exc)}")
        return column_note_view.grid_map("gallery_static_data", notes)

    @output
    @render.ui
    def gallery_yaml_preview():
        meta = _gallery_active_metadata()
        if not meta:
            return recipe_text_ui("Select an example")
        recipe_path = _example_dir() / "data_analysis_recipe.yaml"
        if recipe_path.exists():
            with open(recipe_path, "r", encoding="utf-8") as f:
                return recipe_text_ui(f.read())
        return recipe_text_ui("Source YAML not found")

    @output
    @render.ui
    def gallery_md_content():
        meta = _gallery_active_metadata()
        if not meta:
            return ui.div("Select an entry to view guidance.", class_="p-4 text-center text-muted")

        md_path = _example_dir() / "example_meta.md"
        if md_path.exists():
            with open(md_path, "r", encoding="utf-8") as f:
                return ui.div(ui.HTML(plain_markdown_html(f.read())), class_="gallery-guidance-styled")
        return ui.div("Educational metadata (example_meta.md) missing.", class_="alert alert-warning")

    @reactive.Effect
    @reactive.event(input.btn_apply_gallery_filters)
    def _update_gallery_options():
        """
        High-Performance Filtering Gate (ADR-037).
        TRIGGERED BY: the 'Apply' button only. The shell is built from the state, so a switch of space needs no refresh.
        """
        listing = _listing()
        if not listing.registry:
            ui.notification_show("Indexer not found or no example passed the check.", type="error")
            return

        # Pivot-Set Intersection across all 6 axes; a group with nothing ticked does not filter (matching_examples).
        applied = {axis: list(safe_input(input, f"gallery_filter_{axis}", []) or []) for axis in FILTER_AXES}
        choices = matching_examples(listing, applied)

        # Keep the example the user is looking at when it still matches; else the first match, and say so on screen.
        with reactive.isolate():
            before = _current_rid()
        if before in choices:
            shown, dropped = before, None
        else:
            shown = next(iter(choices), None)
            dropped = listing.registry[before]["name"] if (before and shown) else None
        _remember(applied=applied, selected=shown, dropped=dropped)

        ui.update_select("gallery_example_select",
                         label=ui.span(
                             f"Visual Gallery ({len(choices)} matched)", style="font-weight:700;color:#345beb;"),
                         choices=choices,
                         selected=shown)

        if not choices:
            ui.notification_show("No matches found for these filters.", type="warning")

    @output
    @render.ui
    def gallery_left_out_notice():
        """Why examples are not shown: the same kind of block as the rejected recipes of HOME. Absent when none failed.

        Reads only bootloader data fixed at start; it does not read the inputs it sits next to (ui_implementation_contract.md section 14).
        """
        blocks = _listing().blocks
        if not blocks:
            return None
        # The title of a block is marked by the listing (`(title, lines)`), not guessed from the text of a line.
        children = []
        for title, lines in blocks:
            if title:
                children.append(ui.div(title, class_="gallery-left-out-title"))
            children.extend(ui.div(line, class_="gallery-left-out-line" + (" gallery-left-out-note" if line in NOTE_LINES else ""))
                            for line in lines)
        return ui.div(*children, class_="gallery-left-out")

    @output
    @render.ui
    def gallery_browser_anchor():
        """Placeholder for any additional anchor logic if needed."""
        return None
