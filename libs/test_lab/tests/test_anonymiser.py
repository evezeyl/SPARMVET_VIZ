"""Tests of the Anonymiser (TL-ANON-1, extended in TL8: design round4 section 9 and 13; D-1147, D-1187, D-1194)."""
import hashlib
import hmac

import yaml
import polars as pl
import pytest
from pathlib import Path

from test_lab import anonymiser as anonymiser_mod
from test_lab.change_tables import CHANGE_COLUMNS, ID_CHANGE_COLUMNS
from test_lab.anonymiser import (
    PSEUDONYMISATION_WORDS,
    Anonymiser,
    CodeCollision,
    FormatRefused,
    MappingRefused,
    MissingId,
    read_mapping_file,
)


@pytest.fixture
def metadata_tsv(tmp_path):
    tsv = tmp_path / "metadata.tsv"
    tsv.write_text(
        "sample_id\tname\taddress\tspecies\n"
        "S001\tJane Doe\tOslo\tE. coli\n"
        "S002\tOla Nordmann\tBergen\tS. aureus\n"
        "S003\tKari Nordmann\tTromso\tE. coli\n"
    )
    return tsv


@pytest.fixture
def results_tsv(tmp_path):
    tsv = tmp_path / "results.tsv"
    tsv.write_text(
        "sample_id\tgene\tidentity\n"
        "S001\tblaTEM\t99.5\n"
        "S002\taac6\t98.0\n"
        "S003\tblaTEM\t97.2\n"
    )
    return tsv


