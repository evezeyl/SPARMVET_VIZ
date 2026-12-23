"""The old TEST_LAB reader (until TL10) never reads a comma file as one column silently (TL-READ-DELIM-1)."""
import pytest

from test_lab.aqua_synthesizer import AquaSynthesizer
from utils.read_note import SeparatorMisread


def test_synthesizer_refuses_comma_content(tmp_path):
    comma_file = tmp_path / "amr.tsv"
    comma_file.write_text("sample_id,gene\ns1,a\ns2,b\n", encoding="utf-8")
    with pytest.raises(SeparatorMisread):
        AquaSynthesizer().propose_config(comma_file)


def test_a_real_one_column_file_still_reads(tmp_path):
    ids_file = tmp_path / "ids.tsv"
    ids_file.write_text("sample_id\ns1\ns2\n", encoding="utf-8")
    config = AquaSynthesizer().propose_config(ids_file)
    assert "sample_id" in str(config)
