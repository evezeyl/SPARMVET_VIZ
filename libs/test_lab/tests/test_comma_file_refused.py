"""The old TEST_LAB readers (until TL10) never read a comma file as one column silently (TL-READ-DELIM-1)."""
import pytest

from test_lab.aqua_synthesizer import AquaSynthesizer
from test_lab.bootstrapper import DataAnalysisRecipeBootstrapper
from test_lab.scaffolder import DataAnalysisRecipeScaffolder
from utils.read_note import SeparatorMisread


@pytest.fixture
def comma_file(tmp_path):
    p = tmp_path / "amr.tsv"
    p.write_text("sample_id,gene\ns1,a\ns2,b\n", encoding="utf-8")
    return p


@pytest.fixture
def ids_file(tmp_path):
    p = tmp_path / "ids.tsv"
    p.write_text("sample_id\ns1\ns2\n", encoding="utf-8")
    return p


def test_bootstrapper_refuses_comma_content(comma_file):
    with pytest.raises(SeparatorMisread, match="comma"):
        DataAnalysisRecipeBootstrapper.fields_of(comma_file)


def test_scaffolder_field_slugs_refuses_comma_content(comma_file):
    with pytest.raises(SeparatorMisread):
        DataAnalysisRecipeScaffolder().field_slugs(comma_file)


def test_synthesizer_refuses_comma_content(comma_file):
    with pytest.raises(SeparatorMisread):
        AquaSynthesizer().propose_config(comma_file)


def test_a_real_one_column_file_still_reads(ids_file):
    fields, _ = DataAnalysisRecipeBootstrapper.fields_of(ids_file)
    assert list(fields) == ["sample_id"]
    assert DataAnalysisRecipeScaffolder().field_slugs(ids_file) == ["sample_id"]
