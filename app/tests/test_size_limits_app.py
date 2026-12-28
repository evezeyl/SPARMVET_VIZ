"""The limits on the size of a data file and of a step, in the app: the deployment file, every way a file comes in, and what HOME and BLUEPRINT say.

# @deps
# consumes: libs/utils/src/utils/size_limits.py, app/src/bootloader.py (get_size_limits), app/shared/file_check.py (size_refusal, check_file), app/modules/data_import_check.py, app/blueprint/new_recipe_flow.py, app/testlab/choices.py
# doc: docs/deployment/deployment_guide.qmd
# @end_deps

No test makes a large file: the limits are set small for the test.
"""
from pathlib import Path

import polars as pl
import pytest
import yaml

from app.blueprint.new_recipe_flow import UploadedFiles
from app.blueprint.preview_service import Place, PreviewFailed, PreviewService
from app.modules.data_import_check import Candidate, check_candidates
from app.shared.file_check import check_file, size_refusal
from app.src.bootloader import Bootloader
from app.testlab.choices import _headers
from app.tests.test_blueprint_preview_service import CLEAN, _fresh_cache, home_of, home_table, quiet, session_of  # noqa: F401
from app.tests.test_bootloader_launch import _deployment, clean_launch_env  # noqa: F401
from app.tests.test_cache_chain import World
from utils import size_limits
from utils.size_limits import MB, SizeLimits

REPO = Path(__file__).resolve().parents[2]


# --- the deployment file --------------------------------------------------------------------------------------------------------
def test_the_app_does_not_start_with_a_wrong_value_and_says_which(tmp_path, monkeypatch, capsys):
    deployment, _ = _deployment(tmp_path, default_app_features="qa", size_limits={"max_step_rows": "many"})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    with pytest.raises(SystemExit):
        Bootloader()
    told = capsys.readouterr()
    assert "size_limits.max_step_rows" in told.out + told.err and "'many'" in told.out + told.err


def test_the_app_starts_with_right_values_and_hands_them_on(tmp_path, monkeypatch):
    deployment, _ = _deployment(tmp_path, default_app_features="qa", size_limits={"max_data_file_mb": 3})
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(deployment))
    assert Bootloader().get_size_limits() == SizeLimits(max_data_file_mb=3)


def test_the_guide_and_the_template_give_the_default():
    template = (REPO / "config/deployment/templates/deployment_template.yaml").read_text()
    lines = [line.removeprefix("# ") for line in template.splitlines() if line.startswith(("# size_limits:", "#   max_data_file_mb:", "#   max_step_rows:"))]
    default = SizeLimits()
    assert yaml.safe_load("\n".join(lines)) == {"size_limits": {"max_data_file_mb": default.max_data_file_mb, "max_step_rows": default.max_step_rows}}
    guide = (REPO / "docs/deployment/deployment_guide.qmd").read_text()
    assert f"max_data_file_mb: {default.max_data_file_mb}" in guide and f"max_step_rows: {default.max_step_rows}" in guide


def test_the_app_takes_the_limits_of_the_deployment_and_refuses_at_the_upload():
    source = (REPO / "app/src/server.py").read_text()
    assert "size_limits.use(bootloader.get_size_limits())" in source and "install_upload_limit(" in source


# --- every way a data file comes in ------------------------------------------------------------------------------------------------
TSV = "sample_id\tgroup\n" + "".join(f"s{n}\t{'g' * 200}\n" for n in range(6000))      # a little more than 1 MB


@pytest.fixture
def big_file(tmp_path):
    path = tmp_path / "new.tsv"
    path.write_text(TSV)
    assert MB < path.stat().st_size < 2 * MB
    return path


def test_the_check_of_a_file_refuses_just_above_the_limit_only(big_file):
    with size_limits.using(max_data_file_mb=2):
        assert size_refusal(big_file, "new.tsv") is None
    with size_limits.using(max_data_file_mb=1):
        assert "'new.tsv' is too large" in size_refusal(big_file, "new.tsv")


def test_a_file_that_is_not_there_is_left_to_the_read(tmp_path):
    with size_limits.using(max_data_file_mb=1):
        assert size_refusal(tmp_path / "none.tsv", "none.tsv") is None


SCHEMA = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": {"sample_id": {"original_name": "sample_id", "type": "String"}, "group": {"original_name": "group", "type": "String"}}}


def test_the_shared_check_of_home_and_test_lab_refuses_before_it_reads(big_file, monkeypatch):
    import app.shared.file_check as file_check
    with size_limits.using(max_data_file_mb=2):
        assert check_file(big_file, "new.tsv", {"T": SCHEMA}).ok
    monkeypatch.setattr(file_check, "ingest_file", lambda *a, **k: pytest.fail("the file was read"))
    with size_limits.using(max_data_file_mb=1):
        assert "'new.tsv' is too large" in check_file(big_file, "new.tsv", {"T": SCHEMA}).error


