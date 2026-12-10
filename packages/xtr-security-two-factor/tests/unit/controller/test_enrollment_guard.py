"""What every enrolment action asks of a request before it changes a user's factors."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest
from xtr_http_kernel.bridge import Response
from xtr_rate_limiter import InMemoryStorage, LimiterConfig, RateLimiterFactory
from xtr_security_core.authorization.voter.access import Access
from xtr_security_core.exception import AccessDeniedError
from xtr_security_http.authentication import FactorChangeStanding
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util.target_path import get_target_path

from tests.support.enrollments import PAGE, Enrolling, a_response
from tests.support.factor_change_guards import FixedFactorChangeGuard
from tests.support.models import EARLIER, a_totp_credential, an_email_credential
from tests.support.submissions import FORM
from tests.support.translators import DomainNamingTranslator
from xtr_security_two_factor._two_factor_firewall import TwoFactorFirewall
from xtr_security_two_factor.controller._admitted import Admitted
from xtr_security_two_factor.enrollment._enrollment_results import (
    EnrollmentResult,
    keep_result,
    take_result,
)
from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface

pytestmark = pytest.mark.anyio

#: How long a sign-in stays recent: the trust resolver's default window.
_RECENT_WINDOW = 2 * 3600

_ACTION = "two_factor_totp_begin"

RECENT = FactorChangeStanding.RECENT
SECOND_FACTOR_REQUIRED = FactorChangeStanding.SECOND_FACTOR_REQUIRED
REAUTHENTICATION_REQUIRED = FactorChangeStanding.REAUTHENTICATION_REQUIRED


async def _document(answered: Response) -> dict[str, object]:
    return cast("dict[str, object]", json.loads(await answered.get_body().get_contents()))


async def _standing(enrolling: Enrolling, token: TokenInterface) -> FactorChangeStanding:
    user, firewall = token.get_user(), enrolling.firewall
    assert user is not None
    assert firewall is not None
    return await enrolling.guard().standing(token, user, firewall)


async def _admitted(enrolling: Enrolling) -> Admitted:
    admitted = await enrolling.guard().admit(
        await enrolling.request(),
        a_response(),
        action=_ACTION,
    )
    assert isinstance(admitted, Admitted)
    return admitted


# Who signed in


async def test_a_finished_sign_in_on_a_firewall_running_the_step_is_read() -> None:
    enrolling = Enrolling()
    token = enrolling.signed_in()

    signed_in = await enrolling.guard().signed_in(await enrolling.request())

    assert signed_in is not None
    assert signed_in[1] is token
    assert signed_in[2] == TwoFactorFirewall("main", "default")


async def test_a_firewall_running_no_step_reads_as_none() -> None:
    enrolling = Enrolling(firewall=None)
    _ = enrolling.signed_in()

    assert await enrolling.guard().signed_in(await enrolling.request()) is None


@pytest.mark.parametrize("remembered", [True, False], ids=["remembered", "nobody"])
async def test_a_sign_in_not_finished_is_denied(remembered: bool) -> None:
    enrolling = Enrolling()
    if remembered:
        _ = enrolling.signed_in(remembered=True)

    with pytest.raises(AccessDeniedError):
        _ = await enrolling.guard().signed_in(await enrolling.request())


# Forgery


async def test_an_exactly_json_request_of_a_recent_sign_in_is_admitted() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    admitted = await _admitted(enrolling)

    assert admitted.as_json is True


async def test_a_form_carrying_its_token_is_admitted() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    admitted = await enrolling.guard().admit(
        await enrolling.request(media_type=FORM, with_token=True),
        a_response(),
        action=_ACTION,
    )

    assert isinstance(admitted, Admitted)
    assert admitted.as_json is False


@pytest.mark.parametrize("media_type", [FORM, "text/plain; charset=json"])
async def test_a_request_carrying_no_token_is_refused(media_type: str) -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    refused = await enrolling.guard().admit(
        await enrolling.request(media_type=media_type),
        a_response(),
        action=_ACTION,
    )

    assert isinstance(refused, Response)
    assert refused.get_status_code() == 403


async def test_a_refused_client_preferring_json_is_told_why_in_its_language() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    request = (await enrolling.request(media_type=FORM)).with_header("Accept", "application/json")

    refused = await enrolling.guard(translator=DomainNamingTranslator()).admit(
        request,
        a_response(),
        action=_ACTION,
    )

    assert isinstance(refused, Response)
    document = await _document(refused)
    assert document["error"] == "invalid_csrf_token"
    assert cast("str", document["message"]).startswith("two_factor: ")


async def test_with_no_token_manager_a_form_is_refused_whatever_it_carries() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    refused = await enrolling.guard(csrf=False).admit(
        await enrolling.request(media_type=FORM, with_token=True),
        a_response(),
        action=_ACTION,
    )

    assert isinstance(refused, Response)
    assert refused.get_status_code() == 403


async def test_a_firewall_running_no_step_answers_not_found() -> None:
    enrolling = Enrolling(firewall=None)
    _ = enrolling.signed_in()

    answered = await enrolling.guard().admit(
        await enrolling.request(),
        a_response(),
        action=_ACTION,
    )

    assert isinstance(answered, Response)
    assert answered.get_status_code() == 404


# Recency


async def test_a_password_alone_is_recent_while_no_factor_is_held() -> None:
    enrolling = Enrolling()

    assert await _standing(enrolling, enrolling.signed_in()) == RECENT


async def test_the_standing_is_the_one_the_familys_guard_gives_in_the_firewalls_realm() -> None:
    enrolling = Enrolling()
    token = enrolling.signed_in()
    guard = FixedFactorChangeGuard(SECOND_FACTOR_REQUIRED)

    refused = await enrolling.guard(factor_change_guard=guard).admit(
        await enrolling.request(),
        a_response(),
        action=_ACTION,
    )

    assert isinstance(refused, Response)
    assert (await _document(refused))["error"] == "second_factor_required"
    assert [(asked[0], asked[2], asked[3]) for asked in guard.asked] == [
        (token, "main", "default"),
    ]


@pytest.mark.parametrize("held", ["app", "address"])
async def test_a_password_alone_cannot_change_a_factor_held(held: str) -> None:
    enrolling = Enrolling()
    if held == "app":
        await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    else:
        await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))

    assert await _standing(enrolling, enrolling.signed_in()) == SECOND_FACTOR_REQUIRED


async def test_a_second_factor_proven_with_the_password_is_recent() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    now = int(enrolling.clock.now().timestamp())

    assert await _standing(enrolling, enrolling.signed_in({"pwd": now, "otp": now})) == RECENT


async def test_a_browser_trusted_to_skip_the_step_signs_in_again() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))

    standing = await _standing(enrolling, enrolling.signed_in(trusted=True))

    assert standing == REAUTHENTICATION_REQUIRED


async def test_a_sign_in_past_its_window_signs_in_again() -> None:
    enrolling = Enrolling()
    now = int(enrolling.clock.now().timestamp())
    token = enrolling.signed_in({"pwd": now, "otp": now})
    enrolling.clock.sleep(_RECENT_WINDOW + 1)

    assert await _standing(enrolling, token) == REAUTHENTICATION_REQUIRED


async def test_a_client_speaking_json_whose_step_was_skipped_is_told_so() -> None:
    enrolling = Enrolling()
    await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))
    _ = enrolling.signed_in()

    refused = await enrolling.guard().admit(await enrolling.request(), a_response(), action=_ACTION)

    assert isinstance(refused, Response)
    assert refused.get_status_code() == 403
    assert (await _document(refused))["error"] == "second_factor_required"


async def test_a_form_whose_step_was_skipped_is_told_so_on_the_page() -> None:
    enrolling = Enrolling()
    await enrolling.email_credentials.save(an_email_credential(confirmed_at=EARLIER))
    _ = enrolling.signed_in()

    refused = await enrolling.guard().admit(
        await enrolling.request(media_type=FORM, with_token=True),
        a_response(),
        action=_ACTION,
    )

    assert isinstance(refused, Response)
    assert refused.get_header_line("Location") == PAGE
    assert await take_result(enrolling.session, 0) == EnrollmentResult(
        _ACTION,
        error="second_factor_required",
    )


async def test_a_client_speaking_json_no_longer_recent_is_told_to_sign_in_again() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    enrolling.clock.sleep(_RECENT_WINDOW + 1)

    refused = await enrolling.guard().admit(await enrolling.request(), a_response(), action=_ACTION)

    assert isinstance(refused, Response)
    assert (await _document(refused))["error"] == "reauthentication_required"


async def test_a_client_told_to_sign_in_again_has_its_session_asked_to_re_authenticate() -> None:
    enrolling = Enrolling()
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    _ = enrolling.signed_in(trusted=True)

    _ = await enrolling.guard().admit(await enrolling.request(), a_response(), action=_ACTION)

    marked = await enrolling.session.get(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE)
    assert marked == "IS_AUTHENTICATED_RECENTLY"


async def test_a_form_no_longer_recent_is_denied_as_a_recency_rule_denies_it() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    enrolling.clock.sleep(_RECENT_WINDOW + 1)

    with pytest.raises(AccessDeniedError) as denied:
        _ = await enrolling.guard().admit(
            await enrolling.request(media_type=FORM, with_token=True),
            a_response(),
            action=_ACTION,
        )

    decision = denied.value.access_decision
    assert decision is not None
    assert tuple(denied.value.attributes) == ("IS_AUTHENTICATED_RECENTLY",)
    assert [(vote.result, vote.re_authentication_attribute) for vote in decision.votes] == [
        (Access.DENIED, "IS_AUTHENTICATED_RECENTLY"),
    ]
    assert await get_target_path(enrolling.session, "main") == PAGE


# Counting, proving, answering


async def test_a_code_is_counted_on_the_firewalls_count_until_the_limit() -> None:
    enrolling = Enrolling(firewall=TwoFactorFirewall("main", "default", throttling="counted"))
    enrolling.throttling = TwoFactorThrottlingListener(
        RateLimiterFactory(
            "count",
            LimiterConfig("fixed_window", limit=1, interval="1 hour"),
            InMemoryStorage(enrolling.clock),
            clock=enrolling.clock,
        ),
        "a-throttling-secret-of-32-bytes-at-least",
        firewall_name="main",
        context_key="main",
        realm="default",
        clock=enrolling.clock,
    )
    _ = enrolling.signed_in()
    admitted = await _admitted(enrolling)
    guard = enrolling.guard()

    first, second = await guard.throttled(admitted), await guard.throttled(admitted)

    assert first == 0
    assert second > 0


async def test_a_firewall_counting_no_code_counts_nothing() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    assert await enrolling.guard().throttled(await _admitted(enrolling)) == 0


async def test_a_confirmed_code_proves_the_second_factor_as_of_the_sign_in_never_now() -> None:
    enrolling = Enrolling()
    token = enrolling.signed_in()
    signed_in_at = token.get_authentication_proofs()["pwd"]
    admitted = await _admitted(enrolling)
    enrolling.clock.sleep(10)

    enrolling.guard().prove_second_factor(admitted)

    assert token.get_authentication_proofs() == {"pwd": signed_in_at, "otp": signed_in_at}
    assert enrolling.token_storage.get_token() is token


async def test_a_sign_in_proven_by_a_second_factor_keeps_its_proofs() -> None:
    enrolling = Enrolling()
    now = int(enrolling.clock.now().timestamp())
    token = enrolling.signed_in({"pwd": now, "otp": now - 60})
    admitted = await _admitted(enrolling)
    enrolling.clock.sleep(10)

    enrolling.guard().prove_second_factor(admitted)

    assert token.get_authentication_proofs() == {"pwd": now, "otp": now - 60}


async def test_a_sign_in_stating_mfa_gains_no_proof_from_a_confirmed_code() -> None:
    enrolling = Enrolling()
    now = int(enrolling.clock.now().timestamp())
    token = enrolling.signed_in({"pop": now, "mfa": now})
    admitted = await _admitted(enrolling)

    enrolling.guard().prove_second_factor(admitted)

    assert token.get_authentication_proofs() == {"pop": now, "mfa": now}


async def test_a_first_factor_confirmed_lets_the_same_session_go_on_changing_factors() -> None:
    enrolling = Enrolling()
    token = enrolling.signed_in()
    admitted = await _admitted(enrolling)
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))

    enrolling.guard().prove_second_factor(admitted)

    assert await _standing(enrolling, token) == RECENT


async def test_a_confirmed_code_never_keeps_a_sign_in_recent_past_its_window() -> None:
    enrolling = Enrolling()
    token = enrolling.signed_in()
    enrolling.clock.sleep(_RECENT_WINDOW - 10)
    admitted = await _admitted(enrolling)
    await enrolling.totp_credentials.save(a_totp_credential(confirmed_at=EARLIER))
    enrolling.guard().prove_second_factor(admitted)

    enrolling.clock.sleep(20)

    assert await _standing(enrolling, token) == REAUTHENTICATION_REQUIRED


# An outcome kept past its end


async def test_an_outcome_kept_past_its_end_is_dropped_as_an_action_starts() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    now = int(enrolling.clock.now().timestamp())
    await keep_result(
        enrolling.session,
        EnrollmentResult("two_factor_backup_codes_generate", outcome="generated"),
        expires_at=now + 60,
    )
    enrolling.clock.sleep(61)

    _ = await _admitted(enrolling)

    assert await enrolling.session.has("_two_factor.enrollment_result") is False


async def test_an_outcome_still_running_is_kept_as_an_action_starts() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    now = int(enrolling.clock.now().timestamp())
    await keep_result(
        enrolling.session,
        EnrollmentResult("two_factor_backup_codes_generate", outcome="generated"),
        expires_at=now + 60,
    )

    _ = await enrolling.guard().signed_in(await enrolling.request())

    assert await enrolling.session.has("_two_factor.enrollment_result") is True


async def test_what_an_action_did_is_answered_in_json() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()

    answered = await enrolling.guard().done(
        await _admitted(enrolling),
        a_response(),
        action=_ACTION,
        outcome="begun",
        status=201,
    )

    assert answered.get_status_code() == 201
    assert await _document(answered) == {"status": "begun"}


async def test_what_a_form_did_is_kept_for_the_page_and_the_form_sent_back() -> None:
    enrolling = Enrolling()
    _ = enrolling.signed_in()
    admitted = await enrolling.guard().admit(
        await enrolling.request(media_type=FORM, with_token=True),
        a_response(),
        action=_ACTION,
    )
    assert isinstance(admitted, Admitted)

    answered = await enrolling.guard().done(
        admitted,
        a_response(),
        action="two_factor_backup_codes_generate",
        outcome="generated",
        status=201,
        backup_codes=("a", "b"),
    )

    now = int(enrolling.clock.now().timestamp())
    assert answered.get_header_line("Location") == PAGE
    assert await take_result(enrolling.session, now + 61) is None


async def test_its_reading_names_the_page() -> None:
    guard = Enrolling().guard()

    assert repr(guard) == f"EnrollmentGuard(page={PAGE!r})"
    assert guard.settings.page == PAGE
    assert guard.translator is None
