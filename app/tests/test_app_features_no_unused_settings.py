"""The app features files and the pages that describe them do not offer the two settings of a local model, which nothing reads (D-1782).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_app_features_no_unused_settings.py -q
"""
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FILES = sorted((ROOT / "config" / "app_features").glob("*.yaml")) + [ROOT / "docs" / "workflows" / "ui_app_features.qmd"]


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_no_setting_that_does_nothing(path):
    text = path.read_text(encoding="utf-8")
    assert "endpoint" not in text and "gallery_awareness" not in text
