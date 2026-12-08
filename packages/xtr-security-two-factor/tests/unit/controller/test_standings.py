"""Where a finished sign-in stands, as the enrolment routes weigh whether it may change factors."""

from __future__ import annotations

from xtr_security_two_factor.controller._standings import (
    REAUTHENTICATION_REQUIRED,
    RECENT,
    SECOND_FACTOR_REQUIRED,
)


def test_each_standing_is_named_as_a_refusal_answers_it() -> None:
    assert (RECENT, SECOND_FACTOR_REQUIRED, REAUTHENTICATION_REQUIRED) == (
        "recent",
        "second_factor_required",
        "reauthentication_required",
    )
