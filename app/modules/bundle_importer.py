"""app/modules/bundle_importer.py

# @deps
# provides: function:import_bundle, function:read_effective_run, class:ImportResult, class:LegResult, class:BundleImportError
# consumes: libs/utils/src/utils/error_notice.py (notice — VERIF-FIX-2), libs/utils/src/utils/table_keys.py (engine_fingerprint), app/shared/gate.py (engine_load_problems — safe ConfigManager probe, ADR-077; with name_check of app/modules/name_budget.py), app/modules/session_manager.py (SessionManager), app/modules/recipe_copy.py (import_template: the session's flat copy of the bundle's recipe; copy_check_refusal: its recipe check with the profile audit, D-1313), app/modules/session_register.py (SOURCE_BUNDLE, EVENT_BUNDLE_IMPORTED: the source and the event of an imported bundle)
# consumed_by: app/handlers/export_handlers.py (define_export_server — Import control in the Export panel), app/tests/test_bundle_importer.py
# note: the import makes a SESSION of the bundle's template on the bundle's data (SessionManager.ensure_register, D-1053); no recipe file is written
# doc: .claude/knowledge/architecture_decisions.md#ADR-097, .claude/design/reproducible_export_design.md
# @end_deps

Import a reproducibility/reimport bundle (ADR-097, #48/REPRO-IMPORT-1).

Two-Category Law (ADR-045): Pure Python — no Shiny imports. Safe to use from tests,
CLI scripts, and server code.

D-1053, D-0435: an imported bundle becomes its OWN SESSION (a folder under sessions/, made the way an upload makes one): the session holds the bundle's
recipe as its own flat copy and the bundle's data files as its own copies. Nothing is written into the templates folder the app lists and no other folder is made.
The session is a session of the template the bundle was made from (same id); it never injects bundle content into a live wrangle_studio/home_state object.

Verification is part of import, not a separate step (design doc §4E), and is always
non-blocking: every leg is reported match/mismatch/not_checked, a mismatch never refuses
the import. Four legs (design doc §6d folded the T3-steps leg in after the original
three-leg draft):

  - data        : always checkable — hashed from the files the imported recipe reads, which are the
                  files this bundle carries in data_reproducibility/ (a file the recipe does not name is
                  listed, not hashed; a dataset the recipe names and the bundle lacks is listed as missing).
  - engine      : this machine's installed versions/commit vs. what the bundle recorded.
  - recipe      : only checkable when the ORIGINAL (untranslated) recipe is still
                  available locally by id — the frozen copy inside the bundle has T3
                  baked in by design (and the jitter seeds the export used written on its layers),
                  so it will never hash the same as the original; comparing against it would be
                  a false alarm, not a real check.
  - t3_steps    : not independently re-derivable on import (T3 only ever existed in the
                  exporting session) — recorded for a field-by-field comparison against
                  another effective_run.yaml of the same session (the ADR-097 use case).
"""
from __future__ import annotations

import hashlib
import io
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from utils.table_keys import dataset_file_hashes, engine_fingerprint
from app.shared.gate import engine_load_problems
from app.modules.recipe_copy import copy_check_refusal
from app.modules.name_budget import name_problem
from utils.error_notice import notice
from app.modules.session_manager import SessionImportLimits, SessionImportRefused, SessionManager, check_zip_limits
from app.modules.session_register import EVENT_BUNDLE_IMPORTED, SOURCE_BUNDLE


class BundleImportError(ValueError):
    """The zip is not a reproducibility bundle, or lacks what Import needs to proceed."""


@dataclass
class LegResult:
    status: str                 # "match" | "mismatch" | "not_checked"
    recorded: Any = None
    actual: Any = None
    detail: str = ""


@dataclass
class ImportResult:
    recipe_id: str                  # the id of the template the bundle was made from: the session is a session of that template (D-1053)
    session_id: str
    legs: dict[str, LegResult]
    problems: list[str] = field(default_factory=list)
    created: bool = True            # False when a session of this very recipe copy on these very files already existed: it is used, none is made
    template_listed: bool = False   # whether a template with this id is in this deployment's list    # what could not be checked because of an error, in plain words (D-0050)


def _find_in_zip(names: list[str], suffix: str) -> str | None:
    matches = [n for n in names if n.endswith(suffix)]
    return matches[0] if matches else None


def _current_git_commit() -> str:
    """The commit of this checkout, from the one function that reads it (W1); "unknown" when there is no git."""
    from app.modules.app_versions import git_commit
    return git_commit()


