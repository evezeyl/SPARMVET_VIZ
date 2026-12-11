"""`wrapped_doc` resolves the `wraps` of a registry entry to the documentation of the engine function."""
import pytest

from utils.engine_help import wrapped_doc


def test_it_returns_the_documentation_of_the_wrapped_function():
    text = wrapped_doc([{"lib": "polars", "attr_path": ["LazyFrame", "select"]}])
    assert "select" in text.lower() and text.strip()


def test_an_entry_that_wraps_nothing_has_no_help():
    assert wrapped_doc([]) == ""
    assert wrapped_doc(None) == ""


def test_a_wraps_that_points_nowhere_is_an_error_not_an_empty_help():
    with pytest.raises(AttributeError):
        wrapped_doc([{"lib": "polars", "attr_path": ["LazyFrame", "no_such_method"]}])
    with pytest.raises(ImportError):
        wrapped_doc([{"lib": "no_such_library_xyz", "attr_path": []}])
