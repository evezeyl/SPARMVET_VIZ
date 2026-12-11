"""The verdicts of Data Import on the shipped data files and on the encoding and fault fixtures, recorded and compared (slice TL6).

What it is for. HOME's Data Import check was moved to `app/shared/file_check.py` (D-1137, D-1162; TL6) and HOME must not change: the same file gives the same
accepted-or-refused answer, the same words and the same format kind. This module records those answers (`record`) and compares a recording with the one now
(`compare`), so that the answers before the move and after it can be proven equal, file by file. The golden recording is `app/tests/golden/data_import_verdicts.json`
and `app/tests/test_file_check.py` compares it.

What is recorded: for each case and for TEST_LAB offered and not offered, `ok`, `kind` (the format the table is read from), `error` (the words), `shared` (the
other tables that read the same file) and `warnings`. Cases: (1) every data file the shipped recipes of `testing/recipes` list (each file offered to its own
table) and the `example_data.tsv` of every Gallery example (offered to every table of the example); (2) the encoding and fault fixtures on a small recipe (a good
file, the slugs for headers, a wrong header, `2023.0` in a whole-number column, a short and a long row, a quote that is never closed, an empty file, a file with
only a header, a UTF-8 byte-order mark, UTF-16 and UTF-32 with and without a mark, Windows-1252 and a byte that no reading takes, a NUL byte, the suffixes `.csv`,
`.xlsx`, `.txt` and `.parquet`, a Parquet file for a table read from text and a text file for a table read from Parquet, a broken Parquet file, no table and a
table the recipe does not have, two files for one table, two files for tables that read one file, a file one of the tables that read it cannot read); (3) the
metadata: a repeated id (identical rows and rows that differ), ids that differ by spaces, a missing id, the repeat in a table that reads the metadata file; and
the metadata update of a session (an identical file, a file that adds information, a new id, an id that leaves, an id of the data the file does not describe,
a repeat, new main data in the same Apply). Nothing of the shipped files is written: each is copied to a temporary folder first.

Run:
  PYTHONPATH=. ./.venv/bin/python app/tests/data_import_verdicts.py --out tmpAI/tl6/verdicts.json
  PYTHONPATH=. ./.venv/bin/python app/tests/data_import_verdicts.py --check app/tests/golden/data_import_verdicts.json
  (both print what differs and exit 1 on a difference; `--help` says the rest)

# @deps
# provides: function:record, function:compare
# consumes: app/modules/data_import_check.py (check_candidates, Candidate), app/modules/orchestrator.py (DataOrchestrator), app/modules/gallery_examples.py (stage_example), app/tests/test_data_import_check.py (World), app/tests/test_metadata_update.py (World), app/tests/test_metadata_duplicate_ids.py (make)
# consumed_by: app/tests/test_file_check.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md (2.2, 7), .claude/knowledge/decision_ledger.md (D-1137, D-1162)
# @end_deps
"""
import argparse
import contextlib
import io
import json
import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import polars as pl

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
GALLERY = ROOT / "assets" / "gallery_data"
FLAGS = (False, True)       # TEST_LAB offered: the words of a file that is not UTF-8 differ with it, nothing else


def _verdict_record(verdict: Any, tmp: str) -> dict:
    return {"ok": verdict.ok, "kind": verdict.kind, "error": verdict.error.replace(tmp, "<tmp>"), "shared": list(verdict.shared), "warnings": list(verdict.warnings)}


def _run(out: Dict[str, dict], key: str, orchestrator: Any, recipe_id: str, candidates: list, tmp: str) -> None:
    from app.modules.data_import_check import check_candidates
    for offered in FLAGS:
        with contextlib.redirect_stdout(io.StringIO()):
            verdicts = check_candidates(orchestrator, recipe_id, candidates, offered)
        for index, verdict in enumerate(verdicts):
            out[f"{key}#{index}|test_lab={offered}"] = _verdict_record(verdict, tmp)