class TestAnonymiseSingleFile:
    """Verify single-file anonymisation output."""

    def test_ids_replaced_not_original(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(metadata_tsv, id_column="sample_id")
        assert "sample_id" not in anon_df.columns
        assert "anon_sample_id" in anon_df.columns
        for val in ("S001", "S002", "S003"):
            assert val not in anon_df["anon_sample_id"].to_list()

    def test_personal_cols_stripped_from_output(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            personal_columns=["name", "address"],
        )
        assert "name" not in anon_df.columns
        assert "address" not in anon_df.columns
        assert "species" in anon_df.columns

    def test_personal_cols_present_in_mapping(self, metadata_tsv):
        _, mapping_df = Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            personal_columns=["name", "address"],
        )
        assert "name" in mapping_df.columns
        assert "address" in mapping_df.columns
        assert "original_sample_id" in mapping_df.columns
        assert "anon_sample_id" in mapping_df.columns

    def test_roundtrip_via_join(self, metadata_tsv):
        anon_df, mapping_df = Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            personal_columns=["name", "address"],
        )
        restored = anon_df.join(
            mapping_df.select(["original_sample_id", "anon_sample_id"]),
            on="anon_sample_id",
            how="inner",
        )
        assert set(restored["original_sample_id"].to_list()) == {"S001", "S002", "S003"}

    def test_sequential_pattern_default(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(metadata_tsv, id_column="sample_id")
        anon_ids = anon_df["anon_sample_id"].to_list()
        assert all(v.startswith("ANON_") for v in anon_ids)

    def test_hash_pattern(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(
            metadata_tsv, id_column="sample_id", pattern="hash"
        )
        anon_ids = anon_df["anon_sample_id"].to_list()
        assert all(v.startswith("ANON_") for v in anon_ids)
        assert len(set(anon_ids)) == 3

    def test_custom_pattern(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            pattern="SUBJ_{:05d}",
        )
        anon_ids = sorted(anon_df["anon_sample_id"].to_list())
        assert all(v.startswith("SUBJ_") for v in anon_ids)

    def test_custom_prefix(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            pattern="sequential",
            prefix="PATIENT",
        )
        anon_ids = anon_df["anon_sample_id"].to_list()
        assert all(v.startswith("PATIENT_") for v in anon_ids)

    def test_row_count_preserved(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(metadata_tsv, id_column="sample_id")
        assert anon_df.height == 3

    def test_non_id_cols_preserved(self, metadata_tsv):
        anon_df, _ = Anonymiser().anonymise(metadata_tsv, id_column="sample_id")
        assert "species" in anon_df.columns
        species = set(anon_df["species"].to_list())
        assert species == {"E. coli", "S. aureus"}


class TestAnonymiseBatch:
    """Verify multi-file consistency: same original_id → same anon_id."""

    def test_same_id_same_anon_across_files(self, metadata_tsv, results_tsv):
        result = Anonymiser().anonymise_batch(
            [metadata_tsv, results_tsv],
            id_column="sample_id",
        )
        meta_anon = dict(
            zip(
                result["mapping"]["anon_sample_id"].to_list(),
                result["mapping"]["original_sample_id"].to_list(),
            )
        )
        res_anon_ids = set(result["results.tsv"]["anon_sample_id"].to_list())
        meta_anon_ids = set(result["metadata.tsv"]["anon_sample_id"].to_list())
        assert res_anon_ids == meta_anon_ids
        # same set of ids is not enough: each anon id must lead back to the SAME original id in both files
        assert [meta_anon[a] for a in result["metadata.tsv"]["anon_sample_id"].to_list()] == ["S001", "S002", "S003"]
        assert [meta_anon[a] for a in result["results.tsv"]["anon_sample_id"].to_list()] == ["S001", "S002", "S003"]

    def test_all_files_in_result(self, metadata_tsv, results_tsv):
        result = Anonymiser().anonymise_batch(
            [metadata_tsv, results_tsv],
            id_column="sample_id",
        )
        assert "metadata.tsv" in result
        assert "results.tsv" in result
        assert "mapping" in result

    def test_mapping_covers_all_ids(self, metadata_tsv, results_tsv):
        result = Anonymiser().anonymise_batch(
            [metadata_tsv, results_tsv],
            id_column="sample_id",
        )
        original_ids = set(result["mapping"]["original_sample_id"].to_list())
        assert original_ids == {"S001", "S002", "S003"}

    def test_personal_cols_stripped_in_batch(self, metadata_tsv, results_tsv):
        result = Anonymiser().anonymise_batch(
            [metadata_tsv, results_tsv],
            id_column="sample_id",
            personal_columns=["name", "address"],
        )
        assert "name" not in result["metadata.tsv"].columns
        assert "name" in result["mapping"].columns

    def test_batch_config_returned(self, metadata_tsv, results_tsv):
        result = Anonymiser().anonymise_batch(
            [metadata_tsv, results_tsv],
            id_column="sample_id",
        )
        cfg = result["config"]
        assert "id_column" in cfg
        assert "files_anonymised" in cfg
        assert len(cfg["files_anonymised"]) == 2


class TestOutputFiles:
    """Verify written file structure and YAML audit record."""

    def test_writes_anonymised_tsv(self, metadata_tsv, tmp_path):
        Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            out_dir=tmp_path / "out",
        )
        assert (tmp_path / "out" / "anonymised_metadata.tsv").exists()

    def test_writes_mapping_tsv(self, metadata_tsv, tmp_path):
        Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            out_dir=tmp_path / "out",
        )
        assert (tmp_path / "out" / "mapping_sample_id.tsv").exists()

    def test_writes_config_yaml(self, metadata_tsv, tmp_path):
        Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            out_dir=tmp_path / "out",
        )
        assert (tmp_path / "out" / "anonymisation_config.yaml").exists()

    def test_config_yaml_not_pipeline_data_analysis_recipe(self, metadata_tsv, tmp_path):
        Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            out_dir=tmp_path / "out",
        )
        config_path = tmp_path / "out" / "anonymisation_config.yaml"
        content = config_path.read_text()
        assert "NOT a pipeline data analysis recipe" in content
        data = yaml.safe_load(content)
        assert "anonymisation_config" in data
        assert "id" not in data

    def test_config_yaml_records_columns(self, metadata_tsv, tmp_path):
        Anonymiser().anonymise(
            metadata_tsv,
            id_column="sample_id",
            personal_columns=["name", "address"],
            out_dir=tmp_path / "out",
        )
        data = yaml.safe_load((tmp_path / "out" / "anonymisation_config.yaml").read_text())
        cfg = data["anonymisation_config"]
        assert cfg["id_column"] == "sample_id"
        assert "name" in cfg["personal_columns"]
        assert "address" in cfg["personal_columns"]

    def test_batch_writes_all_anonymised_files(self, metadata_tsv, results_tsv, tmp_path):
        Anonymiser().anonymise_batch(
            [metadata_tsv, results_tsv],
            id_column="sample_id",
            out_dir=tmp_path / "out",
        )
        assert (tmp_path / "out" / "anonymised_metadata.tsv").exists()
        assert (tmp_path / "out" / "anonymised_results.tsv").exists()
        assert (tmp_path / "out" / "mapping_sample_id.tsv").exists()
        assert (tmp_path / "out" / "anonymisation_config.yaml").exists()


# ---------------------------------------------------------------------------------------------------------------------------------
# TL8: sorted codes, the missing id, one mapping, the words, the keyed hash, the format refusal, "Put the real ids back"
# ---------------------------------------------------------------------------------------------------------------------------------

def _write(path, header, rows):
    path.write_text("\n".join(["\t".join(header)] + ["\t".join(r) for r in rows]) + "\n", encoding="utf-8")
    return path


