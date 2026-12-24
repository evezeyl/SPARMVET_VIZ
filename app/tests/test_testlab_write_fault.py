"""A fault while the corrected copies are made is one plain line and nothing is offered for download (D-1799): no empty or half file.

MUTATION W1 (the fault is not caught) and MUTATION W2 (the earlier written copies stay offered): the test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_testlab_write_fault.py -q
"""
import errno

import pytest

from app.testlab import words
from app.testlab.model import FileRefused, PrepareModel
from app.tests.testlab_samples import write_nothing_to_decide


APP_PATH = "/somewhere/of/the/app/out_3/data.tsv"


@pytest.mark.parametrize("number, said, suggestion", [
    (errno.ENOSPC, "No space left on device", "free some space"),
    (errno.EDQUOT, "Disk quota exceeded", "free some space"),
    (errno.EACCES, "Permission denied", "click Write again"),
])
def test_a_fault_while_writing_is_told_and_offers_nothing(tmp_path, monkeypatch, number, said, suggestion):
    model = PrepareModel(tmp_path / "scratch", clock=lambda: "2026-01-01T00:00:00")
    for path in write_nothing_to_decide(tmp_path / "in").values():
        model.add_path(path)
    for f in model.files:
        model.use_proposal(f.name)
    model.read_files()
    for name in ("meta.tsv", "data.tsv"):
        model.set_id(name, "sample_id")
    model.check()
    model.write()
    assert model.zip_bytes()

    def full(folder):
        raise OSError(number, said, APP_PATH)

    monkeypatch.setattr(PrepareModel, "_zip", staticmethod(full))
    with pytest.raises(FileRefused) as refused:
        model.write()
    text = str(refused.value)
    assert f"were not written: {said}" in text and f"Suggestion: {suggestion}" in text
    assert ("free some space" in text) == (number != errno.EACCES), "free space is named only for a full disk or quota"
    assert APP_PATH not in text and "\n" not in text
    assert model.written() is None
    with pytest.raises(FileRefused) as nothing:
        model.zip_bytes()
    assert str(nothing.value) == words.NOTHING_WRITTEN