def _shipped(out: Dict[str, dict], work: Path) -> None:
    """Every data file the shipped recipes list, each offered to its own table; the example data of every Gallery example, offered to every table of it."""
    import yaml
    from app.modules.data_import_check import Candidate
    from app.modules.gallery_examples import stage_example
    from app.modules.orchestrator import DataOrchestrator
    from utils.example_data import is_example_data_file, read_example_data
    from utils.table_keys import clear_data_analysis_recipe_cache
    drop = work / "drop"
    drop.mkdir()
    for recipe in sorted(p for p in RECIPES.rglob("*.yaml") if not is_example_data_file(p)):
        listing = recipe.with_name(f"{recipe.stem}.data.yaml")
        if not listing.is_file():
            continue
        clear_data_analysis_recipe_cache()
        orchestrator = DataOrchestrator(recipe.parent, example_base=ROOT)
        entries = yaml.safe_load(listing.read_text(encoding="utf-8")).get("tables") or {}
        for table, entry in sorted(entries.items()):
            source = (recipe.parent / str((entry or {}).get("path", ""))).resolve()
            if not source.is_file():
                continue
            copy = drop / f"{len(list(drop.iterdir()))}_{source.name}"
            shutil.copyfile(source, copy)
            _run(out, f"shipped:{recipe.relative_to(RECIPES)}:{table}:{source.name}", orchestrator, recipe.stem, [Candidate(source.name, copy, table)], str(work))
    for example in sorted(p for p in GALLERY.iterdir() if (p / "data_analysis_recipe.yaml").is_file()):
        clear_data_analysis_recipe_cache()
        recipe_path, base = stage_example(example, work / "gallery" / example.name)
        orchestrator = DataOrchestrator(recipe_path.parent, example_base=base)
        raw = yaml.safe_load(recipe_path.read_text(encoding="utf-8")) or {}
        tables = [*(raw.get("data_schemas") or {}), *(["metadata_schema"] if raw.get("metadata_schema") else [])]
        for table in tables:
            copy = drop / f"{len(list(drop.iterdir()))}_example_data.tsv"
            shutil.copyfile(example / "example_data.tsv", copy)
            _run(out, f"gallery:{example.name}:{table}", orchestrator, recipe_path.stem, [Candidate("example_data.tsv", copy, table)], str(work))