class TestSortedCodes:
    def test_order_of_rows_does_not_change_codes(self, tmp_path):
        a = _write(tmp_path / "a.tsv", ["sample_id", "x"], [["S3", "1"], ["S1", "2"], ["S2", "3"]])
        b = _write(tmp_path / "b.tsv", ["sample_id", "x"], [["S2", "3"], ["S3", "1"], ["S1", "2"]])
        _, ma = Anonymiser().anonymise(a, id_column="sample_id")
        _, mb = Anonymiser().anonymise(b, id_column="sample_id")
        code = lambda m: dict(zip(m["original_sample_id"], m["anon_sample_id"]))
        assert code(ma) == code(mb) == {"S1": "ANON_0001", "S2": "ANON_0002", "S3": "ANON_0003"}

    def test_batch_codes_follow_sorted_union_not_file_order(self, tmp_path):
        a = _write(tmp_path / "a.tsv", ["sample_id"], [["S9"], ["S2"]])
        b = _write(tmp_path / "b.tsv", ["sample_id"], [["S5"]])
        r1 = Anonymiser().anonymise_batch([a, b], id_column="sample_id")
        r2 = Anonymiser().anonymise_batch([b, a], id_column="sample_id")
        assert dict(zip(r1["mapping"]["original_sample_id"], r1["mapping"]["anon_sample_id"])) == \
            dict(zip(r2["mapping"]["original_sample_id"], r2["mapping"]["anon_sample_id"]))
        assert r1["a.tsv"]["anon_sample_id"].to_list() == ["ANON_0003", "ANON_0001"]

    def test_existing_mapping_keeps_codes_and_new_ids_come_after_in_sorted_order(self, tmp_path):
        f = _write(tmp_path / "f.tsv", ["sample_id"], [["S1"], ["Z"], ["A"]])
        existing = {"S1": "ANON_0001"}
        Anonymiser().anonymise(f, id_column="sample_id", existing_mapping=existing)
        assert existing == {"S1": "ANON_0001", "A": "ANON_0002", "Z": "ANON_0003"}


class TestHashExistingMappingNeedsKey:
    def test_hash_with_existing_mapping_and_no_mapping_file_is_refused_before_writing(self, tmp_path):
        f = _write(tmp_path / "f.tsv", ["sample_id"], [["S1"], ["S2"]])
        existing = {"S1": "abcdef123456"}
        with pytest.raises(MappingRefused, match="mapping file"):
            Anonymiser().anonymise(f, id_column="sample_id", pattern="hash", existing_mapping=existing, out_dir=tmp_path / "out")
        assert existing == {"S1": "abcdef123456"}
        assert not (tmp_path / "out").exists() or not list((tmp_path / "out").iterdir())

    def test_sequential_with_existing_mapping_still_works(self, tmp_path):
        f = _write(tmp_path / "f.tsv", ["sample_id"], [["S1"], ["S2"]])
        Anonymiser().anonymise(f, id_column="sample_id", existing_mapping={"S1": "ANON_0001"})


class TestMissingId:
    def test_empty_id_is_refused_with_file_and_line(self, tmp_path):
        f = _write(tmp_path / "meta.tsv", ["sample_id", "x"], [["S1", "a"], ["", "b"], ["S3", "c"]])
        with pytest.raises(MissingId) as e:
            Anonymiser().anonymise(f, id_column="sample_id")
        assert (e.value.file, e.value.line) == ("meta.tsv", 3)
        assert "meta.tsv, line 3" in str(e.value)

    def test_line_is_the_file_line_after_a_quoted_line_break(self, tmp_path):
        f = tmp_path / "meta.tsv"
        f.write_text('sample_id\tnote\nS1\t"a\nb"\n\tz\n', encoding="utf-8")
        with pytest.raises(MissingId) as e:
            Anonymiser().anonymise(f, id_column="sample_id")
        assert e.value.line == 4

    def test_only_spaces_is_missing(self, tmp_path):
        f = _write(tmp_path / "meta.tsv", ["sample_id", "x"], [["S1", "1"], ["   ", "2"]])
        with pytest.raises(MissingId):
            Anonymiser().anonymise(f, id_column="sample_id")

    def test_batch_refuses_before_writing_anything(self, tmp_path):
        ok = _write(tmp_path / "ok.tsv", ["sample_id", "x"], [["S1", "1"]])
        bad = _write(tmp_path / "bad.tsv", ["sample_id", "x"], [["S2", "1"], ["", "2"]])
        out = tmp_path / "out"
        with pytest.raises(MissingId) as e:
            Anonymiser().anonymise_batch([ok, bad], id_column="sample_id", out_dir=out)
        assert e.value.file == "bad.tsv"
        assert not out.exists()


    def test_a_fully_empty_line_is_an_empty_row_not_a_missing_id(self, tmp_path):
        f = tmp_path / "meta.tsv"
        f.write_text("sample_id\tx\nS1\t1\n\t\n\nS2\t2\n", encoding="utf-8")
        anon, _ = Anonymiser().anonymise(f, id_column="sample_id")
        assert anon.height == 2


