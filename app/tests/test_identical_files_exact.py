"""Two data files count as ONE only when their whole content is equal (D-1054): the same first bytes (more than any block a reader takes at once), the same size and a different end stay two."""
from utils.table_keys import dataset_file_hashes, batch_hash_of
from app.modules.data_import_check import _sha_of_file

_PREFIX = b"id\tvalue\n" + b"s1\t1\n" * 400_000     # about 2 MB: far more than a first block of 64 KiB or 1 MiB


def _pair(tmp_path):
    a, b, c = tmp_path / "a.tsv", tmp_path / "b.tsv", tmp_path / "copy_of_a_other_name.tsv"
    a.write_bytes(_PREFIX + b"s2\t2\n")
    b.write_bytes(_PREFIX + b"s2\t3\n")      # same size, same first 2 MB, a different last byte
    c.write_bytes(a.read_bytes())
    assert a.stat().st_size == b.stat().st_size
    return a, b, c


def test_same_prefix_same_size_different_end_stay_two_files_for_the_keys(tmp_path):
    a, b, _ = _pair(tmp_path)
    h = dataset_file_hashes({"a": a, "b": b})
    assert h["a"] != h["b"]
    assert batch_hash_of(dataset_file_hashes({"x": a})) != batch_hash_of(dataset_file_hashes({"x": b}))


def test_same_prefix_same_size_different_end_stay_two_files_in_the_import_check(tmp_path):
    a, b, _ = _pair(tmp_path)
    assert _sha_of_file(a) != _sha_of_file(b)


def test_a_copy_under_another_name_is_the_same_file(tmp_path):
    a, _, c = _pair(tmp_path)
    assert dataset_file_hashes({"a": a})["a"] == dataset_file_hashes({"c": c})["c"]
    assert _sha_of_file(a) == _sha_of_file(c)
