"""One change table form for TEST_LAB (D-1179): the assistant and the id restore of the anonymiser write `changes.tsv` and `id_changes.tsv` through
`test_lab.change_tables`, so both have the same header; the independent applier replays the rows of a restore."""
import polars as pl
import yaml

import independent_applier
from test_lab import assistant, change_tables
from test_lab.anonymiser import Anonymiser
from test_lab.assistant import Run, Source
from test_lab.cleaning import Table
from test_lab.reading import automatic, read_text


def _make_anon(tmp_path):
    a = tmp_path / "meta.tsv"
    a.write_text("sample_id\tspecies\nS2\tb\nS1\ta\n", encoding="utf-8")
    b = tmp_path / "amr.tsv"
    b.write_text("sample_id\tgene\nS1\tg1\nS2\tg2\nS1\tg3\n", encoding="utf-8")
    out = tmp_path / "anon"
    Anonymiser().anonymise_batch([a, b], id_column="sample_id", out_dir=out, pattern="hash")
    return out


def _assistant_headers(tmp_path):
    f = tmp_path / "t.tsv"
    f.write_text("sample_id\tv\nS1\ta \nS2\tb\n", encoding="utf-8")
    run = Run([Source(f, Table(automatic(read_text(f, "utf-8", "\t")), id_column="sample_id"))], clock=lambda: "2026-12-11T10:00:00+01:00")
    out = tmp_path / "assist_out"
    run.write(out)
    return [(out / n).read_text(encoding="utf-8").split("\n")[0] for n in ("changes.tsv", "id_changes.tsv")]


def test_both_writers_have_the_same_headers(tmp_path):
    anon = _make_anon(tmp_path)
    back = tmp_path / "back"
    Anonymiser().restore_ids([anon / "anonymised_amr.tsv"], anon / "mapping_sample_id.tsv", out_dir=back)
    restore = [(back / n).read_text(encoding="utf-8").split("\n")[0] for n in ("changes.tsv", "id_changes.tsv")]
    assert restore == _assistant_headers(tmp_path)
    assert restore == ["\t".join(change_tables.CHANGE_COLUMNS), "\t".join(change_tables.ID_CHANGE_COLUMNS)]


def test_the_independent_applier_replays_the_cells_of_a_restore(tmp_path):
    anon = _make_anon(tmp_path)
    back = tmp_path / "back"
    Anonymiser().restore_ids([anon / "anonymised_amr.tsv"], anon / "mapping_sample_id.tsv", out_dir=back)
    (back / "decisions.yaml").write_text(yaml.safe_dump({"inputs": [{"table": "anonymised_amr.tsv", "file": "anonymised_amr.tsv", "kind": "text",
                                                                      "encoding": "utf-8", "separator": "tab", "copy": "replayed.tsv"}]}), encoding="utf-8")
    copies = independent_applier.apply(back, {"anonymised_amr.tsv": anon / "anonymised_amr.tsv"})
    replayed = copies["replayed.tsv"].decode("utf-8").split("\n")
    written = (back / "restored_amr.tsv").read_text(encoding="utf-8").split("\n")
    # the header of the restored copy is renamed to the id column (not a row of the change table): the cells below it must be equal
    assert replayed[1:] == written[1:] and replayed[1:] != [] and "S1" in written[1]
    ct = pl.read_csv(back / "changes.tsv", separator="\t", infer_schema_length=0)
    assert set(ct["by"].to_list()) == {"user"}
