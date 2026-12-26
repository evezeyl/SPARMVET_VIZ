"""Every "makes" and "changes" and every list of removed columns in the lines of the steps of every shipped recipe and Gallery example, compared with the
table the real actions build before and after the step.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_lines_against_built.py -q
"""
import contextlib
import io
from pathlib import Path

import pytest

import transformer.actions  # noqa: F401  (registers the actions)
from app.shared.build import ReadMemo, SourceFile, read_table
from app.tests.test_every_recipe_follows_the_spec import GALLERY_RECIPES, RECIPE_FILES, rel
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils import step_words as words_module
from utils.errors import IngestionError
from utils.example_data import example_data_file_of, read_example_data
from utils.join_keys import JOIN_ACTIONS
from utils.recipe_uses import RecipeUses
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
BUILDABLE = [p for p in RECIPE_FILES if example_data_file_of(p).is_file()] + list(GALLERY_RECIPES)


def _files(path, raw):
    if path in GALLERY_RECIPES:
        return {table: path.parent / "example_data.tsv" for table in raw.get("data_schemas") or {}}
    listed = read_example_data(example_data_file_of(path), str(raw.get("id") or path.stem), allowed=(ROOT,))
    return {table: entry.path for table, entry in listed.entries.items()}


NOT_RUN: list = []


def _walk(path, check):
    """Run every step of every place; `check(step, known, columns before, columns after)` for each step that runs. Returns (run, not run)."""
    with contextlib.redirect_stdout(io.StringIO()):
        raw = load_data_analysis_recipe(path).raw
        files, uses = _files(path, raw), RecipeUses(raw, ())
    schemas = {**(raw.get("data_schemas") or {}), **(raw.get("additional_datasets_schemas") or {}),
               **({"metadata_schema": raw["metadata_schema"]} if raw.get("metadata_schema") else {})}
    tables, run, not_run, memo = {}, 0, 0, ReadMemo()

    def locate(table, _schema=None):
        return SourceFile(Path(files[table]), Path(files[table]).name)

    for nid in uses.graph.nodes():
        node = uses.graph.node(nid)
        if node.kind == "P":
            continue
        if node.kind == "DS":
            if node.name in files:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.suppress(IngestionError):          # a planned fault: its steps are counted as not run
                    tables[nid] = read_table(locate(node.name), node.name, schemas[node.name], raw, locate, memo)
            continue
        parents = uses.graph.parents(nid)
        table = tables.get(parents[0]) if parents else None
        for step, known in zip(node.steps, uses.step_facts(nid)):
            if table is None:
                not_run += 1
                continue
            spec = dict(step)
            if spec.get("action") in JOIN_ACTIONS:
                spec["__right_df__"] = tables.get(f"T1:{spec.get('right_ingredient')}")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    made = AVAILABLE_WRANGLING_ACTIONS[spec["action"]](table, spec)
                    before, after = table.collect_schema().names(), made.collect_schema().names()
            except Exception as error:  # noqa: BLE001 - a step that does not run alone is counted, and the count is bounded below
                NOT_RUN.append(f"{path.name} {nid} {spec.get('action')}: {type(error).__name__} {str(error)[:150]}")
                table, not_run = None, not_run + 1
                continue
            check(step, known, before, after)
            table, run = made, run + 1
        tables[nid] = table
    return run, not_run


def _problems(path, monkeypatch):
    claims, problems = [], []
    verb = words_module._Words.verb

    def recorded(self, name):
        said = verb(self, name)
        claims.append((name, said))
        return said

    monkeypatch.setattr(words_module._Words, "verb", recorded)

    def check(step, known, before, after):
        claims.clear()
        line = words_module.step_words(step, known, full=True)          # every name, none shortened to "and N more"
        for name, said in claims:
            if (said == "makes" and name in before) or (said == "changes" and name not in before) or name not in after:
                problems.append(f"{said} {name}: {line}")
        if "removes the columns " in line:
            gone = line.split("removes the columns ")[1].split(";")[0].split(", ")
            problems.extend(f"removes {n}: {line}" for n in gone if n not in before or n in after)

    return problems, _walk(path, check)


@pytest.mark.parametrize("path", BUILDABLE, ids=[rel(p) for p in BUILDABLE])
def test_the_lines_of_a_shipped_recipe_agree_with_what_its_steps_build(path, monkeypatch):
    problems, _ = _problems(path, monkeypatch)
    assert not problems, "\n".join(problems)


def test_nearly_every_shipped_step_is_compared(monkeypatch):
    counts = [_problems(path, monkeypatch)[1] for path in BUILDABLE]
    run, not_run = map(sum, zip(*counts))
    assert run >= 180 and not_run <= run // 10, (run, not_run)