def test_data_import_of_home_refuses_the_large_file_before_anything_reads_it(tmp_path, big_file, monkeypatch):
    import app.modules.data_import_check as module
    world = World(tmp_path / "world")
    candidate = Candidate("new.tsv", big_file, "T")
    with size_limits.using(max_data_file_mb=2):
        assert "too large" not in str(check_candidates(world.orch, "tiny", [candidate])[0])
    monkeypatch.setattr(module, "_check_one", lambda *a, **k: pytest.fail("the file was checked, so it was read"))
    with size_limits.using(max_data_file_mb=1):
        verdict, = check_candidates(world.orch, "tiny", [candidate])
    assert "'new.tsv' is too large" in str(verdict)


def test_the_new_recipe_of_blueprint_refuses_the_large_file(tmp_path, big_file):
    for most, taken in ((2, ["new.tsv"]), (1, [])):
        (tmp_path / f"picks{most}").mkdir()
        picks = UploadedFiles(tmp_path / f"picks{most}")
        with size_limits.using(max_data_file_mb=most):
            names, refused = picks.add_pick([("new.tsv", str(big_file))])
        assert names == taken and bool(refused) == (not taken)
        assert not refused or "'new.tsv' is too large" in refused[0]


def test_the_choices_of_test_lab_do_not_read_the_large_file(big_file):
    info = {"datapath": str(big_file), "name": "new.tsv"}
    with size_limits.using(max_data_file_mb=2):
        assert _headers(info) == ("sample_id", "group")
    with size_limits.using(max_data_file_mb=1):
        assert _headers(info) is None


# --- a step ---------------------------------------------------------------------------------------------------------------------------
def test_home_and_blueprint_refuse_the_same_step_in_the_same_words(tmp_path):
    """Seven sample ids and three groups: 21 combinations."""
    session = session_of(tmp_path, dict(CLEAN, t1=[{"action": "step_complete", "columns": ["sample_id", "group"]}]))
    with size_limits.using(max_step_rows=21):
        height = home_table(home_of(session, tmp_path / "enough"), "messy", tmp_path / "enough", Place("T", 1)).height
        assert height >= 21 and quiet(PreviewService(session).preview, Place("T", 1)).rows == height
    with size_limits.using(max_step_rows=20):
        with pytest.raises(Exception) as home:
            home_table(home_of(session, tmp_path / "anchors"), "messy", tmp_path / "anchors", Place("T", 1))
        blueprint = quiet(PreviewService(session).preview, Place("T", 1))
    sentence = "step 1 ('step_complete') failed: Completing the combinations (7 values of 'sample_id' x 3 values of 'group') would make 21 lines, and the app makes at most 20 lines in one step."
    assert sentence in str(home.value), str(home.value)
    assert isinstance(blueprint, PreviewFailed) and sentence in str(blueprint), blueprint
    for said in (str(home.value), blueprint.text):      # the whole sentence, once
        assert said.count("size_limits.max_step_rows") == 1 and "in the deployment file." in said, said


def test_a_long_refusal_is_not_cut_and_keeps_what_to_do(tmp_path):
    columns = [f"sample_id", "group"]
    session = session_of(tmp_path, dict(CLEAN, t1=[{"action": "step_complete", "columns": columns}]))
    with size_limits.using(max_step_rows=1):
        said = quiet(PreviewService(session).preview, Place("T", 1)).text
    assert said.split(" File ")[0].endswith("in the deployment file."), said      # after it: where the step is written (D-0342)


# --- a Parquet file: a small file can hold very many lines ----------------------------------------------------------------------
PARQUET_TABLE = {"d": {"source": {"type": "local_parquet"}, "null_values": [], "strip": True, "input_fields": {"sample_id": {"type": "String"}}}}


def _parquet(tmp_path, lines):
    path = tmp_path / "new.parquet"
    pl.DataFrame({"sample_id": [f"s{n}" for n in range(lines)]}).write_parquet(path)
    return path


@pytest.mark.parametrize("lines, refused", [(4, False), (5, False), (6, True)])
def test_a_parquet_file_is_judged_by_the_lines_its_footer_states(tmp_path, lines, refused):
    path = _parquet(tmp_path, lines)
    with size_limits.using(max_step_rows=5):
        said = size_refusal(path, "new.parquet")
        checked = check_file(path, "new.parquet", PARQUET_TABLE)
    assert (said is not None) == refused and checked.ok != refused
    if refused:
        assert checked.error == said
        assert "'new.parquet' is too large: it holds 6 lines" in said and "at most 5 lines" in said and "size_limits.max_step_rows" in said


def test_a_parquet_file_with_too_many_lines_is_never_read(tmp_path, monkeypatch):
    path = _parquet(tmp_path, 6)

    def read(*args, **kwargs):
        raise AssertionError("the file was read")

    monkeypatch.setattr("app.shared.file_check.ingest_file", read)
    with size_limits.using(max_step_rows=5):
        assert "too large" in check_file(path, "new.parquet", PARQUET_TABLE).error


def test_a_damaged_parquet_file_keeps_the_message_of_the_read(tmp_path):
    path = tmp_path / "new.parquet"
    path.write_bytes(b"PAR1 not a parquet file")
    usual = check_file(path, "new.parquet", PARQUET_TABLE).error
    with size_limits.using(max_step_rows=1):
        assert size_refusal(path, "new.parquet") is None
        assert check_file(path, "new.parquet", PARQUET_TABLE).error == usual
    assert usual and "too large" not in usual
