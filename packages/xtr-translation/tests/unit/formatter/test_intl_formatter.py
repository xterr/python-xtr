"""ICU message patterns formatted for a locale."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from typing import override

import pytest
from xtr_translation_contracts import InvalidArgumentError

from xtr_translation.formatter import IntlFormatter, IntlFormatterInterface

_GUEST_LIST = """{gender_of_host, select,
  female {{num_guests, plural, offset:1
      =0 {{host} does not give a party.}
      =1 {{host} invites {guest} to her party.}
      =2 {{host} invites {guest} and one other person to her party.}
     other {{host} invites {guest} as one of the # people invited to her party.}}}
  male   {{num_guests, plural, offset:1
      =0 {{host} does not give a party.}
      =1 {{host} invites {guest} to his party.}
      =2 {{host} invites {guest} and one other person to his party.}
     other {{host} invites {guest} as one of the # people invited to his party.}}}
  other {{num_guests, plural, offset:1
      =0 {{host} does not give a party.}
      =1 {{host} invites {guest} to their party.}
      =2 {{host} invites {guest} and one other person to their party.}
     other {{host} invites {guest} as one of the # people invited to their party.}}}}"""


@pytest.mark.parametrize(
    ("expected", "message", "arguments"),
    [
        ("There is one apple", "There is one apple", {}),
        # Arguments are named by string keys here, so positional arguments are named "0", "1"…
        (
            "4,560 monkeys on 123 trees make 37.073 monkeys per tree",
            (
                "{0,number,integer} monkeys on {1,number,integer} trees make {2,number} monkeys "
                "per tree"
            ),
            {"0": 4560, "1": 123, "2": 4560 / 123},
        ),
        ("", "", {}),
    ],
)
def test_format(expected: str, message: str, arguments: dict[str, object]) -> None:
    assert IntlFormatter().format_intl(message, "en", arguments).strip() == expected


def test_an_invalid_pattern_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="U_UNMATCHED_BRACES"):
        _ = IntlFormatter().format_intl("{foo", "en", {"0": 2})


def test_an_unknown_argument_type_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="U_ILLEGAL_ARGUMENT_ERROR"):
        _ = IntlFormatter().format_intl("{n, frobnicate}", "en", {"n": 1})


def test_a_value_the_pattern_cannot_format_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="U_INVALID_FORMAT_ERROR"):
        _ = IntlFormatter().format_intl("{n, number}", "en", {"n": "abc"})


def test_format_with_named_arguments() -> None:
    message = IntlFormatter().format_intl(
        _GUEST_LIST,
        "en",
        {"gender_of_host": "male", "num_guests": 10, "host": "Fabien", "guest": "Guilherme"},
    )

    assert message == "Fabien invites Guilherme as one of the 9 people invited to his party."


@pytest.mark.parametrize(
    ("expected", "message", "parameters"),
    [
        ("Hello Fab", "Hello {name}", {"name": "Fab"}),
        ("Hello Fab", "Hello {name}", {"%name%": "Fab"}),
        ("Hello Fab", "Hello {name}", {"{{ name }}": "Fab"}),
    ],
)
def test_percents_and_brackets_are_trimmed(
    expected: str, message: str, parameters: dict[str, object]
) -> None:
    formatter = IntlFormatter()

    assert isinstance(formatter, IntlFormatterInterface)
    assert formatter.format_intl(message, "en", parameters) == expected


def test_plural_forms_follow_the_locale() -> None:
    pattern = "{n, plural, one {# file} other {# files}}"

    assert IntlFormatter().format_intl(pattern, "en", {"n": 1}) == "1 file"
    assert IntlFormatter().format_intl(pattern, "en", {"n": 2}) == "2 files"


def test_no_parameters_formats_the_pattern_alone() -> None:
    assert IntlFormatter().format_intl("Hello", "en") == "Hello"


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (None, "None"),
        ([1, 2], "[1, 2]"),
        (Decimal("12345.678"), "12,345.678"),
        (10**30, "1,000,000,000,000,000,000,000,000,000,000"),
    ],
)
def test_values_icu_cannot_take_are_written_as_text(value: object, expected: str) -> None:
    assert IntlFormatter().format_intl("{v}", "en", {"v": value}) == expected


def test_an_arbitrary_object_is_written_as_its_text() -> None:
    class _Named:
        @override
        def __str__(self) -> str:
            return "named"

    assert IntlFormatter().format_intl("{v}", "en", {"v": _Named()}) == "named"


def test_dates_are_formatted_for_the_locale() -> None:
    formatter = IntlFormatter()

    assert formatter.format_intl("{d, date, short}", "en", {"d": date(2024, 1, 2)}) == "1/2/24"
    # Noon, so the day is the same in whichever time zone the process formats it.
    noon = datetime(2024, 1, 2, 12, tzinfo=UTC)
    assert formatter.format_intl("{d, date, long}", "en", {"d": noon}) == "January 2, 2024"


def test_a_pattern_is_parsed_once_per_locale() -> None:
    formatter = IntlFormatter()

    _ = formatter.format_intl("{n, number}", "en", {"n": 1000})
    _ = formatter.format_intl("{n, number}", "en", {"n": 2000})
    _ = formatter.format_intl("{n, number}", "de", {"n": 1000})

    assert len(formatter._cache) == 2


def test_the_parsed_patterns_kept_are_bounded() -> None:
    formatter = IntlFormatter()

    for index in range(4100):
        _ = formatter.format_intl("{n, number}", f"zz{index}", {"n": 1})

    assert len(formatter._cache) <= 4096


def test_the_locale_shapes_the_output() -> None:
    assert IntlFormatter().format_intl("{n, number}", "de", {"n": 1000.5}) == "1.000,5"
