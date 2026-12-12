"""Reading what an enrolment page is rendered from, for the request rendering it."""

from __future__ import annotations

import pytest
from xtr_security_core.exception import AccessDeniedError

from tests.support.encryption import KEY
from tests.support.enrollments import Enrolling
from tests.support.models import EARLIER, an_email_credential
from tests.support.wiring import OneServiceLocator, an_empty_locator
from xtr_security_two_factor.controller._enrollment_page import EnrollmentPage
from xtr_security_two_factor.encryption.aes_gcm_secret_encrypter import AesGcmSecretEncrypter
from xtr_security_two_factor.enrollment._enrollment_results import EnrollmentResult, keep_result
from xtr_security_two_factor.totp.totp_authenticator import TotpAuthenticator
from xtr_security_two_factor.totp.totp_enrollment import TotpEnrollment

pytestmark = pytest.mark.anyio

_PATHS = {"two_factor_totp_begin": "/account/two-factor/totp"}


def _totp(enrolling: Enrolling) -> TotpEnrollment:
    return TotpEnrollment(
        enrolling.totp_credentials,
        AesGcmSecretEncrypter([KEY]),
        TotpAuthenticator(clock=enrolling.clock),
        enrolling.event_dispatcher,
        clock=enrolling.clock,
    )


def _page(enrolling: Enrolling, *, enabled: bool = True) -> EnrollmentPage:
    return EnrollmentPage(
        enrolling.guard(),
        OneServiceLocator(_totp(enrolling)).as_locator(),
        enrolling.clock,
        enabled=enabled,
    )


async def test_the_page_tells_the_factors_the_paths_and_the_forms_token() -> None:
    enrolling = Enrolling()
    await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))
    now = int(enrolling.clock.now().timestamp())
    _ = enrolling.signed_in({"pwd": now, "otp": now})

    context = await _page(enrolling).context_of(await enrolling.request(), _PATHS)

    assert context.status.email_recipient == "a***@e***.com"
    assert context.paths == _PATHS
    assert (context.csrf_token_id, context.recent) == ("two_factor_enrollment", True)


async def test_the_app_begun_is_shown_to_a_recent_sign_in() -> None:
    enrolling = Enrolling()
    user = enrolling.signed_in().get_user()
    assert user is not None
    state = await _totp(enrolling).begin(user)

    context = await _page(enrolling).context_of(await enrolling.request(), _PATHS)

    assert (context.totp_provisioning_uri, context.totp_secret) == (
        state.provisioning_uri,
        state.secret,
    )


async def test_the_app_begun_is_never_shown_to_a_sign_in_no_longer_recent() -> None:
    enrolling = Enrolling()
    user = enrolling.signed_in().get_user()
    assert user is not None
    enrolling.clock.sleep(2 * 3600 + 1)
    _ = await _totp(enrolling).begin(user)

    context = await _page(enrolling).context_of(await enrolling.request(), _PATHS)

    assert (context.recent, context.totp_secret) == (False, None)


async def test_a_sign_in_whose_step_was_skipped_is_told_so() -> None:
    enrolling = Enrolling()
    await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))
    _ = enrolling.signed_in()

    context = await _page(enrolling).context_of(await enrolling.request(), _PATHS)

    assert (context.recent, context.second_factor_required) == (False, True)


async def test_the_last_outcome_is_told_once() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    await keep_result(enrolling.session, EnrollmentResult("a", outcome="removed"))

    first = await _page(enrolling).context_of(await enrolling.request(), _PATHS)
    again = await _page(enrolling).context_of(await enrolling.request(), _PATHS)

    assert (first.action, first.outcome, again.outcome) == ("a", "removed", None)


@pytest.mark.parametrize("enabled", [False, True], ids=["routes-off", "no-step"])
async def test_with_nothing_to_manage_the_page_shows_no_factor(enabled: bool) -> None:
    enrolling = Enrolling(firewall=None if enabled else Enrolling().firewall)
    _ = enrolling.signed_in()
    page = EnrollmentPage(
        enrolling.guard(),
        an_empty_locator(TotpEnrollment),
        enrolling.clock,
        enabled=enabled,
    )

    context = await page.context_of(await enrolling.request(), _PATHS)

    assert (context.status.totp_offered, context.recent) == (False, False)


async def test_a_sign_in_not_finished_is_denied() -> None:
    enrolling = Enrolling()

    with pytest.raises(AccessDeniedError):
        _ = await _page(enrolling).context_of(await enrolling.request(), _PATHS)


def test_its_reading_names_whether_the_routes_serve() -> None:
    assert repr(_page(Enrolling(), enabled=False)) == "EnrollmentPage(enabled=False)"
