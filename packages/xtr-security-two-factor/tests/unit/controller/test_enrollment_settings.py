"""What the deployment configured the enrolment routes with, as the guard reads it."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from xtr_security_two_factor.controller._enrollment_settings import EnrollmentSettings


def _settings() -> EnrollmentSettings:
    return EnrollmentSettings(
        page="/account/two-factor",
        csrf_token_id="two_factor_enrollment",
        csrf_parameter="_csrf_token",
        csrf_header="X-CSRF-Token",
        second_factor_methods=frozenset({"otp"}),
        result_lifetime=60,
        secret_display_lifetime=600,
    )


def test_it_keeps_what_it_was_given() -> None:
    settings = _settings()

    assert (settings.page, settings.second_factor_methods) == ("/account/two-factor", {"otp"})


def test_it_is_frozen() -> None:
    settings = _settings()

    with pytest.raises(FrozenInstanceError):
        settings.page = "/elsewhere"  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point