class TestOneMapping:
    def test_trimmed_ids_get_one_code(self, tmp_path):
        a = _write(tmp_path / "a.tsv", ["sample_id"], [["S1"]])
        b = _write(tmp_path / "b.tsv", ["sample_id"], [["S1 "], [" S2"]])
        r = Anonymiser().anonymise_batch([a, b], id_column="sample_id")
        assert r["mapping"].height == 2
        assert r["a.tsv"]["anon_sample_id"][0] == r["b.tsv"]["anon_sample_id"][0]

    def test_one_mapping_file_serves_every_file_and_joins_survive(self, tmp_path):
        a = _write(tmp_path / "a.tsv", ["sample_id", "u"], [["S2", "1"], ["S1", "2"]])
        b = _write(tmp_path / "b.tsv", ["sample_id", "v"], [["S1", "x"], ["S2", "y"]])
        r = Anonymiser().anonymise_batch([a, b], id_column="sample_id", out_dir=tmp_path / "out")
        joined = r["a.tsv"].join(r["b.tsv"], on="anon_sample_id")
        assert sorted(zip(joined["u"], joined["v"])) == [("1", "y"), ("2", "x")]
        assert len(list((tmp_path / "out").glob("mapping_*.tsv"))) == 1


class TestWords:
    def test_config_carries_the_pseudonymisation_note_and_never_says_anonymous(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], [["S1"]])
        Anonymiser().anonymise(f, id_column="sample_id", out_dir=tmp_path / "o")
        cfg = (tmp_path / "o" / "anonymisation_config.yaml").read_text()
        assert PSEUDONYMISATION_WORDS in yaml.safe_load(cfg)["anonymisation_config"]["note"]
        assert "whoever has the mapping file" in PSEUDONYMISATION_WORDS
        assert "dates, places or rare values" in PSEUDONYMISATION_WORDS

    def test_mapping_file_starts_with_its_words(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], [["S1"]])
        Anonymiser().anonymise(f, id_column="sample_id", out_dir=tmp_path / "o")
        first = (tmp_path / "o" / "mapping_sample_id.tsv").read_text().splitlines()[0]
        assert first == "# This file links the codes back to the real ids. Keep it apart from the data you share."


class TestKeyedHash:
    IDS = [["S1"], ["S2"], ["S3"]]

    def _run(self, tmp_path, name, **kw):
        f = _write(tmp_path / f"{name}.tsv", ["sample_id"], self.IDS)
        a = Anonymiser()
        anon, m = a.anonymise(f, id_column="sample_id", pattern="hash", out_dir=tmp_path / name, **kw)
        return a, anon, m, tmp_path / name / "mapping_sample_id.tsv"

    def test_code_has_twelve_hex_characters(self, tmp_path):
        _, anon, _, _ = self._run(tmp_path, "r1")
        for c in anon["anon_sample_id"]:
            prefix, digest = c.split("_")
            assert prefix == "ANON" and len(digest) == 12 and int(digest, 16) >= 0

    def test_two_runs_give_different_codes(self, tmp_path):
        _, a1, _, _ = self._run(tmp_path, "r1")
        _, a2, _, _ = self._run(tmp_path, "r2")
        assert a1["anon_sample_id"].to_list() != a2["anon_sample_id"].to_list()

    def test_candidate_list_cannot_recompute_codes_without_the_secret(self, tmp_path):
        _, anon, _, _ = self._run(tmp_path, "r1")
        plain = [hashlib.sha256(i[0].encode()).hexdigest()[:12].upper() for i in self.IDS]
        assert not set(plain) & {c.split("_")[1] for c in anon["anon_sample_id"]}

    def test_codes_are_a_hmac_of_the_id_with_the_secret_of_the_mapping_file(self, tmp_path):
        _, anon, _, mp = self._run(tmp_path, "r1")
        _, secret = read_mapping_file(mp)
        want = ["ANON_" + hmac.new(bytes.fromhex(secret), i[0].encode(), hashlib.sha256).hexdigest()[:12].upper() for i in self.IDS]
        assert anon["anon_sample_id"].to_list() == want

    def test_same_codes_only_when_the_mapping_file_is_given_back(self, tmp_path):
        _, a1, _, mp = self._run(tmp_path, "r1")
        _, a2, _, _ = self._run(tmp_path, "r2", mapping_file=mp)
        assert a1["anon_sample_id"].to_list() == a2["anon_sample_id"].to_list()

    def test_new_id_gets_a_code_under_the_same_secret_when_the_file_is_given_back(self, tmp_path):
        _, _, _, mp = self._run(tmp_path, "r1")
        f = _write(tmp_path / "more.tsv", ["sample_id"], self.IDS + [["S4"]])
        a = Anonymiser()
        a.anonymise(f, id_column="sample_id", pattern="hash", mapping_file=mp, out_dir=tmp_path / "r3")
        _, s1 = read_mapping_file(mp)
        _, s3 = read_mapping_file(tmp_path / "r3" / "mapping_sample_id.tsv")
        assert s1 == s3

    def test_secret_is_only_in_the_mapping_file(self, tmp_path):
        _, _, _, mp = self._run(tmp_path, "r1")
        _, secret = read_mapping_file(mp)
        assert secret and len(secret) == 64
        found = [p.name for p in (tmp_path / "r1").iterdir() if secret in p.read_text()]
        assert found == ["mapping_sample_id.tsv"]

    def test_batch_result_config_holds_no_secret(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], self.IDS)
        r = Anonymiser().anonymise_batch([f], id_column="sample_id", pattern="hash")
        _, secret = read_mapping_file_text(r["mapping_text"], tmp_path)
        assert secret not in repr(r["config"]) and secret not in repr(r["a.tsv"].rows())

    def test_mapping_file_without_secret_cannot_be_reused_for_hash(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], self.IDS)
        Anonymiser().anonymise(f, id_column="sample_id", out_dir=tmp_path / "seq")
        with pytest.raises(MappingRefused):
            Anonymiser().anonymise(f, id_column="sample_id", pattern="hash", mapping_file=tmp_path / "seq" / "mapping_sample_id.tsv")

    def test_sequential_mapping_has_no_secret(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], self.IDS)
        Anonymiser().anonymise(f, id_column="sample_id", out_dir=tmp_path / "seq")
        assert read_mapping_file(tmp_path / "seq" / "mapping_sample_id.tsv")[1] is None

    def test_colliding_codes_stop_the_run_naming_both_ids(self, tmp_path, monkeypatch):
        monkeypatch.setattr(anonymiser_mod, "_HASH_LEN", 0)
        f = _write(tmp_path / "a.tsv", ["sample_id"], self.IDS)
        with pytest.raises(CodeCollision) as e:
            Anonymiser().anonymise(f, id_column="sample_id", pattern="hash")
        assert {e.value.first, e.value.second} <= {"S1", "S2", "S3"} and e.value.first != e.value.second
        assert "S1" in str(e.value)

    def test_custom_format_without_counter_collides(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], self.IDS)
        with pytest.raises(CodeCollision):
            Anonymiser().anonymise(f, id_column="sample_id", pattern="FIXED")


