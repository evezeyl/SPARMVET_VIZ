"""A fault while the corrected copies are made is one plain line and nothing is offered for download (D-1799): no empty or half file.

MUTATION W1 (the fault is not caught) and MUTATION W2 (the earlier written copies stay offered): the test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_testlab_write_fault.py -q
"""
import pytest

from app.testlab import words
from app.testlab.model import FileRefused, PrepareModel
from app.tests.testlab_samples import write_nothing_to_decide


def test_a_fault_while_writing_is_told_and_offers_nothing(tmp_path, monkeypatch):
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
        raise OSError("No space left on device")

    monkeypatch.setattr(PrepareModel, "_zip", staticmethod(full))
    with pytest.raises(FileRefused) as refused:
        model.write()
    text = str(refused.value)
    assert "were not written" in text and "No space left" in text and "Suggestion:" in text
    assert model.written() is None
    with pytest.raises(FileRefused) as nothing:
        model.zip_bytes()
    assert str(nothing.value) == words.NOTHING_WRITTEN
