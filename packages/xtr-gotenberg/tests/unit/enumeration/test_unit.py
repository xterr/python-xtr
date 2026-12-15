from __future__ import annotations

import re

import pytest

from xtr_gotenberg.enumeration import Unit
from xtr_gotenberg.exception import InvalidBuilderConfigurationError


@pytest.mark.parametrize(
    ("length", "number", "unit"),
    [
        ("8.5in", 8.5, Unit.INCHES),
        ("595pt", 595, Unit.POINTS),
        ("794px", 794, Unit.PIXELS),
        ("210mm", 210, Unit.MILLIMETERS),
        ("21cm", 21, Unit.CENTIMETERS),
        ("50pc", 50, Unit.PICAS),
        ("0.39in", 0.39, Unit.INCHES),
    ],
)
def test_it_splits_a_length_into_its_number_and_unit(
    length: str, number: float, unit: Unit
) -> None:
    assert Unit.parse(length) == (number, unit)


def test_a_bare_number_is_in_inches_as_gotenberg_reads_it() -> None:
    assert Unit.parse("8.5") == (8.5, Unit.INCHES)


@pytest.mark.parametrize("length", [8.5, 8])
def test_a_number_is_in_inches(length: float) -> None:
    assert Unit.parse(length) == (float(length), Unit.INCHES)


def test_the_number_it_returns_is_a_float() -> None:
    number, _ = Unit.parse("8in")

    assert isinstance(number, float)


@pytest.mark.parametrize("length", ["8.5xx", "in", "", "8.5inin", "nan", "infmm"])
def test_it_refuses_what_is_not_a_number_in_a_known_unit_naming_it(length: str) -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=f"'{re.escape(length)}' is not a length"
    ):
        _ = Unit.parse(length)


def test_a_refusal_lists_the_units_gotenberg_takes() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"pt, px, in, mm, cm or pc$"):
        _ = Unit.parse("8.5xx")


def test_a_unit_is_sent_as_its_suffix() -> None:
    assert f"21{Unit.CENTIMETERS}" == "21cm"