class TestCustomFormat:
    @pytest.mark.parametrize("fmt", ["ANON_{original}", "{original}_x", "{original!s}", "X{original:>5}"])
    def test_original_in_the_format_is_refused(self, tmp_path, fmt):
        f = _write(tmp_path / "a.tsv", ["sample_id"], [["S1"]])
        with pytest.raises(FormatRefused, match="This format writes the real id into the code"):
            Anonymiser().anonymise(f, id_column="sample_id", pattern=fmt)

    def test_refused_before_anything_is_written(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], [["S1"]])
        with pytest.raises(FormatRefused):
            Anonymiser().anonymise(f, id_column="sample_id", pattern="{original}", out_dir=tmp_path / "o")
        assert not (tmp_path / "o").exists()

    def test_counter_forms_stay(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], [["S1"], ["S2"]])
        a, _ = Anonymiser().anonymise(f, id_column="sample_id", pattern="P{i}")
        b, _ = Anonymiser().anonymise(f, id_column="sample_id", pattern="P{i:03d}")
        c, _ = Anonymiser().anonymise(f, id_column="sample_id", pattern="P{:03d}")
        assert a["anon_sample_id"].to_list() == ["P1", "P2"]
        assert b["anon_sample_id"].to_list() == c["anon_sample_id"].to_list() == ["P001", "P002"]

    def test_unknown_field_is_refused_in_plain_words(self, tmp_path):
        f = _write(tmp_path / "a.tsv", ["sample_id"], [["S1"]])
        with pytest.raises(FormatRefused, match="cannot be used"):
            Anonymiser().anonymise(f, id_column="sample_id", pattern="{name}")


def test_anonymise_trims_only_the_id_not_other_cells(tmp_path):
    f = tmp_path / "t.tsv"
    f.write_text("sample_id\tnote\nS1 \t padded \n", encoding="utf-8")
    r = Anonymiser().anonymise(f, id_column="sample_id", out_dir=tmp_path / "o")
    assert (tmp_path / "o" / "anonymised_t.tsv").read_text(encoding="utf-8").split("\n")[1].endswith("\t padded ")


