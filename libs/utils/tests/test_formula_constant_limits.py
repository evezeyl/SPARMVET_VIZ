"""The constant part of a formula is judged by what it would make, without computing a large value (spec section 15, check ST06).

A power may not make a number of more than `MAX_CONSTANT_BITS` bits, however the base is built (a power, brackets, a sign, other
operations); a text or a list built from constants may not be repeated or formatted with `*` or `%`, however it is built.
Normal large numbers and column arithmetic stay allowed. Every test only reads the formula (nothing heavy is computed) and has its own time limit.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_formula_constant_limits.py -q
"""
import signal

import polars as pl
import pytest

from utils.formula_check import MAX_CONSTANT_BITS, evaluate_formula, formula_problems


@pytest.fixture(autouse=True)
def _own_time_limit():
    """A hang is a failure: the check of one formula must end within 5 seconds."""
    def _stop(signum, frame):
        raise TimeoutError("the formula check took more than 5 seconds")
    old = signal.signal(signal.SIGALRM, _stop)
    signal.alarm(5)
    yield
    signal.alarm(0)
    signal.signal(signal.SIGALRM, old)


POWER_REFUSED = [
    "(2**100)**100",                    # a base that is itself a power, result of about 10000 bits
    "((2**100)**100)**100",             # nested
    "(((2**100)**100)**100)**100",      # nested more
    "((2**100)*(2**100))**100",         # base built by another operation
    "(-(2**100))**100",                 # through a sign
    "((2**100))**((100))",              # through brackets (the exponent is a plain number)
    "(2**100 + 1)**100",
    "(10**3000)**100",
]


@pytest.mark.parametrize("formula", POWER_REFUSED)
def test_a_power_of_constants_that_would_be_too_large_is_refused(formula):
    problems = formula_problems(formula)
    assert problems and "digits" in problems[0] and "smaller power" in problems[0], problems


POWER_ALLOWED = [
    "10**30", "2**100", "(2**10)**10", "((2**10)**10)**3", "(2**60)**60", "1e300**2", "(10**18)*(10**18)",
    "pl.col('a')**2", "(pl.col('a')+1)**3", "pl.col('a')*(2**3)", "(pl.col('a')*1000)**2", "(2**3)**100",
]


@pytest.mark.parametrize("formula", POWER_ALLOWED)
def test_normal_large_numbers_and_column_arithmetic_stay_allowed(formula):
    assert formula_problems(formula) == []


def test_the_limit_is_in_one_named_place():
    assert (2 ** 100).bit_length() * 100 > MAX_CONSTANT_BITS >= (2 ** 60).bit_length() * 60


REPEAT_REFUSED = [
    "('ab'+'cd')*3", "3*('ab'+'cd')", "(['a']+['b'])*3", "('ab'+'cd') % 3", "(('a'+'b')+'c')*2",
    "('a' if 1 else 'b')*3", "'abc'[0:2]*3", "'ab'.replace('a','b')*5", "('a'+'b')*(2**3)",
    "'a'*3", "['a']*3", "'%d' % 5",                                   # written directly: refused as before
    "pl.col('a') * 'x'", "pl.col('a') % ['x']",
]


@pytest.mark.parametrize("formula", REPEAT_REFUSED)
def test_a_text_or_list_of_constants_is_not_repeated_or_formatted_however_it_is_built(formula):
    problems = formula_problems(formula)
    assert problems and "cannot be multiplied or formatted" in problems[0], problems


REPEAT_ALLOWED = [
    "pl.col('a') * 3", "3 * pl.col('a')", "pl.col('a') % 2", "pl.col('a').str.replace('a', 'b') * 3",
    "(pl.col('a') + pl.col('b')) * 2", "pl.col('a') * (1 + 2)", "pl.col('a') * -1", "pl.col('a') * 1.5",
    "pl.concat_str([pl.col('a'), pl.lit('-')]) + pl.lit('x')",
]


@pytest.mark.parametrize("formula", REPEAT_ALLOWED)
def test_column_arithmetic_and_text_made_by_adding_columns_stay_allowed(formula):
    assert formula_problems(formula) == []


def test_a_deep_chain_is_judged_quickly_and_a_growing_one_is_refused():
    small = "(" * 30 + "1**1" + ")**2" * 30           # stays 1
    assert formula_problems(small) == []
    growing = "(" * 30 + "2**2" + ")**2" * 30          # would be 2 ** (2 ** 31): refused after a few levels, never computed
    assert any("digits" in p for p in formula_problems(growing))


METHOD_REFUSED = ["'a'.replace('a','b')", "['a','b'].count('a')", "('a'+'b').replace('a','b')", "'a'.replace('a','bb').replace('b','cc')"]


@pytest.mark.parametrize("formula", METHOD_REFUSED)
def test_no_method_is_called_on_a_text_or_list_written_in_the_formula(formula):
    problems = formula_problems(formula)
    assert problems and "written in the formula" in problems[0], problems


def test_a_method_on_a_literal_made_with_pl_lit_stays_allowed():
    assert formula_problems("pl.lit('a').str.replace('a', 'b')") == []
    assert formula_problems("pl.col('a').str.replace('a', 'b')") == []


def test_a_negative_power_written_out_is_allowed_and_equals_plain_polars():
    df = pl.DataFrame({"a": [1.0, 2.0, 4.0]})
    assert evaluate_formula("10**-3") == 10 ** -3
    assert df.select(evaluate_formula("pl.col('a') ** -2").alias("r")).equals(df.select((pl.col("a") ** -2).alias("r")))
    assert df.select(evaluate_formula("pl.col('a') * 10**-3").alias("r")).equals(df.select((pl.col("a") * 10 ** -3).alias("r")))


@pytest.mark.parametrize("formula", ["10**-3", "2**-100", "pl.col('a')**-1", "1e3**-2"])
def test_negative_powers_up_to_the_same_size_are_allowed(formula):
    assert formula_problems(formula) == []


@pytest.mark.parametrize("formula", ["10**-101", "pl.col('a')**-1000", "10**-(pl.col('a') + 1)", "10**(1+1)", "10**-True"])
def test_a_larger_or_computed_exponent_is_refused_and_the_words_say_what_to_write(formula):
    problems = formula_problems(formula)
    assert problems and "written out, from -100 to 100" in problems[0], problems
