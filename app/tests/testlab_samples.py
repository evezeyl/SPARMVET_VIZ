"""Invented files for the TEST_LAB screen: tests and the example set for a person to try. Nothing here is real data; every value is made in this file.

The set has what the first slice of the screen shows: a metadata file with a repeated id, a data file in Windows-1252 with semicolons and decimal commas, look-alike ids (capitals;
with and without a dash), an invisible character inside a value, a file with no id column. `write_example(folder)` writes it; `write_nothing_to_decide(folder)` writes a set with nothing to decide.

# @deps
# consumes: standard library
# consumed_by: app/tests/test_testlab_model.py, app/tests/test_testlab_screen_browser.py, app/tests/testlab_screen_app.py
# doc: .claude/design/spaces/TEST_LAB.md (section 15)
# @end_deps
"""
from __future__ import annotations

from pathlib import Path

ZERO_WIDTH = chr(0x200B)
NO_BREAK = chr(0xA0)


def metadata_text() -> str:
    rows = [("Saab", "NO", "2021"), ("Saac ", "NO", "2021"), ("Saad", "SE" + ZERO_WIDTH, "2022"), ("Saae", "SE", "2022"), ("Saaf", "DK", "2022"), ("Saag", "DK", "2023"),
            ("Saah", "NO", "2023"), ("Saah ", "NO", "2023"), ("Saai", "NO", "2023")]
    return "sample_id\tcountry\tyear\n" + "".join("\t".join(r) + "\n" for r in rows) + "\n"


def amr_text() -> str:
    rows = [("Saab", "ampicillin", "0,5", "Troms\u00f8"), ("Saac", "ampicillin", "1,5", "Oslo"), ("Saad", "ampicillin", "2,0", "Oslo"), ("Saae", "tetracycline", "0,25", "\u00c5lesund"),
            ("S-aaf", "tetracycline", "0,5", "Bergen"), ("Saag", "tetracycline", "1,0", "Bergen"), ("Saah", "ampicillin", "0,5", "Troms\u00f8"), ("saai", "ampicillin", "1,0", "A" + NO_BREAK + "B")]
    return "sample_id;drug;mic;city\n" + "".join(";".join(r) + "\n" for r in rows)


def lookup_text() -> str:
    return "code\tmeaning\nA\tampicillin\nT\ttetracycline\n"


def write_example(folder) -> dict:
    """Write the three example files into `folder` (made if missing); returns {name: path}. `metadata.tsv` is UTF-8 with a byte-order mark, `amr.csv` Windows-1252."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = {"metadata.tsv": folder / "metadata.tsv", "amr.csv": folder / "amr.csv", "lookup.tsv": folder / "lookup.tsv"}
    out["metadata.tsv"].write_bytes(b"\xef\xbb\xbf" + metadata_text().encode("utf-8"))
    out["amr.csv"].write_bytes(amr_text().encode("cp1252"))
    out["lookup.tsv"].write_bytes(lookup_text().encode("utf-8"))
    return out


def write_nothing_to_decide(folder) -> dict:
    """Two tidy files with the same ids: nothing is found, nothing is asked."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    meta = folder / "meta.tsv"
    data = folder / "data.tsv"
    meta.write_bytes("sample_id\tcountry\nSaab\tNO\nSaac\tSE\nSaad\tDK\n".encode("utf-8"))
    data.write_bytes("sample_id\tvalue\nSaab\t1\nSaac\t2\nSaad\t3\n".encode("utf-8"))
    return {"meta.tsv": meta, "data.tsv": data}
