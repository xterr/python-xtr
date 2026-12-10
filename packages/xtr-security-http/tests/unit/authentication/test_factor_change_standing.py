"""Where a finished sign-in stands, as a guard weighs whether it may change a user's factors."""

from __future__ import annotations

from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding


def test_each_standing_reads_as_the_error_code_a_route_answers() -> None:
    assert [str(standing) for standing in FactorChangeStanding] == [
        "recent",
        "reauthentication_required",
        "second_factor_required",
    ]


def test_a_standing_compares_equal_to_its_code() -> None:
    assert FactorChangeStanding("second_factor_required") is (
        FactorChangeStanding.SECOND_FACTOR_REQUIRED
    )
