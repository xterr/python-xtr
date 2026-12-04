"""The conformance suite's shape, which its own run against the mixin does not check.

The suite's bodies run in `tests/unit/test_translator_mixin.py`; what is checked here is that
the suite is usable as a base class and offers exactly the tests it says it does.
"""

from __future__ import annotations

import inspect
from typing import cast

import pytest

from xtr_translation_contracts.testing import TranslatorTestCase

EXPECTED_TESTS = frozenset(
    {
        "test_trans",
        "test_trans_choice_with_an_explicit_locale",
        "test_trans_choice_with_the_default_locale",
        "test_trans_choice_with_en_us_posix",
        "test_get_set_locale",
        "test_interval",
        "test_choose",
        "test_return_message_if_exactly_one_standard_rule_is_given",
        "test_throw_exception_if_matching_message_cannot_be_found",
        "test_langcodes",
    }
)


def declared_tests() -> frozenset[str]:
    return frozenset(name for name in vars(TranslatorTestCase) if name.startswith("test_"))


def test_it_declares_exactly_the_expected_tests() -> None:
    assert declared_tests() == EXPECTED_TESTS


def test_every_test_is_documented() -> None:
    for name in declared_tests():
        member = cast("object", getattr(TranslatorTestCase, name))
        assert inspect.getdoc(member), name


def test_it_is_not_collected_as_a_test_case_itself() -> None:
    assert TranslatorTestCase.__test__ is False


def test_create_translator_asks_the_subclass_for_one() -> None:
    with pytest.raises(NotImplementedError):
        _ = TranslatorTestCase().create_translator()
