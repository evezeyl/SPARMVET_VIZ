"""Seeding session registers for tests (S1): one helper for the tests that need a session on disk.

A session is a register with a stable id (`app/modules/session_register.py`); `seed_session` makes one through the same function the app uses (`SessionManager.ensure_register`), so a
test never writes the file layout by hand. `data_files` makes real data files and the `{table: {"path", "sha256"}}` record HOME keeps (`data_files` of `home_state`).
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from app.modules.session_manager import SessionManager, make_audit_step
from utils.timestamps import now_iso


def data_files(folder: Path, main: str = "sample_id\tgene\nS1\tblaZ\n", meta: str | None = "sample_id\tspecies\nS1\tcat\n") -> dict:
    """Real data files in `folder`: the main table `amr` and, unless `meta` is None, the metadata `metadata_schema`."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for table, text in (("amr", main), ("metadata_schema", meta)):
        if text is None:
            continue
        path = folder / f"{table}.tsv"
        path.write_text(text)
        out[table] = {"path": str(path), "sha256": hashlib.sha256(text.encode()).hexdigest()}
    return out


def a_step(place: str = "T3:p", reason: str = "test", column: str = "species") -> dict:
    return make_audit_step("filter_row", {"column": column, "op": "in", "value": ["cat"]}, reason=reason, place=place)


def seed_session(sm: SessionManager, folder: Path, recipe_id: str = "my_pipeline", recipe_sha: str = "a" * 64, *, files: dict | None = None,
                 label: str = "", steps: list | None = None, saves: int = 0) -> str:
    """Make (or find) the session of `recipe_id` on `files`, label it, and write `saves` saves of `steps`. Returns its id."""
    files = files if files is not None else data_files(folder)
    register = sm.ensure_register(recipe_id, files, copy=tiny_copy(recipe_id))
    session_id = register["session_id"]
    if label:
        sm.set_session_label(session_id, label)
    for _ in range(saves):
        sm.write_t3_ghost(session_id, steps if steps is not None else [a_step()], {})
    return session_id


def tiny_copy(recipe_id: str):
    """W2: the flat copy of a template the tests' registers point to (a session has one copy of its template, D-0975): a tiny recipe that passes the check of the profile `audit` (D-1313), enough for the register and the Restore."""
    from app.modules.recipe_copy import FlatCopy
    return FlatCopy(recipe_id=recipe_id, text=tiny_recipe_text(recipe_id))


def tiny_recipe_text(recipe_id: str) -> str:
    """The smallest recipe that passes the recipe check with the profile `audit` (D-1313): one table, one plot. A session copy is judged by that check at Restore and at every import."""
    return f"""id: {recipe_id}
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info: {{ui_label: Tiny}}
data_schemas:
  T:
    ui_label: T
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: Categorical, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: Categorical, ui_label: Group}}
    tier1: {{steps: []}}
    tier2: {{steps: []}}
joins:
  C:
    ui_label: C
    ingredients:
      - dataset_id: T
    tier1: {{steps: []}}
    tier2: {{steps: []}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: C
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
"""


def kept_tiny_copy(manager: SessionManager, session_id: str, recipe_id: str = "tiny") -> dict:
    """The record of a tiny copy of the template `recipe_id` (`tiny_copy`) kept in the folder of `session_id` (W4a), for a test that builds a register itself
    (`sr.new_register(..., session_id=..., recipe_copy=...)`)."""
    from app.modules import recipe_copy as rc
    folder = manager.root / session_id
    folder.mkdir(parents=True, exist_ok=True)
    return rc.keep(folder, tiny_copy(recipe_id), now_iso())


def write_register(manager: SessionManager, session_id: str, files: dict, recipe_id: str = "tiny", recipe_sha: str = "a" * 64, label: str = "") -> dict:
    """Write a register with a CHOSEN id (the tests that must name the folder); `ensure_register` is the way the app makes one. The register points to a kept tiny copy of its
    template (W2), kept in the session's own folder (W4a); `recipe_sha` is ignored when the copy is kept (the register records the copy's hash) and recorded only when the folder
    cannot be written."""
    from app.modules import recipe_copy as rc
    from app.modules import session_register as sr
    try:
        (manager.root / session_id).mkdir(parents=True, exist_ok=True)
        record = rc.keep(manager.root / session_id, tiny_copy(recipe_id), now_iso())
    except OSError:
        record = None
    register = sr.new_register(recipe_id, recipe_sha, files, label=label, session_id=session_id, recipe_copy=record)
    return sr.write_register(manager.root / session_id, register)


def write_raw_save(manager: SessionManager, session_id: str, ghost: dict, name: str = "audit_20261115T100000000000.json", recipe_id: str = "tiny") -> Path:
    """Write `ghost` (any content: a test of a refused or old save) as a file of the active audit of the session; the register and its audit are made when they are missing."""
    from app.modules import session_register as sr
    folder = manager.root / session_id
    if sr.read_register(folder) is None:
        write_register(manager, session_id, data_files(manager.root.parent / "data"), recipe_id=recipe_id)
    register = sr.read_register(folder)
    audit_id = (sr.current_audit(register) or {}).get("id") or f"a{len(register['audits']) + 1}"
    rel = f"{sr.AUDITS_DIR}/{audit_id}/{name}"

    def change(reg):
        audit = sr.current_audit(reg) or sr.start_audit(reg)
        audit["saves"].append(rel)
    sr.update_register(folder, change)
    path = folder / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(__import__("json").dumps(ghost))
    return path