def read_effective_run(zip_bytes: bytes) -> dict:
    """Parse effective_run.yaml out of any SPARMVET_VIZ export bundle (Mode 1 or Mode 2)."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        name = _find_in_zip(zf.namelist(), "effective_run.yaml")
        if not name:
            raise BundleImportError(
                "No effective_run.yaml found — this is not a SPARMVET_VIZ export bundle."
            )
        return yaml.safe_load(zf.read(name).decode())


def _recipe_names_a_data_file(recipe: Any) -> bool:
    """True when a table of the recipe still holds `source.path` (a recipe made before W5, D-0967)."""
    if not isinstance(recipe, dict):
        return False
    tables: list[Any] = []
    for key in ("data_schemas", "additional_datasets_schemas"):
        block = recipe.get(key)
        if isinstance(block, dict):
            tables.extend(block.values())
    tables.append(recipe.get("metadata_schema"))
    return any(isinstance(t, dict) and isinstance(t.get("source"), dict) and "path" in t["source"] for t in tables)


def _tables_of(recipe: Any) -> set[str]:
    """The table ids a recipe names (its data tables, its additional tables and the metadata): the files of the bundle that it reads."""
    tables: set[str] = set()
    if isinstance(recipe, dict):
        for key in ("data_schemas", "additional_datasets_schemas"):
            block = recipe.get(key)
            if isinstance(block, dict):
                tables.update(block)
        if recipe.get("metadata_schema"):
            tables.add("metadata_schema")
    return tables


def _data_detail(read: set[str], named: set[str], carried: set[str]) -> str:
    detail = "Hash of the files the imported recipe reads, taken from this bundle's data_reproducibility/ folder."
    missing = sorted(named - read)
    unused = sorted(carried - named)
    if missing:
        detail += f" Missing from the bundle (the recipe names them): {', '.join(missing)}."
    if unused:
        detail += f" Carried by the bundle but not named by the recipe, not hashed: {', '.join(unused)}."
    return detail


def _recipe_compare(effective_run: dict, original_path: Path) -> tuple[str | None, str, str]:
    """(recorded, actual, detail) of the recipe leg for the template found locally at `original_path`.

    Since W2 a session runs its own flat copy of the template and the export records the hash of THAT copy (`recipe_run.copy_content_sha256`, the hash of the text of the flat file),
    which is never the hash of the template's file set. The template is therefore flattened here with the same writer and its text hashed: the content is compared (comments, the layout
    of the `!include` files and the template's own id do not count, D-0979). A bundle that did not run on a session's copy (`recipe_run.ran_on` is the recipe file) records the file-set hash
    of the recipe file, and the file sets are compared as before."""
    run = effective_run.get("recipe_run") if isinstance(effective_run, dict) else None
    copy_hash = run.get("copy_content_sha256") if isinstance(run, dict) else None
    if run and run.get("ran_on") == "the session's copy of the template" and copy_hash:
        from app.modules.flat_recipe import recipe_text
        from app.modules.recipe_copy import import_template      # the one reader of a template on disk (test_recipe_file_authority.py)
        flat = import_template(original_path, run.get("recipe_id")).raw
        if run.get("recipe_id"):
            flat["id"] = run["recipe_id"]
        actual = hashlib.sha256(recipe_text(flat).encode("utf-8")).hexdigest()
        return copy_hash, actual, ("The template found locally by id, flattened as the session's copy was (comments, the layout of its "
                                   "included files and its id ignored), compared with the copy the figures ran on.")
    return (effective_run.get("data_analysis_recipe_sha256"), SessionManager.compute_data_analysis_recipe_sha256(original_path),
            "Compared against the original (untranslated) recipe found locally by id.")


def _verify(
    effective_run: dict,
    local_data_batch_hash: str,
    local_recipe_sha256: tuple[str | None, str, str] | None,
    data_detail: str,
    recipe_problem: str | None = None,
) -> dict[str, LegResult]:
    legs: dict[str, LegResult] = {}

    recorded_data = effective_run.get("data_batch_hash")
    legs["data"] = LegResult(
        status="match" if local_data_batch_hash == recorded_data else "mismatch",
        recorded=recorded_data,
        actual=local_data_batch_hash,
        detail=data_detail,
    )

    recorded_engine = effective_run.get("engine_fingerprint")
    current_engine = engine_fingerprint()
    recorded_commit = effective_run.get("git_commit")
    current_commit = _current_git_commit()
    engine_match = current_engine == recorded_engine and (
        recorded_commit in ("n/a", "unknown", None) or current_commit == recorded_commit
    )
    legs["engine"] = LegResult(
        status="match" if engine_match else "mismatch",
        recorded=f"{recorded_engine} @ {recorded_commit}",
        actual=f"{current_engine} @ {current_commit}",
        detail=(
            "This machine's installed library versions and commit match the bundle."
            if engine_match else
            "This machine's installed library versions or commit differ from the bundle. "
            "If recipe/data/T3-steps all otherwise match, a results difference is more "
            "likely a software change than an analysis change (ADR-097)."
        ),
    )

    if local_recipe_sha256 is not None:
        recorded_recipe, actual_recipe, recipe_detail = local_recipe_sha256
        legs["recipe"] = LegResult(
            status="match" if actual_recipe == recorded_recipe else "mismatch",
            recorded=recorded_recipe,
            actual=actual_recipe,
            detail=recipe_detail,
        )
    elif recipe_problem:
        # a local recipe with this id exists but could not be hashed: the leg is not checked, and the reason is the real one
        legs["recipe"] = LegResult(
            status="not_checked",
            recorded=effective_run.get("data_analysis_recipe_sha256"),
            detail=recipe_problem,
        )
    else:
        legs["recipe"] = LegResult(
            status="not_checked",
            recorded=effective_run.get("data_analysis_recipe_sha256"),
            detail=(
                "Not independently re-checked: the bundle's recipe copy has your audited "
                "T3 steps baked in as real actions and the random scatter (jitter) seeds the "
                "export used written on its layers (listed in effective_run.yaml: "
                "seeds_added_to_recipe), so it never hashes the same as the "
                "original recipe by design, and no original recipe with this id was found "
                "locally to compare against instead."
            ),
        )

    if "audit_steps_sha256" not in effective_run and "t3_audit_steps_sha256" in effective_run:
        # the old key is NOT read as the new one: the hash covers another structure (one list with places, not one list per plot)
        steps_detail = (
            "This bundle was exported by an older version: its audit steps were recorded under another name "
            "and are not compared."
        )
    else:
        steps_detail = (
            "Not independently re-checked on import: T3 audit steps exist only in the "
            "exporting session. Compare this value against another effective_run.yaml of "
            "the same session to confirm the same audited decisions were applied."
        )
    legs["t3_steps"] = LegResult(
        status="not_checked",
        recorded=effective_run.get("audit_steps_sha256"),
        detail=steps_detail,
    )

    return legs


def _legs_record(legs: dict[str, LegResult]) -> dict[str, dict]:
    """The four checks as the session records them (D-0435 point 1; the field name `legs` is PROVISIONAL): status, recorded, actual and the plain detail of each."""
    return {name: {"status": leg.status, "recorded": leg.recorded, "actual": leg.actual, "detail": leg.detail} for name, leg in legs.items()}


def import_bundle(zip_bytes: bytes, *, bootloader, limits: SessionImportLimits | None = None) -> ImportResult:
    """Unpack a Mode 2 bundle: write a new recipe + session ghost, verify what can be
    verified. Never touches live app state (ADR-093).

    The zip and its unpacked size are checked against `limits` (the deployment's `session_import` limits, D-0972, D-0973) before anything is read or written."""
    limits = limits or SessionImportLimits.default()
    try:
        infos = None
        if len(zip_bytes) <= limits.max_zip_bytes:
            with zipfile.ZipFile(io.BytesIO(zip_bytes)) as _probe:
                infos = _probe.infolist()
        check_zip_limits(zip_bytes, infos, limits, "bundle")
    except zipfile.BadZipFile as exc:
        raise BundleImportError(f"The file is not a readable zip ({exc}).") from exc
    except SessionImportRefused as exc:
        raise BundleImportError(str(exc)) from exc
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        names = zf.namelist()
        run_name = _find_in_zip(names, "effective_run.yaml")
        if not run_name:
            raise BundleImportError(
                "No effective_run.yaml found — this is not a SPARMVET_VIZ export bundle."
            )
        effective_run = yaml.safe_load(zf.read(run_name).decode())

        # AUDIT-RAWYAML-REMOVE-1: a bundle whose audit record holds a step the app cannot apply is refused before anything is written.
        from app.modules.renamed_keys import refused_audit_step_problem
        old_names = [n for n in names if n.endswith("/t3_steps.yaml") or n == "t3_steps.yaml"]
        if old_names:      # D-0823: the file of the audit steps is `audit_steps.yaml` now; a bundle with the older name was made by an older app and is refused as a whole, not read
            raise BundleImportError(f"This bundle holds {old_names[0]}, the audit record of an older version of the app (it is called audit_steps.yaml now). It is not read: nothing was imported. Export the session again with this version.")
        for steps_name in (n for n in names if n.endswith("/audit_steps.yaml") or n == "audit_steps.yaml"):
            record = yaml.safe_load(zf.read(steps_name).decode()) or {}
            problem = refused_audit_step_problem(record.get("steps_by_place") or [], f"The bundle's {steps_name}", type_key="action", flat=True, list_name="steps_by_place")
            if problem:
                raise BundleImportError(problem)

        recipe_name = next(
            (n for n in names
             if "/data_analysis_recipes_reproducibility/" in n and n.endswith(".yaml")),
            None,
        )
        if not recipe_name:
            raise BundleImportError(
                "This bundle has no reproducibility recipe and no data (it was exported without the Reproducibility box ticked), so a session cannot be made from it and nothing was "
                "imported. Export again with 'Also include a reproducibility/reimport bundle' ticked and import that bundle; effective_run.yaml of this bundle can still be used "
                "to verify a result by hand (see Understanding Your Export)."
            )
        frozen_recipe = yaml.safe_load(zf.read(recipe_name).decode())
        original_recipe_id = Path(recipe_name).stem
        if _recipe_names_a_data_file(frozen_recipe):
            # W5 (D-0967): a recipe names no data file; an older bundle is not converted (what the path would become is not decided)
            raise BundleImportError(
                "This bundle was made by an older version of the app: its recipe names a data file. "
                "It cannot be imported. Nothing was imported.")

        data_names: dict[str, str] = {}
        for n in names:
            if "/data_reproducibility/" not in n or n.endswith("_ERROR.txt") or n.endswith("/"):
                continue
            ds_id = Path(n).stem
            if ds_id in data_names:
                raise BundleImportError(
                    f"The bundle carries two files for dataset '{ds_id}' "
                    f"({Path(data_names[ds_id]).name} and {Path(n).name}); one dataset needs one file."
                )
            data_names[ds_id] = n
        if not data_names:
            raise BundleImportError(
                "This bundle's data_reproducibility/ folder is empty or missing: the recipe copy exists but there is no data, so a session cannot be made and nothing was "
                "imported. Export again with the Reproducibility box ticked."
            )

        data_bytes = {ds_id: zf.read(zname) for ds_id, zname in data_names.items()}

    # W8 (D-0961, D-0962): a bundle made with other software is refused like a session zip; nothing is written
    recorded = dict(effective_run.get("software_versions") or {})
    exported = effective_run.get("session") if isinstance(effective_run.get("session"), dict) else {}
    if exported.get("versions"):
        recorded = dict(exported["versions"])
    from app.modules.session_manager import session_version_refusal
    refusal = session_version_refusal({"label": f"bundle of {original_recipe_id}", "versions": recorded}, None, "imported")
    if refusal:
        raise BundleImportError(refusal)

    sm = SessionManager(Path(bootloader.get_location("user_data")))
    if not sm.writable:
        raise BundleImportError(f"The bundle was not imported and nothing was written. {sm.not_writable_text()}")

    # D-1053, D-0435: the bundle becomes its OWN SESSION. Nothing is written into the templates folder the app lists, and no folder of imports is made:
    # the data goes through a scratch folder into the session's own folder (`ensure_register`, the same way as an upload), and the scratch folder is removed.
    from app.modules.recipe_copy import import_template
    scratch = sm.new_intake_dir()
    try:
        scratch.mkdir(parents=True)
        frozen_recipe["id"] = original_recipe_id
        recipe_file = scratch / f"{original_recipe_id}.yaml"
        recipe_file.write_text(yaml.safe_dump(frozen_recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
        # ConfigManager exits the process on a contradictory recipe (ADR-077): the safe probe turns that into problems (the way HOME's gate does)
        problems = engine_load_problems(recipe_file, name_check=name_problem)
        if problems:
            raise BundleImportError(
                "The reproducibility recipe inside this bundle could not be loaded: "
                + "; ".join(str(p) for p in problems)
            )
        # D-1313: the recipe the bundle makes into the session's copy is judged (after the engine could load it) by the recipe check with the profile `audit` before anything is opened or written
        check_refusal = copy_check_refusal(recipe_file, "imported")
        if check_refusal:
            raise BundleImportError(check_refusal)
        flat = import_template(recipe_file, original_recipe_id)
        named = _tables_of(frozen_recipe)
        carried = set(data_bytes)
        source_files: dict[str, Path] = {}
        data_dir = scratch / "data"
        data_dir.mkdir()
        for ds_id, content in data_bytes.items():
            path = data_dir / data_names[ds_id].rsplit("/", 1)[-1]
            path.write_bytes(content)
            if ds_id in named:
                source_files[ds_id] = path
        file_hashes = dataset_file_hashes(source_files)
        data_batch_hash = sm.compute_data_batch_hash(source_files)
        intake = {t: {"sha256": file_hashes[t], "original_name": p.name, "source": SOURCE_BUNDLE, "original_path": None, "path": str(p)} for t, p in source_files.items()}
        # Recipe leg: only meaningful against the ORIGINAL recipe (not the frozen copy we
        # just wrote, which differs from it by design) — check whether the importing user
        # already has one locally under the same id (e.g. the same repo/recipe set).
        local_recipe_sha256_original: tuple[str | None, str, str] | None = None
        recipe_problem: str | None = None
        original_path = None
        try:
            original_path = bootloader.available_data_analysis_recipes.get(original_recipe_id)
            if original_path:
                local_recipe_sha256_original = _recipe_compare(effective_run, Path(original_path))
        except (Exception, SystemExit) as exc:
            # Already startup-vetted (ADR-094) in the normal case; guarded anyway in case the file changed on disk since then
            # (SystemExit: ConfigManager exits on a contradictory recipe). The leg is still "not checked", but the reason is
            # the real one, not "not found" (D-0050).
            local_recipe_sha256_original = None
            reason = f"SystemExit: the recipe loader stopped (code {exc.code})" if isinstance(exc, SystemExit) else exc
            recipe_problem = notice(
                f"The recipe with the id '{original_recipe_id}' on this machine ({original_path}) could not be read, so the "
                "recipe leg was not checked",
                "repair or remove that recipe (Blueprint shows what is wrong with it) and import the bundle again", reason)

        legs = _verify(effective_run, data_batch_hash, local_recipe_sha256_original,
                       _data_detail(set(source_files), named, carried), recipe_problem)

        try:
            register = sm.ensure_register(original_recipe_id, {k: {"path": str(v), "sha256": file_hashes[k]} for k, v in source_files.items()}, copy=flat, source=SOURCE_BUNDLE, intake=intake)
        except OSError as exc:
            raise BundleImportError(f"The bundle was not imported: its session could not be written ({exc}). Nothing was imported.") from exc
        created = bool(sm.created_register)
        if created:
            # S10: the bundle says which session it was made from; the new register keeps that as an event (it is another session, never the exporter's).
            # All or nothing: when the event cannot be written the session just made is removed, so no partial session is left.
            if exported.get("session_id"):
                try:
                    sm.add_event(register["session_id"], EVENT_BUNDLE_IMPORTED, exported_session_id=exported.get("session_id"), exported_audit_id=exported.get("audit_id"),
                                 exported_metadata_version=exported.get("metadata_version"), exported_events=len(exported.get("events") or []), legs=_legs_record(legs),
                                 detail=f"imported from a bundle made from session {exported.get('session_id')} (audit {exported.get('audit_id') or 'none'}, metadata {exported.get('metadata_version') or 'none'})")
                except Exception as exc:      # noqa: BLE001 - any failure of the record removes the half-made session
                    shutil.rmtree(sm.folder_of(register["session_id"]), ignore_errors=True)
                    raise BundleImportError(f"The bundle was not imported: the record of its origin could not be written ({exc}). Nothing was imported.") from exc
    except OSError as exc:
        raise BundleImportError(f"The bundle was not imported: a working folder could not be made or written ({exc}). Nothing was imported.") from exc
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    session_id = register["session_id"]

    return ImportResult(
        recipe_id=original_recipe_id,
        session_id=session_id,
        legs=legs,
        problems=[recipe_problem] if recipe_problem else [],
        created=created,
        template_listed=original_recipe_id in (bootloader.available_data_analysis_recipes or {}),
    )