def _fixtures(out: Dict[str, dict], work: Path) -> None:
    """The encoding and fault fixtures, on the small recipe `tiny` of `test_data_import_check.World`."""
    from app.tests.test_data_import_check import T_OWN, T_SLUGS, U_OK, U_OK_INT, World
    tmp = str(work)
    text = T_OWN.encode()
    cp1252 = "Sample ID\tCountry\tYear\ns1\tNorge\t2020\ns2\tTromsø\t2021\n".encode("cp1252")
    cases: List[Tuple[str, str, Any, str]] = [
        ("good", "T.tsv", T_OWN, "T"), ("slugs", "T.tsv", T_SLUGS, "T"), ("wrong_header", "T.tsv", "Sample ID\tCountry\nS1\tNO\n", "T"),
        ("extra_column", "T.tsv", "Sample ID\tCountry\tYear\tExtra\ns1\tNO\t2020\tx\n", "T"),
        ("decimal_in_int", "T.tsv", "Sample ID\tCountry\tYear\ns1\tNO\t2023.0\n", "T"), ("text_in_int", "T.tsv", "Sample ID\tCountry\tYear\ns1\tNO\tabc\n", "T"),
        ("short_row", "T.tsv", "Sample ID\tCountry\tYear\ns1\tNO\t2020\ns2\tSE\n", "T"), ("long_row", "T.tsv", "Sample ID\tCountry\tYear\ns1\tNO\t2020\ts2\textra\n", "T"),
        ("open_quote", "T.tsv", 'Sample ID\tCountry\tYear\ns1\t"NO\t2020\ns2\tSE\t2021\n', "T"), ("empty", "T.tsv", "", "T"), ("header_only", "T.tsv", "Sample ID\tCountry\tYear\n", "T"),
        ("crlf", "T.tsv", T_OWN.replace("\n", "\r\n"), "T"), ("no_final_newline", "T.tsv", T_OWN.rstrip("\n"), "T"),
        ("utf8_bom", "T.tsv", b"\xef\xbb\xbf" + text, "T"), ("utf16_bom", "T.tsv", T_OWN.encode("utf-16"), "T"), ("utf16le_nobom", "T.tsv", T_OWN.encode("utf-16-le"), "T"),
        ("utf16be_nobom", "T.tsv", T_OWN.encode("utf-16-be"), "T"), ("utf32_bom", "T.tsv", T_OWN.encode("utf-32"), "T"), ("cp1252", "T.tsv", cp1252, "T"),
        ("latin1_bytes", "T.tsv", b"Sample ID\tCountry\tYear\ns1\t\xe9\x81\x8d\t2020\n", "T"), ("nul_byte", "T.tsv", b"Sample ID\tCountry\tYear\ns1\tN\x00O\t2020\n", "T"),
        ("csv_name", "T.csv", T_OWN, "T"), ("xlsx_name", "T.xlsx", b"PK\x03\x04", "T"), ("xls_name", "T.xls", b"\xd0\xcf\x11\xe0", "T"), ("txt_name", "T.txt", T_OWN, "T"),
        ("upper_suffix", "T.TSV", T_OWN, "T"), ("no_suffix", "T", T_OWN, "T"), ("parquet_name", "T.parquet", b"PAR1", "T"),
        ("no_table", "T.tsv", T_OWN, ""), ("unknown_table", "T.tsv", T_OWN, "Nope"), ("u_good", "U.tsv", U_OK, "U"), ("u_decimal_ok", "U.tsv", "id\tvalue\nu1\t1.5\n", "U"),
        ("u_text_in_float", "U.tsv", "id\tvalue\nu1\tx\n", "U"), ("w_text", "W.tsv", "id\nw1\n", "W"), ("w_short", "W.tsv", "id\nw1\nw2\textra\n", "W"),
    ]
    world = World(work / "tiny_text")
    for name, file_name, content, table in cases:
        _run(out, f"fixture:{name}", world.orch, "tiny", [world.upload(file_name, content, table)], tmp)
    _run(out, "fixture:two_for_one_table", world.orch, "tiny", [world.upload("T.tsv", T_OWN, "T"), world.upload("T2.tsv", T_OWN, "T")], tmp)
    _run(out, "fixture:two_tables_at_once", world.orch, "tiny", [world.upload("T.tsv", T_OWN, "T"), world.upload("U.tsv", U_OK, "U")], tmp)
    _run(out, "fixture:one_bad_one_good", world.orch, "tiny", [world.upload("T.tsv", T_SLUGS, "T"), world.upload("U.tsv", U_OK, "U")], tmp)
    parquet = World(work / "tiny_parquet", w_parquet=True)
    good_parquet = work / "good.parquet"
    pl.DataFrame({"id": ["a", "b"]}).write_parquet(good_parquet)
    for name, file_name, content, table in [("parquet_for_parquet_table", "W.parquet", good_parquet.read_bytes(), "W"), ("tsv_for_parquet_table", "W.tsv", "id\nw\n", "W"),
                                            ("broken_parquet", "W.parquet", b"PAR1 not parquet", "W"), ("parquet_wrong_column", "W.parquet", None, "W")]:
        if content is None:
            other = work / "other.parquet"
            pl.DataFrame({"x": ["a"]}).write_parquet(other)
            content = other.read_bytes()
        _run(out, f"fixture:{name}", parquet.orch, "tiny", [parquet.upload(file_name, content, table)], tmp)
    shared = World(work / "tiny_shared", shared=True)
    for name, content, table in [("shared_decimal", U_OK, "U"), ("shared_whole", U_OK_INT, "U"), ("shared_via_s", U_OK, "S")]:
        _run(out, f"fixture:{name}", shared.orch, "tiny", [shared.upload("U.tsv", content, table)], tmp)
    _run(out, "fixture:shared_two_files", shared.orch, "tiny", [shared.upload("U.tsv", U_OK_INT, "U"), shared.upload("S.tsv", U_OK_INT, "S")], tmp)