class TestPutTheRealIdsBack:
    def _make(self, tmp_path):
        a = _write(tmp_path / "meta.tsv", ["sample_id", "species"], [["S2", "b"], ["S1", "a"]])
        b = _write(tmp_path / "amr.tsv", ["sample_id", "gene"], [["S1", "g1"], ["S2", "g2"], ["S1", "g3"]])
        out = tmp_path / "anon"
        Anonymiser().anonymise_batch([a, b], id_column="sample_id", out_dir=out, pattern="hash")
        return out

    def test_roundtrip_gives_back_the_original_files(self, tmp_path):
        out = self._make(tmp_path)
        r = Anonymiser().restore_ids([out / "anonymised_meta.tsv", out / "anonymised_amr.tsv"], out / "mapping_sample_id.tsv", out_dir=tmp_path / "back")
        assert r.items == ()
        assert r.frames["restored_amr.tsv"].columns == ["sample_id", "gene"]
        assert r.frames["restored_amr.tsv"]["sample_id"].to_list() == ["S1", "S2", "S1"]
        assert r.frames["restored_meta.tsv"].rows() == [("S2", "b"), ("S1", "a")] or r.frames["restored_meta.tsv"].select(["sample_id", "species"]).rows() == [("S2", "b"), ("S1", "a")]
        assert (tmp_path / "back" / "restored_amr.tsv").read_text() == "sample_id\tgene\nS1\tg1\nS2\tg2\nS1\tg3\n"

    def test_change_tables(self, tmp_path):
        out = self._make(tmp_path)
        r = Anonymiser().restore_ids([out / "anonymised_amr.tsv"], out / "mapping_sample_id.tsv", out_dir=tmp_path / "back")
        all_ch = [dict(zip(CHANGE_COLUMNS, row)) for row in r.changes]
        assert all_ch[0]["line"] == "1" and all_ch[0]["rule"] == "code column name written as the id column name" and all_ch[0]["by"] == "user"
        ch = all_ch[1:]
        assert len(ch) == 3 and ch[0]["line"] == "2" and ch[0]["file"] == "anonymised_amr.tsv"
        assert ch[0]["column_number"] == "1" and ch[0]["column"] == "anon_sample_id" and ch[0]["line_in_copy"] == "2"
        assert ch[0]["by"] == "user" and ch[0]["decision"] == "" and ch[0]["rule"] == "code replaced by the real id"
        ids = {(x[3], x[6]) for x in r.id_changes}
        assert ids == {("S1", "2,4"), ("S2", "3")}
        ct = pl.read_csv(tmp_path / "back" / "changes.tsv", separator="\t", infer_schema_length=0)
        assert tuple(ct.columns) == CHANGE_COLUMNS
        it = pl.read_csv(tmp_path / "back" / "id_changes.tsv", separator="\t", infer_schema_length=0)
        assert tuple(it.columns) == ID_CHANGE_COLUMNS
        assert it.filter(pl.col("id_after") == "S1")["lines"].to_list() == ["2,4"]

    def test_code_not_in_the_mapping_is_an_item_and_stays(self, tmp_path):
        out = self._make(tmp_path)
        extra = _write(tmp_path / "anonymised_other.tsv", ["anon_sample_id", "v"], [["ANON_ZZZ", "1"]])
        r = Anonymiser().restore_ids([extra], out / "mapping_sample_id.tsv")
        assert [(i.code, i.lines, i.decision) for i in r.items] == [("ANON_ZZZ", (2,), None)]
        assert r.items[0].message == "This code is not in the mapping: leave it or type the id."
        assert r.frames["restored_other.tsv"]["sample_id"].to_list() == ["ANON_ZZZ"]
        assert [row[CHANGE_COLUMNS.index("rule")] for row in r.changes] == ["code column name written as the id column name"]   # only the header rename: the code stays

    def test_typed_id_replaces_an_unmapped_code_and_is_recorded(self, tmp_path):
        out = self._make(tmp_path)
        extra = _write(tmp_path / "anonymised_other.tsv", ["anon_sample_id", "v"], [["ANON_ZZZ", "1"]])
        r = Anonymiser().restore_ids([extra], out / "mapping_sample_id.tsv", typed={"ANON_ZZZ": "S9"})
        assert r.frames["restored_other.tsv"]["sample_id"].to_list() == ["S9"]
        assert r.changes[-1][CHANGE_COLUMNS.index("rule")] == "id typed by the user"
        assert r.items[0].decision == "S9"

    def test_file_not_made_with_this_mapping_is_refused(self, tmp_path):
        out = self._make(tmp_path)
        wrong = _write(tmp_path / "plain.tsv", ["sample_id"], [["S1"]])
        with pytest.raises(MappingRefused, match="anon_sample_id"):
            Anonymiser().restore_ids([wrong], out / "mapping_sample_id.tsv")

    def test_no_recipe_step_is_written_and_the_old_function_is_gone(self, tmp_path):
        assert not hasattr(Anonymiser, "build_deanon_steps")
        out = self._make(tmp_path)
        Anonymiser().restore_ids([out / "anonymised_amr.tsv"], out / "mapping_sample_id.tsv", out_dir=tmp_path / "back")
        assert sorted(p.name for p in (tmp_path / "back").iterdir()) == ["changes.tsv", "id_changes.tsv", "restored_amr.tsv"]

    def test_garbage_mapping_file_is_refused(self, tmp_path):
        out = self._make(tmp_path)
        bad = tmp_path / "bad.tsv"
        bad.write_text("# nothing\n", encoding="utf-8")
        with pytest.raises(MappingRefused):
            Anonymiser().restore_ids([out / "anonymised_amr.tsv"], bad)


def read_mapping_file_text(text, tmp_path):
    p = tmp_path / "_m.tsv"
    p.write_text(text, encoding="utf-8")
    return read_mapping_file(p)


