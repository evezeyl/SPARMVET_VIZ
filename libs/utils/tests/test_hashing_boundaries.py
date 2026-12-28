"""generate_config_hash: same input, same hash (also in a new process); different input, different hash."""
import hashlib
import subprocess
import sys

from utils.hashing import generate_config_hash, get_parquet_metadata_hash


def test_known_value_of_a_simple_dict():
    assert generate_config_hash({"a": 1}) == hashlib.sha256(b'{"a": 1}').hexdigest()
    assert generate_config_hash({"a": 1}) == "f9d86028c6e0d64e225186f96acb69338b2c59764df79162107f5c4bb34d1310"


def test_key_order_does_not_change_the_hash():
    assert generate_config_hash({"a": 1, "b": 2}) == generate_config_hash({"b": 2, "a": 1})


def test_nested_key_order_does_not_change_the_hash():
    assert generate_config_hash({"x": {"a": 1, "b": 2}}) == generate_config_hash({"x": {"b": 2, "a": 1}})


def test_list_order_changes_the_hash():
    assert generate_config_hash([1, 2]) != generate_config_hash([2, 1])


def test_different_value_changes_the_hash():
    assert generate_config_hash({"a": 1}) != generate_config_hash({"a": 2})
    assert generate_config_hash({"a": 1}) != generate_config_hash({"b": 1})


def test_empty_inputs_are_hashed_and_differ():
    hashes = {generate_config_hash(x) for x in ({}, [], "", None)}
    assert len(hashes) == 4
    assert generate_config_hash({}) == hashlib.sha256(b"{}").hexdigest()


def test_hash_is_64_lowercase_hex():
    h = generate_config_hash({"a": [1, 2, 3]})
    assert len(h) == 64 and h == h.lower() and int(h, 16) >= 0


def test_non_ascii_text_is_hashed_as_utf8_escaped_json():
    assert generate_config_hash({"n": "\u00e9"}) == hashlib.sha256(b'{"n": "\\u00e9"}').hexdigest()


def test_object_not_json_serialisable_falls_back_to_its_text():
    obj = {1, 2}
    assert generate_config_hash(obj) == hashlib.sha256(str(obj).encode("utf-8")).hexdigest()


def test_same_input_gives_same_hash_in_a_new_process():
    code = "from utils.hashing import generate_config_hash; print(generate_config_hash({'b': [1, 2], 'a': {'z': None, 'y': 'x'}}))"
    first = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip()
    second = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True).stdout.strip()
    assert first == second == generate_config_hash({"b": [1, 2], "a": {"z": None, "y": "x"}})


def test_parquet_metadata_hash_reads_key_and_returns_none_when_missing(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq
    table = pa.table({"x": [1]}).replace_schema_metadata({b"sparmvet_tier1_key": b"abc123", b"other": b"o"})
    path = str(tmp_path / "t.parquet")
    pq.write_table(table, path)
    assert get_parquet_metadata_hash(path, "sparmvet_tier1_key") == "abc123"
    assert get_parquet_metadata_hash(path, key="other") == "o"
    assert get_parquet_metadata_hash(path, key="absent") is None


def test_parquet_metadata_hash_is_none_for_missing_or_damaged_file(tmp_path):
    assert get_parquet_metadata_hash(str(tmp_path / "nope.parquet"), "k") is None
    bad = tmp_path / "bad.parquet"
    bad.write_bytes(b"not a parquet file")
    assert get_parquet_metadata_hash(str(bad), "k") is None


def test_a_circular_structure_falls_back_to_its_text_and_does_not_raise():
    loop: list = []
    loop.append(loop)
    assert generate_config_hash(loop) == hashlib.sha256(str(loop).encode("utf-8")).hexdigest()
