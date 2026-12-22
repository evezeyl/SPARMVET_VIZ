"""dataset_file_hashes decides that two data files are one only by their whole content (D-1054): not the first bytes, not the size, not the name."""
from utils.table_keys import dataset_file_hashes

_HEAD = b"id\tvalue\n" + b"s1\t1\n" * 40_000     # about 240 KB: more than the first 64 KB


def test_same_first_bytes_different_content_stay_apart(tmp_path):
    a, b = tmp_path / "a.tsv", tmp_path / "b.tsv"
    a.write_bytes(_HEAD + b"s2\t2\n")
    b.write_bytes(_HEAD + b"s9\t9\nextra\n")
    h = dataset_file_hashes({"a": a, "b": b})
    assert h["a"] != h["b"]


def test_same_size_different_content_stay_apart(tmp_path):
    a, b = tmp_path / "a.tsv", tmp_path / "b.tsv"
    a.write_bytes(b"id\tv\ns1\t1\n")
    b.write_bytes(b"id\tv\ns1\t2\n")
    assert a.stat().st_size == b.stat().st_size
    h = dataset_file_hashes({"a": a, "b": b})
    assert h["a"] != h["b"]


def test_same_name_in_different_folders_different_content_stay_apart(tmp_path):
    (tmp_path / "x").mkdir()
    (tmp_path / "y").mkdir()
    a, b = tmp_path / "x" / "data.tsv", tmp_path / "y" / "data.tsv"
    a.write_bytes(b"id\tv\ns1\t1\n")
    b.write_bytes(b"id\tv\ns1\t1\ns2\t2\n")
    h = dataset_file_hashes({"a": a, "b": b})
    assert h["a"] != h["b"]


def test_identical_bytes_with_different_names_count_as_one(tmp_path):
    a, b = tmp_path / "first.tsv", tmp_path / "second_name.tsv"
    a.write_bytes(_HEAD)
    b.write_bytes(_HEAD)
    h = dataset_file_hashes({"a": a, "b": b})
    assert h["a"] == h["b"]