def _metadata(out: Dict[str, dict], work: Path) -> None:
    from app.modules.data_import_check import Candidate
    from app.modules.orchestrator import DataOrchestrator
    from app.tests import test_metadata_duplicate_ids as dup
    from app.tests.test_metadata_update import META, World as UpdateWorld
    tmp = str(work)
    repeats = {"identical": "sample_id\tyear\ns1\t1\ns2\t2\ns1\t1\ns2\t9\n", "spaces": "sample_id\tyear\ns1\t1\n s1 \t1\n", "missing_id": "sample_id\tyear\n\t1\n\t2\ns1\t3\n\ns1\t3\n",
               "clean": "sample_id\tyear\ns1\t1\ns2\t2\n", "header_only": "sample_id\tyear\n"}
    for name, meta in repeats.items():
        for strip in (False, True):
            for twin in (False, True):
                folder = work / f"dup_{name}_{int(strip)}_{int(twin)}"
                folder.mkdir()
                dup.make(folder, "sample_id\tyear\ns1\t1\n", strip=strip, extra_table_on_meta_file=twin)
                path = folder / f"up_{name}.tsv"
                path.write_text(meta)
                orchestrator = DataOrchestrator(folder, example_base=folder)
                for table in ("metadata_schema", "A") + (("B",) if twin else ()):
                    _run(out, f"metadata:{name}:strip={strip}:twin={twin}:{table}", orchestrator, "w", [Candidate("meta.tsv", path, table)], tmp)
    update = UpdateWorld(work / "update")
    without = lambda ids: "".join(line for line in META.splitlines(keepends=True) if not line.startswith(ids))     # noqa: E731
    metas = {"identical": META, "adds_information": META.replace("s3\tNO\t2003", "s3\tFI\t2003"), "new_id": META + "s9\tNO\t2009\n", "leaving_id": without("s4"),
             "not_described": without("s3"), "repeat": META + "s1\tNO\t2001\n", "wrong_header": "sample_id\tcountry\ns1\tNO\n", "text_year": META.replace("2002", "x")}
    for name, meta in metas.items():
        _run(out, f"update:{name}", update.orch, "w", [update.upload(meta)], tmp)
    _run(out, "update:data_as_metadata", update.orch, "w", [update.upload(META, ds_id="A", name="A.tsv")], tmp)
    _run(out, "update:new_main_data", update.orch, "w", [update.upload("sample_id\tvalue\ns7\t1\ns8\t2\n", ds_id="A", name="A.tsv"),
                                                          update.upload("sample_id\tcountry\tyear\ns7\tNO\t2001\ns8\tSE\t2002\n")], tmp)


def record() -> Dict[str, dict]:
    """The verdicts of Data Import on the shipped data files and the fixtures, as `{case|test_lab=flag: {ok, kind, error, shared, warnings}}`."""
    from utils.table_keys import clear_data_analysis_recipe_cache
    out: Dict[str, dict] = {}
    with tempfile.TemporaryDirectory(prefix="spv_verdicts_") as work_name:
        work = Path(work_name).resolve()
        for part in (_shipped, _fixtures, _metadata):
            clear_data_analysis_recipe_cache()
            sub = work / part.__name__.strip("_")
            sub.mkdir()
            part(out, sub)
    return out


def compare(recorded: Dict[str, dict], now: Dict[str, dict]) -> List[str]:
    """Plain lines for every case that differs, is missing or is new; empty when the two recordings are equal."""
    lines = [f"missing now: {key}" for key in sorted(set(recorded) - set(now))] + [f"new now: {key}" for key in sorted(set(now) - set(recorded))]
    for key in sorted(set(recorded) & set(now)):
        if recorded[key] != now[key]:
            lines.append(f"differs: {key}\n  was: {recorded[key]}\n  now: {now[key]}")
    return lines


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("Run:")[0].strip(), formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", help="write the recording of the verdicts now to this file (a new file; its folder must exist)")
    parser.add_argument("--check", help="compare the verdicts now with this recording; print what differs and exit 1 on a difference")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if not args.out and not args.check:
        parser.error("give --out or --check")
    now = record()
    if args.out:
        Path(args.out).write_text(json.dumps(now, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{len(now)} verdicts recorded in {args.out}")
    if args.check:
        differences = compare(json.loads(Path(args.check).read_text(encoding="utf-8")), now)
        print("\n".join(differences) if differences else f"all {len(now)} verdicts equal")
        return 1 if differences else 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
