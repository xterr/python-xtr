"""The conformance suite every translator implementation runs against itself.

Subclass :class:`TranslatorTestCase`, return a translator from ``create_translator``, and the
whole suite runs against it. Nothing here is specific to one translator: every assertion is
something the contract promises — the pipe and interval plural syntax, the shared plural rules,
parameter replacement, the errors — so a translator that passes is one a caller can hold
through the interface alone.

The suite is one class on purpose — it is the contract read as behaviour, and a reader checking
whether their translator conforms reads it top to bottom. (allow: SIZE_OK — one conformance
suite, one file, most of it data tables.)

What came from the reference suite, test by test. "ported" means the same calls and the same
assertions; "translated" says what had to change here; "removed" names the feature that went
away, which took the test with it.

==========================================  ====================================================
``testTrans``                               translated: neutral fixture text, and a local
                                            translatable stands in for the message class an
                                            implementation would ship
``testTransChoiceWithExplicitLocale``       translated: the locale is actually passed, which
                                            the reference test left to the default
``testTransChoiceWithDefaultLocale``        translated: the default locale is the translator's
                                            own ``en``, not a process-wide setting
``testTransChoiceWithEnUsPosix``            ported
``testGetSetLocale``                        translated: also proves ``set_locale``, which the
                                            reference test only exercised through others
``testGetLocaleReturnsDefaultLocaleIfNotSet``  removed: there is no process-wide default
                                            locale to read
``testInterval``                            ported
``testChoose``                              ported: the reference table spells some rows twice
                                            to cover two source quotings of one string; rows
                                            that are byte-identical here collapse to one
``testReturnMessageIfExactlyOneStandardRuleIsGiven``  ported
``testThrowExceptionIfMatchingMessageCannotBeFound``  ported: the error is
                                            ``InvalidArgumentError``
``testLangcodes``                           translated: the plural matrix is read through
                                            ``trans`` with an indexed probe message, so the
                                            suite needs nothing beyond the public contract
``testFailedLangcodes``                     folded into ``test_langcodes`` as rows expected to
                                            fail, marked ``xfail(strict=True)``
==========================================  ====================================================

The plural matrix runs every count from 0 to 199: every known plural rule cycles within that
range, so the forms a language distinguishes all appear in it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, final

import pytest

from xtr_translation_contracts.exception import InvalidArgumentError
from xtr_translation_contracts.locale_aware_interface import LocaleAwareInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation_contracts.translator_interface import TranslatorInterface

__all__ = ["TranslatorTestCase"]


@final
class _EchoedTranslatable:
    """A translatable that hands its own message back through the translator it is given.

    It stands in for the message class an implementation would ship: enough to prove that a
    parameter which is itself translatable is translated before it is written into the
    surrounding message.
    """

    def __init__(self, message: str, parameters: Mapping[str, object]) -> None:
        self._message = message
        self._parameters = parameters

    def trans(self, translator: TranslatorInterface, locale: str | None = None) -> str:
        return translator.trans(self._message, self._parameters, locale=locale)


def _locale_aware(translator: TranslatorInterface) -> LocaleAwareInterface:
    """``translator``, once it also answers the locale-aware contract.

    The suite's locale tests set the locale on the translator under test, which the
    translation contract alone does not promise; a conforming translator offers both.
    """
    assert isinstance(translator, LocaleAwareInterface)
    return translator


_APPLES = "{0} There are no apples|{1} There is one apple|]1,Inf] There are %count% apples"

# One indexed form per position: what `trans` answers is the position the plural rules chose,
# which is how the matrix below reads the rules through the public contract alone.
_FORM_PROBE = "0|1|2|3|4|5"

_NEWLINE_ID = (
    "{0}This is a text with a\n            new-line in it. Selector = 0.|"
    "{1}This is a text with a\n            new-line in it. Selector = 1.|"
    "[1,Inf]This is a text with a\n            new-line in it. Selector > 1."
)

_ESCAPED_NEWLINE_ID = (
    r"{0}This is a text with a\nnew-line in it. Selector = 0.|"
    r"{1}This is a text with a\nnew-line in it. Selector = 1.|"
    r"[1,Inf]This is a text with a\nnew-line in it. Selector > 1."
)

_BARE_NEWLINE_ID = (
    "{0}This is a text with a\nnew-line in it. Selector = 0.|"
    "{1}This is a text with a\nnew-line in it. Selector = 1.|"
    "[1,Inf]This is a text with a\nnew-line in it. Selector > 1."
)

_CHOOSE_ROWS: list[tuple[str, str, float, str | None]] = [
    ("There are no apples", _APPLES, 0, None),
    (
        "There are no apples",
        "{0}     There are no apples|{1} There is one apple|]1,Inf] There are %count% apples",
        0,
        None,
    ),
    (
        "There are no apples",
        "{0}There are no apples|{1} There is one apple|]1,Inf] There are %count% apples",
        0,
        None,
    ),
    ("There is one apple", _APPLES, 1, None),
    ("There are 10 apples", _APPLES, 10, None),
    (
        "There are 10 apples",
        "{0} There are no apples|{1} There is one apple|]1,Inf]There are %count% apples",
        10,
        None,
    ),
    (
        "There are 10 apples",
        "{0} There are no apples|{1} There is one apple|]1,Inf]     There are %count% apples",
        10,
        None,
    ),
    ("There are 0 apples", "There is one apple|There are %count% apples", 0, None),
    ("There is one apple", "There is one apple|There are %count% apples", 1, None),
    ("There are 10 apples", "There is one apple|There are %count% apples", 10, None),
    ("There are 0 apples", "one: There is one apple|more: There are %count% apples", 0, None),
    ("There is one apple", "one: There is one apple|more: There are %count% apples", 1, None),
    ("There are 10 apples", "one: There is one apple|more: There are %count% apples", 10, None),
    (
        "There are no apples",
        "{0} There are no apples|one: There is one apple|more: There are %count% apples",
        0,
        None,
    ),
    (
        "There is one apple",
        "{0} There are no apples|one: There is one apple|more: There are %count% apples",
        1,
        None,
    ),
    (
        "There are 10 apples",
        "{0} There are no apples|one: There is one apple|more: There are %count% apples",
        10,
        None,
    ),
    ("", "{0}|{1} There is one apple|]1,Inf] There are %count% apples", 0, None),
    ("", "{0} There are no apples|{1}|]1,Inf] There are %count% apples", 1, None),
    # Indexed-only messages, the shape a gettext catalogue stores.
    ("There are 2 apples", "There is one apple|There are %count% apples", 2, None),
    # Fractional counts.
    (
        "There is almost one apple",
        (
            "{0} There are no apples|]0,1[ There is almost one apple|{1} There is one apple"
            "|[1,Inf] There is more than one apple"
        ),
        0.7,
        None,
    ),
    (
        "There is one apple",
        (
            "{0} There are no apples|]0,1[There are %count% apples|{1} There is one apple"
            "|[1,Inf] There is more than one apple"
        ),
        1,
        None,
    ),
    (
        "There is more than one apple",
        (
            "{0} There are no apples|]0,1[There are %count% apples|{1} There is one apple"
            "|[1,Inf] There is more than one apple"
        ),
        1.7,
        None,
    ),
    (
        "There are no apples",
        (
            "{0} There are no apples|]0,1[There are %count% apples|{1} There is one apple"
            "|[1,Inf] There is more than one apple"
        ),
        0,
        None,
    ),
    (
        "There are no apples",
        (
            "{0} There are no apples|]0,1[There are %count% apples|{1} There is one apple"
            "|[1,Inf] There is more than one apple"
        ),
        0.0,
        None,
    ),
    (
        "There are no apples",
        (
            "{0.0} There are no apples|]0,1[There are %count% apples|{1} There is one apple"
            "|[1,Inf] There is more than one apple"
        ),
        0,
        None,
    ),
    # Messages holding new-lines, as they come out of a multi-line catalogue entry.
    ("This is a text with a\n            new-line in it. Selector = 0.", _NEWLINE_ID, 0, None),
    ("This is a text with a\n            new-line in it. Selector = 1.", _NEWLINE_ID, 1, None),
    ("This is a text with a\n            new-line in it. Selector > 1.", _NEWLINE_ID, 5, None),
    (
        r"This is a text with a\nnew-line in it. Selector = 0.",
        _ESCAPED_NEWLINE_ID,
        0,
        None,
    ),
    (
        "This is a text with a\nnew-line in it. Selector = 1.",
        _BARE_NEWLINE_ID,
        1,
        None,
    ),
    # A doubled pipe is a literal pipe, not a form separator.
    (
        "This is a text with | in it. Selector = 0.",
        (
            "{0}This is a text with || in it. Selector = 0.|{1}This is a text with || in it."
            " Selector = 1."
        ),
        0,
        None,
    ),
    # Empty plural sets, as a gettext catalogue stores an untranslated plural entry.
    ("", "|", 1, None),
    ("", "||", 1, None),
    # Fractional counts against the standard rules.
    ("1.5 liters", "%count% liter|%count% liters", 1.5, None),
    ("1.5 litre", "%count% litre|%count% litres", 1.5, "fr"),
    # Negative counts: the rules read the magnitude, the message the signed value.
    ("-1 degree", "%count% degree|%count% degrees", -1, None),
    ("-1 degré", "%count% degré|%count% degrés", -1, None),
    ("-1.5 degrees", "%count% degree|%count% degrees", -1.5, None),
    ("-1.5 degré", "%count% degré|%count% degrés", -1.5, "fr"),
    ("-2 degrees", "%count% degree|%count% degrees", -2, None),
    ("-2 degrés", "%count% degré|%count% degrés", -2, None),
]

_LANGCODE_ROWS = [
    pytest.param(1, ("ay", "bo", "cgg", "dz", "id", "ja", "jbo", "ka", "kk", "km", "ko", "ky")),
    pytest.param(2, ("nl", "fr", "en", "de", "de_GE", "hy", "hy_AM", "en_US_POSIX")),
    pytest.param(3, ("be", "bs", "cs", "hr")),
    pytest.param(4, ("cy", "mt", "sl")),
    pytest.param(6, ("ar",)),
    # The reference suite's documented failing languages: the shared plural table does not
    # give them the number of forms their locale documents yet. Strict, so a table that
    # starts covering one of them is noticed here.
    pytest.param(1, ("fa",), marks=pytest.mark.xfail(strict=True, reason="not in the table")),
    pytest.param(2, ("jbo",), marks=pytest.mark.xfail(strict=True, reason="not in the table")),
    pytest.param(3, ("cbs",), marks=pytest.mark.xfail(strict=True, reason="not in the table")),
    pytest.param(4, ("gd", "kw"), marks=pytest.mark.xfail(strict=True, reason="not in the table")),
    pytest.param(5, ("ga",), marks=pytest.mark.xfail(strict=True, reason="not in the table")),
]


class TranslatorTestCase:
    """What every translator that satisfies the contract does.

    Subclass it and return the translator under test::

        class TestMyTranslator(TranslatorTestCase):
            def create_translator(self) -> TranslatorInterface:
                return MyTranslator()

    The translator must also answer the locale-aware contract — ``set_locale`` and
    ``get_locale`` — with ``en`` as its default locale: the locale tests read and set it.
    """

    __test__: ClassVar[bool] = False  # the suite is a base class, not a test case of its own

    def create_translator(self) -> TranslatorInterface:
        """Return the translator the suite is to run against.

        Returns:
            A translator, freshly made: a test may change its locale, so no two tests share
            one.
        """
        raise NotImplementedError("a subclass returns the translator under test")

    @pytest.mark.parametrize(
        ("expected", "message_id", "parameters"),
        [
            ("Translation is great!", "Translation is great!", {}),
            ("Translation is awesome!", "Translation is %what%!", {"%what%": "awesome"}),
            (
                'He said "Translation is awesome!".',
                'He said "%what%".',
                {"%what%": _EchoedTranslatable("Translation is %what%!", {"%what%": "awesome"})},
            ),
        ],
    )
    def test_trans(self, expected: str, message_id: str, parameters: Mapping[str, object]) -> None:
        """Parameters are written into the message; a translatable one is translated first."""
        translator = self.create_translator()

        assert translator.trans(message_id, parameters) == expected

    @pytest.mark.parametrize(
        ("expected", "message_id", "count"),
        [
            ("There are no apples", _APPLES, 0),
            ("There is one apple", _APPLES, 1),
            ("There are 10 apples", _APPLES, 10),
            ("There are 0 apples", "There is 1 apple|There are %count% apples", 0),
            ("There is 1 apple", "There is 1 apple|There are %count% apples", 1),
            ("There are 10 apples", "There is 1 apple|There are %count% apples", 10),
            # A message coded with a fixed value is left alone, whatever the count.
            ("There are 2 apples", "There are 2 apples", 2),
        ],
    )
    def test_trans_choice_with_an_explicit_locale(
        self, expected: str, message_id: str, count: float
    ) -> None:
        """A ``%count%`` parameter picks the plural form under the locale passed in."""
        translator = self.create_translator()

        assert translator.trans(message_id, {"%count%": count}, locale="en") == expected

    @pytest.mark.parametrize(
        ("expected", "message_id", "count"),
        [
            ("There are no apples", _APPLES, 0),
            ("There is one apple", _APPLES, 1),
            ("There are 10 apples", _APPLES, 10),
        ],
    )
    def test_trans_choice_with_the_default_locale(
        self, expected: str, message_id: str, count: float
    ) -> None:
        """With no locale passed, the plural form follows the translator's own locale."""
        translator = self.create_translator()

        assert translator.trans(message_id, {"%count%": count}) == expected

    @pytest.mark.parametrize(
        ("expected", "message_id", "count"),
        [
            ("There are no apples", _APPLES, 0),
            ("There is one apple", _APPLES, 1),
            ("There are 10 apples", _APPLES, 10),
        ],
    )
    def test_trans_choice_with_en_us_posix(
        self, expected: str, message_id: str, count: float
    ) -> None:
        """``en_US_POSIX`` keeps its own two forms rather than falling back to ``en_US``."""
        translator = self.create_translator()
        _locale_aware(translator).set_locale("en_US_POSIX")

        assert translator.trans(message_id, {"%count%": count}) == expected

    def test_get_set_locale(self) -> None:
        """The locale starts at ``en`` and follows what ``set_locale`` is given."""
        translator = self.create_translator()
        aware = _locale_aware(translator)

        assert aware.get_locale() == "en"

        aware.set_locale("fr")

        assert aware.get_locale() == "fr"

    @pytest.mark.parametrize(
        ("expected", "count", "interval"),
        [
            ("foo", 3, "{1,2, 3 ,4}"),
            ("bar", 10, "{1,2, 3 ,4}"),
            ("bar", 3, "[1,2]"),
            ("foo", 1, "[1,2]"),
            ("foo", 2, "[1,2]"),
            ("bar", 1, "]1,2["),
            ("bar", 2, "]1,2["),
            ("foo", float("-inf"), "[-Inf,2["),
            ("foo", float("inf"), "[-2,+Inf]"),
        ],
    )
    def test_interval(self, expected: str, count: float, interval: str) -> None:
        """An interval names the counts it covers: a set, bounds, or an infinite side."""
        translator = self.create_translator()

        assert translator.trans(f"{interval} foo|[1,Inf[ bar", {"%count%": count}) == expected

    @pytest.mark.parametrize(("expected", "message_id", "count", "locale"), _CHOOSE_ROWS)
    def test_choose(self, expected: str, message_id: str, count: float, locale: str | None) -> None:
        """The form whose interval or rule position matches the count is the one written."""
        translator = self.create_translator()

        assert translator.trans(message_id, {"%count%": count}, locale=locale) == expected

    def test_return_message_if_exactly_one_standard_rule_is_given(self) -> None:
        """A single form with no pipe in it answers every count."""
        translator = self.create_translator()

        assert translator.trans("There are two apples", {"%count%": 2}) == "There are two apples"

    @pytest.mark.parametrize(
        ("message_id", "count"),
        [
            ("{0} There are no apples|{1} There is one apple", 2),
            ("{1} There is one apple|]1,Inf] There are %count% apples", 0),
            ("{1} There is one apple|]2,Inf] There are %count% apples", 2),
            ("{0} There are no apples|There is one apple", 2),
        ],
    )
    def test_throw_exception_if_matching_message_cannot_be_found(
        self, message_id: str, count: float
    ) -> None:
        """A count no form covers is refused, naming the message so it can be fixed."""
        translator = self.create_translator()

        with pytest.raises(InvalidArgumentError):
            _ = translator.trans(message_id, {"%count%": count})

    @pytest.mark.parametrize(("expected_form_count", "langcodes"), _LANGCODE_ROWS)
    def test_langcodes(self, expected_form_count: int, langcodes: tuple[str, ...]) -> None:
        """Across counts 0 to 199, a language distinguishes exactly its documented forms."""
        translator = self.create_translator()

        for langcode in langcodes:
            forms = {
                translator.trans(_FORM_PROBE, {"%count%": count}, locale=langcode)
                for count in range(200)
            }

            assert len(forms) == expected_form_count, (
                f"langcode {langcode!r} should distinguish {expected_form_count} plural forms"
            )
