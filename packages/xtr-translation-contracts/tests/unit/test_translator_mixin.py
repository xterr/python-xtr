"""The mixin, run through the conformance suite plus the behaviour only it promises.

The suite proves the contract; the tests after it pin what the mixin adds on top — the shared
plural table read directly, the counts it treats as numbers, and how it reads messages that
are malformed rather than merely unusual.
"""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING, ClassVar, override

import pytest

from xtr_translation_contracts import InvalidArgumentError, TranslatorMixin
from xtr_translation_contracts.testing import TranslatorTestCase

if TYPE_CHECKING:
    from xtr_translation_contracts import TranslatorInterface


class _MixinOnlyTranslator(TranslatorMixin):
    """The smallest translator there is: the mixin and nothing else."""


class TestTranslatorMixin(TranslatorTestCase):
    """The conformance suite, run against the mixin alone."""

    __test__: ClassVar[bool] = True

    @override
    def create_translator(self) -> TranslatorInterface:
        return _MixinOnlyTranslator()


def test_a_missing_id_translates_to_nothing() -> None:
    translator = _MixinOnlyTranslator()

    assert translator.trans(None) == ""
    assert translator.trans("") == ""


def test_a_decimal_count_picks_a_plural_form() -> None:
    translator = _MixinOnlyTranslator()

    assert translator.trans("%count% item|%count% items", {"%count%": Decimal(1)}) == "1 item"


def test_a_numeric_string_count_picks_a_plural_form() -> None:
    translator = _MixinOnlyTranslator()

    assert translator.trans("%count% item|%count% items", {"%count%": "10"}) == "10 items"


@pytest.mark.parametrize("count", [True, "many", None])
def test_a_count_that_is_not_a_number_leaves_the_message_whole(count: object) -> None:
    translator = _MixinOnlyTranslator()

    result = translator.trans("%count% item|%count% items", {"%count%": count})

    assert result == f"{count} item|{count} items"


def test_an_unbalanced_interval_reads_as_a_plain_form() -> None:
    translator = _MixinOnlyTranslator()

    result = translator.trans("{0 There are none|There are some", {"%count%": 5})

    assert result == "There are some"


def test_a_message_of_only_pipes_translates_to_nothing() -> None:
    translator = _MixinOnlyTranslator()

    assert translator.trans("|||", {"%count%": 1}) == ""


def test_an_empty_entry_in_an_interval_set_is_passed_over() -> None:
    translator = _MixinOnlyTranslator()

    assert translator.trans("{1,2,,} some|{3} three", {"%count%": 3}) == "three"
    assert translator.trans("{1,2,,} some|{3} three", {"%count%": 2}) == "some"


def test_the_refusal_names_the_message_the_locale_and_the_fix() -> None:
    translator = _MixinOnlyTranslator()

    with pytest.raises(
        InvalidArgumentError,
        match="Double check that this translation has the correct plural options",
    ) as caught:
        _ = translator.trans("{0} none|{1} one", {"%count%": 2})

    assert '"{0} none|{1} one"' in str(caught.value)
    assert '"en"' in str(caught.value)


def test_an_infinite_count_no_form_covers_is_still_refused_as_invalid() -> None:
    translator = _MixinOnlyTranslator()

    with pytest.raises(InvalidArgumentError, match='value "inf"'):
        _ = translator.trans("{0} none|one", {"%count%": float("inf")})


@pytest.mark.parametrize(
    ("locale", "count", "position"),
    [
        # One rule per table row the conformance matrix leaves untouched, plus the
        # special-cased locales kept whole instead of being cut at their last underscore.
        ("en", -1, 0),
        ("mk", 1, 0),
        ("mk", 2, 1),
        ("lt", 1, 0),
        ("lt", 2, 1),
        ("lt", 10, 2),
        ("lv", 0, 0),
        ("lv", 1, 1),
        ("lv", 2, 2),
        ("pl", 1, 0),
        ("pl", 2, 1),
        ("pl", 5, 2),
        ("ro", 1, 0),
        ("ro", 0, 1),
        ("ro", 20, 2),
        ("ga", 1, 0),
        ("ga", 2, 1),
        ("ga", 3, 2),
        ("pt", 0, 1),
        ("pt", 1, 0),
        ("pt_BR", 0, 0),
        ("pt_BR", 2, 1),
        ("en_US_POSIX", 1, 0),
        ("en_US_POSIX", 2, 1),
        ("xx", 7, 0),
    ],
)
def test_get_pluralization_rule_matches_the_shared_table(
    locale: str, count: float, position: int
) -> None:
    translator = _MixinOnlyTranslator()

    assert translator.get_pluralization_rule(count, locale) == position
