"""Where each route of the step lives by default, and what it is called."""

from __future__ import annotations

import pytest

from xtr_security_two_factor._endpoint_paths import (
    EMAIL_RESEND_PATH,
    ENROLLMENT_STATUS_PATH,
    ROUTE_NAMES,
    TOTP_BEGIN_PATH,
)


def test_the_resend_lives_under_the_code_forms_paths() -> None:
    assert EMAIL_RESEND_PATH == "/2fa/email/resend"
    assert ROUTE_NAMES[EMAIL_RESEND_PATH] == "two_factor_email_resend"


def test_the_names_cannot_be_changed_by_a_reader() -> None:
    with pytest.raises(TypeError):
        ROUTE_NAMES[EMAIL_RESEND_PATH] = "another"  # pyright: ignore[reportIndexIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point


def test_every_name_belongs_to_the_step() -> None:
    assert all(name.startswith("two_factor_") for name in ROUTE_NAMES.values())


def test_the_enrolment_routes_live_apart_from_the_code_forms_paths() -> None:
    assert TOTP_BEGIN_PATH.startswith("/account/two-factor/")
    assert not TOTP_BEGIN_PATH.startswith("/2fa")


def test_the_status_lives_beside_the_enrolment_page_never_at_it() -> None:
    # The application renders its enrolment page at /account/two-factor.
    assert ENROLLMENT_STATUS_PATH == "/account/two-factor/status"
    assert ROUTE_NAMES[ENROLLMENT_STATUS_PATH] == "two_factor_enrollment_status"
    assert "/account/two-factor" not in ROUTE_NAMES


def test_no_two_routes_share_a_name() -> None:
    assert len(set(ROUTE_NAMES.values())) == len(ROUTE_NAMES)
