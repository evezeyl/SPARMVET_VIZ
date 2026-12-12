"""The fallback folder of recipe_copy is removed at exit and never left in /tmp (D-1249)."""
from app.modules import recipe_copy


def test_fallback_root_is_removed_and_forgotten(monkeypatch, tmp_path):
    monkeypatch.setattr(recipe_copy, "_FALLBACK_ROOT", {})
    root = recipe_copy._run_root(None)
    assert root.is_dir()
    (root / "x").write_text("x")
    recipe_copy._remove_fallback_root()
    assert not root.exists()
    assert "root" not in recipe_copy._FALLBACK_ROOT


def test_removal_without_a_fallback_is_a_noop(monkeypatch):
    monkeypatch.setattr(recipe_copy, "_FALLBACK_ROOT", {})
    recipe_copy._remove_fallback_root()


def test_a_writable_intake_folder_makes_no_fallback(monkeypatch, tmp_path):
    monkeypatch.setattr(recipe_copy, "_FALLBACK_ROOT", {})
    assert recipe_copy._run_root(tmp_path / "in") == tmp_path / "in"
    assert "root" not in recipe_copy._FALLBACK_ROOT
