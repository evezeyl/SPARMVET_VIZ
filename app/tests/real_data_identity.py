"""The identity of the data the browser test app really opens, computed the way the app computes it (one helper for the browser tests that seed sessions).

G1 guard (Eve 2026-11-28): a Restore is refused unless the session was made on the data now on disk, so a seeded session must carry the REAL per-file
hashes. `data_identity(recipe_id)` returns `(data_batch_hash, source_files)` where `source_files` is `{table: path}`: the files `DataOrchestrator.get_source_files`
finds for the recipe (the call `_sync_session_provenance` makes) and the hash `batch_hash_of(dataset_file_hashes(...))` (the same call). Used only in the test process:
the bootloader and the deployment are the ones of the test app.

S1: a session is a register (`app/modules/session_register.py`), one per recipe and main data. `real_files(recipe_id)` gives the `{table: {"path", "sha256"}}` record HOME keeps (`data_files`),
and `seed_register` writes a register of a chosen recipe on chosen files into the sessions folder, like the app would.
"""
from pathlib import Path

from utils.timestamps import now_iso


def data_identity(recipe_id: str) -> tuple[str, dict[str, str]]:
    from app.modules.cache_keys import batch_hash_of, dataset_file_hashes
    from app.modules.orchestrator import DataOrchestrator
    from app.src.bootloader import bootloader
    orchestrator = DataOrchestrator(
        data_analysis_recipes_dir=bootloader.get_location("data_analysis_recipes"),
        
        
        imports_dir=bootloader.get_imports_dir(),
    )
    files = orchestrator.get_source_files(recipe_id)
    return batch_hash_of(dataset_file_hashes(files)), {k: str(Path(v)) for k, v in files.items()}


def real_files(recipe_id: str) -> dict:
    """`{table: {"path", "sha256"}}` of the data files the app really opens for the recipe (what HOME keeps as `data_files`)."""
    from app.modules.cache_keys import dataset_file_hashes
    _hash, files = data_identity(recipe_id)
    hashes = dataset_file_hashes(files)
    return {t: {"path": str(p), "sha256": hashes[t]} for t, p in files.items()}


def seed_register(sm, recipe_id: str, files: dict, label: str = "", steps: list | None = None, template: Path | None = None, kept: dict | None = None) -> str:
    """Write a register (and, with `steps`, one save) into the sessions folder of `sm`; returns its id. Two registers of one recipe on one main data are an error state of the app:
    a test seeds at most one on the real data of the open recipe.

    W2, W4a: the register points to its flat copy of the template, kept in the session's own folder as the app keeps it (`recipe_copy`): the template of the test app (`template` None) or the one given (a test
    of a session made on another version of the template). The save records the copy's hash.

    `kept` (W4b): `{table: {"path", "sha256"}}` of tables the session holds a COPY of in its own folder (as an upload or the example data leaves them); the copy is made and the register
    records `stored` and `copy_path` for them, so a Restore reads those tables from the session, as for a real session of a template that has example data."""
    from app.modules import recipe_copy as rc
    from app.modules import session_register as sr
    from app.src.bootloader import bootloader
    path = Path(template) if template is not None else Path(bootloader.get_location("data_analysis_recipes")) / f"{recipe_id}.yaml"
    copy = rc.import_template(path, recipe_id) if path.is_file() else rc.FlatCopy(recipe_id=recipe_id, text=f"id: {recipe_id}\n")      # a recipe id with no template: a one-line copy
    session_id = sr.new_session_id()
    (sm.root / session_id).mkdir(parents=True, exist_ok=True)
    record = rc.keep(sm.root / session_id, copy, now_iso(), recipe_id)
    intake = None
    if kept:
        from app.modules import session_data
        intake = session_data.take_into_session(sm.root / session_id, {t: {"sha256": f["sha256"], "original_name": Path(f["path"]).name, "path": f["path"]} for t, f in kept.items()}, kept)
    register = sr.new_register(recipe_id, copy.sha256, files, label=label, session_id=session_id, recipe_copy=record, intake=intake)
    sr.write_register(sm.root / register["session_id"], register)
    if steps:
        sm.write_t3_ghost(register["session_id"], steps, {}, recipe_sha256=copy.sha256)
    return register["session_id"]