class TestMergedPersonalColumns:
    """D-1202: the mapping keeps the personal columns of EVERY file, merged per id."""

    @staticmethod
    def _w(tmp_path, name, text):
        p = tmp_path / name
        p.write_text(text)
        return p

    def test_personal_column_only_in_second_file_is_kept(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\tx\nS1\tJane\t1\nS2\tOla\t2\n")
        b = self._w(tmp_path, "b.tsv", "sample_id\tcity\ty\nS1\tOslo\t5\nS2\tBergen\t6\n")
        c = self._w(tmp_path, "c.tsv", "sample_id\tz\nS1\t9\n")
        r = Anonymiser().anonymise_batch([a, b, c], id_column="sample_id", personal_columns=["name", "city"])
        m = r["mapping"]
        assert m["name"].to_list() == ["Jane", "Ola"]
        assert m["city"].to_list() == ["Oslo", "Bergen"]
        assert "city" not in r["b.tsv"].columns and "name" not in r["a.tsv"].columns
        assert "y" in r["b.tsv"].columns

    def test_id_in_one_file_only_has_empty_cells(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\nS1\tJane\n")
        b = self._w(tmp_path, "b.tsv", "sample_id\tcity\nS2\tOslo\n")
        m = Anonymiser().anonymise_batch([a, b], id_column="sample_id", personal_columns=["name", "city"])["mapping"]
        assert dict(zip(m["original_sample_id"], m["name"])) == {"S1": "Jane", "S2": None}
        assert dict(zip(m["original_sample_id"], m["city"])) == {"S1": None, "S2": "Oslo"}

    def test_same_column_same_value_is_one_column(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\nS1\tJane\n")
        b = self._w(tmp_path, "b.tsv", "sample_id\tname\tk\nS1\tJane\t1\nS2\tOla\t2\n")
        m = Anonymiser().anonymise_batch([a, b], id_column="sample_id", personal_columns=["name"])["mapping"]
        assert m.columns.count("name") == 1
        assert dict(zip(m["original_sample_id"], m["name"])) == {"S1": "Jane", "S2": "Ola"}

    def test_conflicting_values_refused_before_writing(self, tmp_path):
        from test_lab.anonymiser import PersonalValueConflict
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\nS1\tJane\n")
        b = self._w(tmp_path, "b.tsv", "sample_id\tname\nS1\tJanet\n")
        out = tmp_path / "out"
        with pytest.raises(PersonalValueConflict) as e:
            Anonymiser().anonymise_batch([a, b], id_column="sample_id", personal_columns=["name"], out_dir=out)
        assert e.value.id == "S1" and e.value.column == "name"
        assert "a.tsv" in str(e.value) and "b.tsv" in str(e.value)
        assert not out.exists()

    def test_empty_cell_is_no_value_not_a_conflict(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\nS1\t\n")
        b = self._w(tmp_path, "b.tsv", "sample_id\tname\nS1\tJane\n")
        m = Anonymiser().anonymise_batch([a, b], id_column="sample_id", personal_columns=["name"])["mapping"]
        assert m["name"].to_list() == ["Jane"]

    def test_dict_chooses_columns_per_file(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\tcity\nS1\tJane\tOslo\n")
        b = self._w(tmp_path, "b.tsv", "sample_id\tname\tcity\nS1\tJane\tOslo\n")
        r = Anonymiser().anonymise_batch([a, b], id_column="sample_id", personal_columns={"a.tsv": ["name"], "b.tsv": ["city"]})
        assert "name" not in r["a.tsv"].columns and "city" in r["a.tsv"].columns
        assert "city" not in r["b.tsv"].columns and "name" in r["b.tsv"].columns
        assert set(r["mapping"].columns) == {"original_sample_id", "anon_sample_id", "name", "city"}

    def test_dict_unknown_file_or_missing_column_refused(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\nS1\tJane\n")
        with pytest.raises(ValueError, match="not given"):
            Anonymiser().anonymise_batch([a], id_column="sample_id", personal_columns={"zz.tsv": ["name"]})
        with pytest.raises(ValueError, match="no column 'city'"):
            Anonymiser().anonymise_batch([a], id_column="sample_id", personal_columns={"a.tsv": ["city"]})

    def test_file_without_personal_column_and_header_only_file(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\nS1\tJane\n")
        b = self._w(tmp_path, "b.tsv", "sample_id\tgene\n")
        r = Anonymiser().anonymise_batch([a, b], id_column="sample_id", personal_columns=["name"])
        assert r["b.tsv"].height == 0
        assert r["mapping"]["name"].to_list() == ["Jane"]

    def test_originals_unchanged_and_outputs_separate(self, tmp_path):
        a = self._w(tmp_path, "a.tsv", "sample_id\tname\nS1\tJane\n")
        before = a.read_bytes()
        out = tmp_path / "out"
        Anonymiser().anonymise_batch([a], id_column="sample_id", personal_columns=["name"], out_dir=out)
        assert a.read_bytes() == before
        assert (out / "anonymised_a.tsv").exists()


class TestTwoFolders:
    """Item 347 (4): the anonymised files in one folder (to share), the mapping and the record of the run in another (to keep), a readme.md that says what is what."""

    def test_the_files_to_share_and_the_private_ones_are_apart_and_the_readme_says_so(self, metadata_tsv, tmp_path):
        out = tmp_path / "out"
        Anonymiser().anonymise(metadata_tsv, id_column="sample_id", personal_columns=["name"], out_dir=out)
        share, private = anonymiser_mod.separate_outputs(out)
        assert sorted(p.name for p in share.iterdir()) == ["anonymised_metadata.tsv"]
        assert sorted(p.name for p in private.iterdir()) == ["anonymisation_config.yaml", "mapping_sample_id.tsv"]
        assert [p.name for p in out.iterdir() if p.is_file()] == ["readme.md"]
        text = (out / "readme.md").read_text(encoding="utf-8")
        assert "Do not send the mapping file. Keep it safely." in text and "to_share" in text and "keep_private" in text
        assert anonymiser_mod.REAL_IDS_ELSEWHERE in text and "You must check the file before you share it" in text and "notes, comments" in text

    def test_no_real_id_is_left_in_the_folder_to_share(self, metadata_tsv, tmp_path):
        out = tmp_path / "out"
        Anonymiser().anonymise(metadata_tsv, id_column="sample_id", personal_columns=["name"], out_dir=out)
        share, _private = anonymiser_mod.separate_outputs(out)
        shared = "".join(p.read_text(encoding="utf-8") for p in share.iterdir())
        assert "S001" not in shared and "Jane" not in shared
        mapping = (out / anonymiser_mod.PRIVATE_FOLDER / "mapping_sample_id.tsv").read_text(encoding="utf-8")
        assert "S001" in mapping

    def test_a_batch_of_files_goes_the_same_way(self, metadata_tsv, tmp_path):
        second = tmp_path / "second.tsv"
        second.write_text("sample_id\tv\nS001\t1\nS002\t2\n", encoding="utf-8")
        out = tmp_path / "out"
        Anonymiser().anonymise_batch([metadata_tsv, second], id_column="sample_id", personal_columns=["name"], out_dir=out)
        share, private = anonymiser_mod.separate_outputs(out)
        assert sorted(p.name for p in share.iterdir()) == ["anonymised_metadata.tsv", "anonymised_second.tsv"]
        assert any(p.name.startswith("mapping_") for p in private.iterdir())
        assert not any(p.name.startswith("mapping_") for p in share.iterdir())


def test_the_words_do_not_say_that_only_the_ids_change_when_personal_columns_are_taken_out():
    from test_lab.anonymiser import README_TEXT
    for words in (PSEUDONYMISATION_WORDS, README_TEXT):
        assert "columns chosen as personal are taken out" in words


def _late_text(path: Path, sep: str) -> Path:
    """150 rows of numbers, then text in the same column: reading with type inference fails on it."""
    rows = [["007", str(i), "1.0", "01/02/2024"] for i in range(150)] + [["008", "abc", "2.50", "2024-01-01"]]
    path.write_text("".join(sep.join(r) + "\n" for r in [["id", "code", "v", "date"], *rows]), encoding="utf-8")
    return path


@pytest.mark.parametrize("name,sep", [("a.tsv", "\t"), ("a.TXT", "\t"), ("a.csv", ",")])
def test_the_column_names_are_read_from_a_file_that_holds_text_late_in_a_number_column(tmp_path, name, sep):
    assert anonymiser_mod.column_names(_late_text(tmp_path / name, sep), name) == ["id", "code", "v", "date"]


def test_the_anonymised_copy_keeps_every_value_in_its_written_form(tmp_path):
    path = _late_text(tmp_path / "a.tsv", "\t")
    anonymiser_mod.Anonymiser().anonymise(path, id_column="id", pattern="sequential", out_dir=tmp_path / "out")
    written = (tmp_path / "out" / "anonymised_a.tsv").read_text(encoding="utf-8").splitlines()
    assert [line.split("\t", 1)[1] for line in written] == [line.split("\t", 1)[1] for line in path.read_text(encoding="utf-8").splitlines()]


def test_batch_refuses_two_files_whose_names_differ_only_by_capitals(tmp_path):
    first, second = tmp_path / "one" / "Data.tsv", tmp_path / "two" / "data.tsv"
    for path in (first, second):
        path.parent.mkdir()
        path.write_text("sample_id\tv\nS1\tx\n")
    with pytest.raises(ValueError, match="one name"):
        Anonymiser().anonymise_batch([first, second], id_column="sample_id", out_dir=tmp_path / "out")
    assert not (tmp_path / "out").exists()
