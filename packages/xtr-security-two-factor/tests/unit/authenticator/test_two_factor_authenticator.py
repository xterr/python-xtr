"""The authenticator of the second step: a code submitted for a pending sign-in."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock
from xtr_http_message.factory import HttpFactory
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.exception import AuthenticationServiceError
from xtr_security_http.authenticator.debug.unsupported_reasons import UnsupportedReasons
from xtr_security_http.authenticator.interactive_authenticator_interface import (
    InteractiveAuthenticatorInterface,
)
from xtr_security_http.authenticator.passport.badge.csrf_token_badge import CsrfTokenBadge
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.announcements import Announcements
from tests.support.answers import FAILED, FINISHED, OWED, Answers
from tests.support.sign_in import a_first_factor_token, a_passport, a_user
from tests.support.submissions import JSON, a_submission
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authenticator.passport.badge.trusted_device_badge import (
    TrustedDeviceBadge,
)
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.authenticator.two_factor_authenticator import TwoFactorAuthenticator
from xtr_security_two_factor.event import (
    TwoFactorAuthenticationAttemptEvent,
    TwoFactorAuthenticationCompleteEvent,
    TwoFactorAuthenticationFailureEvent,
    TwoFactorAuthenticationRequiredEvent,
    TwoFactorAuthenticationSuccessEvent,
)
from xtr_security_two_factor.exception import (
    ExpiredTwoFactorAuthenticationError,
    InvalidTwoFactorCodeError,
    TwoFactorProviderLogicError,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_http.authenticator.passport.passport import Passport

pytestmark = pytest.mark.anyio

#: When the pending steps of these tests started.
_NOW = 1_700_000_000

#: How many seconds the pending steps of these tests last.
_LIFETIME = 600


def _announcements() -> Announcements:
    return Announcements(
        TwoFactorAuthenticationAttemptEvent,
        TwoFactorAuthenticationSuccessEvent,
        TwoFactorAuthenticationRequiredEvent,
        TwoFactorAuthenticationCompleteEvent,
        TwoFactorAuthenticationFailureEvent,
    )


def _pending(
    provider_names: Sequence[str] = ("totp",),
    firewall_name: str = "main",
) -> TwoFactorToken:
    """Return a pending sign-in whose providers were all prepared: their codes were sent."""
    pending = TwoFactorToken(a_first_factor_token(), firewall_name, provider_names, _NOW)
    for provider_name in provider_names:
        pending.set_two_factor_provider_prepared(provider_name)
    return pending


def _storing(token: TokenInterface | None) -> TokenStorage:
    storage = TokenStorage()
    storage.set_token(token)
    return storage


def _authenticator(
    storage: TokenStorage | None = None,
    *,
    announcements: Announcements | None = None,
    answers: Answers | None = None,
    post_only: bool = True,
    multi_factor: bool = False,
    enable_csrf: bool = False,
    seconds_later: int = 0,
    trusted_devices: bool = False,
    remember_me_sets_trusted: bool = False,
) -> TwoFactorAuthenticator:
    answering = answers if answers is not None else Answers()
    return TwoFactorAuthenticator(
        storage if storage is not None else _storing(_pending()),
        (announcements if announcements is not None else _announcements()).dispatcher,
        HttpUtils(HttpFactory()),
        success_handler=answering,
        failure_handler=answering,
        authentication_required_handler=answering,
        firewall_name="main",
        check_path="/2fa_check",
        post_only=post_only,
        auth_code_parameter_name="_auth_code",
        multi_factor=multi_factor,
        pending_lifetime=_LIFETIME,
        enable_csrf=enable_csrf,
        csrf_parameter="_csrf_token",
        csrf_token_id="two_factor",
        trusted_devices=trusted_devices,
        remember_me_sets_trusted=remember_me_sets_trusted,
        clock=MockClock(datetime.fromtimestamp(_NOW + seconds_later, tz=UTC)),
    )


def _credentials_of(passport: Passport) -> TwoFactorCodeCredentials:
    credentials = passport.get_badge(TwoFactorCodeCredentials)
    assert credentials is not None
    return credentials


def _proven(passport_of: TwoFactorToken) -> Passport:
    """Return a passport carrying a code submitted for ``passport_of``."""
    passport = a_passport(passport_of.get_user())
    _ = passport.add_badge(TwoFactorCodeCredentials(passport_of, "123456"))
    return passport


# What it handles


def test_it_handles_a_submission_of_the_code_form() -> None:
    assert _authenticator().supports(a_submission()) is True


def test_it_leaves_a_get_of_the_check_path_alone_while_only_a_post_submits() -> None:
    reasons = UnsupportedReasons()
    request = a_submission(method="GET").with_attribute(
        SecurityRequestAttributes.UNSUPPORTED_REASONS,
        reasons,
    )

    assert _authenticator().supports(request) is False
    assert reasons.all() == (
        'the request method is "GET", and the "post_only" option requires POST',
    )


def test_it_handles_a_get_of_the_check_path_when_any_method_submits() -> None:
    assert _authenticator(post_only=False).supports(a_submission(method="GET")) is True


@pytest.mark.parametrize(
    "request_",
    [a_submission(method="GET"), a_submission("/login")],
    ids=["get", "another-path"],
)
def test_it_leaves_a_request_alone_with_nobody_listening_for_why(
    request_: ServerRequestInterface,
) -> None:
    assert _authenticator().supports(request_) is False


def test_it_leaves_another_path_alone() -> None:
    reasons = UnsupportedReasons()
    request = a_submission("/login").with_attribute(
        SecurityRequestAttributes.UNSUPPORTED_REASONS,
        reasons,
    )

    assert _authenticator().supports(request) is False
    assert reasons.all() == (
        'the request path "/login" does not match the "check_path" option "/2fa_check"',
    )


# The passport


async def test_a_submission_with_no_pending_sign_in_is_refused() -> None:
    with pytest.raises(AuthenticationServiceError, match="no two-factor authentication"):
        _ = await _authenticator(_storing(a_first_factor_token())).authenticate(a_submission())


async def test_a_pending_sign_in_a_firewall_sharing_the_context_began_is_proven() -> None:
    # The storage holds the security context's token: the bundle lets only a
    # firewall running the same step share it.
    pending = _pending(firewall_name="admin")

    passport = await _authenticator(_storing(pending)).authenticate(a_submission())

    assert _credentials_of(passport).get_two_factor_token() is pending


async def test_a_submission_within_the_pending_lifetime_is_read() -> None:
    authenticator = _authenticator(seconds_later=_LIFETIME - 1)

    passport = await authenticator.authenticate(a_submission(fields={"_auth_code": "123456"}))

    assert _credentials_of(passport).get_code() == "123456"


async def test_a_submission_for_a_pending_sign_in_past_its_lifetime_is_refused() -> None:
    authenticator = _authenticator(seconds_later=_LIFETIME)

    with pytest.raises(ExpiredTwoFactorAuthenticationError):
        _ = await authenticator.authenticate(a_submission(fields={"_auth_code": "123456"}))


async def test_a_pending_sign_in_past_its_lifetime_is_dropped() -> None:
    storage = _storing(_pending())

    with pytest.raises(ExpiredTwoFactorAuthenticationError):
        _ = await _authenticator(storage, seconds_later=_LIFETIME).authenticate(a_submission())

    assert storage.get_token() is None


async def test_the_attempt_is_announced_before_anything_checks_it() -> None:
    pending = _pending()
    announcements = _announcements()
    request = a_submission(fields={"_auth_code": "123456"})

    _ = await _authenticator(_storing(pending), announcements=announcements).authenticate(request)

    assert announcements.events == [TwoFactorAuthenticationAttemptEvent(request, pending, "main")]


async def test_the_code_submitted_is_carried_for_the_pending_sign_in() -> None:
    pending = _pending()

    passport = await _authenticator(_storing(pending)).authenticate(
        a_submission(fields={"_auth_code": "123456"}),
    )

    credentials = _credentials_of(passport)
    assert credentials.get_two_factor_token() is pending
    assert credentials.get_code() == "123456"


async def test_a_code_submitted_in_a_document_is_carried() -> None:
    passport = await _authenticator().authenticate(
        a_submission(fields={"_auth_code": "123456"}, media_type=JSON),
    )

    assert _credentials_of(passport).get_code() == "123456"


async def test_a_code_missing_is_carried_as_one_no_provider_accepts() -> None:
    passport = await _authenticator().authenticate(a_submission(fields={}))

    assert _credentials_of(passport).get_code() == ""


async def test_the_passport_names_and_loads_the_pending_sign_ins_user() -> None:
    user = a_user("bob")
    pending = TwoFactorToken(a_first_factor_token(user), "main", ["totp"], _NOW)

    passport = await _authenticator(_storing(pending)).authenticate(a_submission(fields={}))

    assert passport.get_user_badge().get_user_identifier() == "bob"
    assert await passport.get_user() is user


async def test_a_remember_me_cookie_held_back_is_asked_for_again() -> None:
    pending = _pending()
    pending.set_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME, value=True)

    passport = await _authenticator(_storing(pending)).authenticate(a_submission(fields={}))

    badge = passport.get_badge(RememberMeBadge)
    assert badge is not None
    assert badge.is_enabled()


async def test_no_remember_me_cookie_is_asked_for_unless_one_was_held_back() -> None:
    passport = await _authenticator().authenticate(a_submission(fields={}))

    assert not passport.has_badge(RememberMeBadge)


async def test_the_forgery_token_is_carried_when_the_form_has_one() -> None:
    passport = await _authenticator(enable_csrf=True).authenticate(
        a_submission(fields={"_csrf_token": "forged?"}),
    )

    badge = passport.get_badge(CsrfTokenBadge)
    assert badge is not None
    assert badge.get_csrf_token_id() == "two_factor"
    assert badge.get_csrf_token() == "forged?"


async def test_no_forgery_token_is_carried_when_the_form_has_none() -> None:
    passport = await _authenticator().authenticate(a_submission(fields={"_csrf_token": "x"}))

    assert not passport.has_badge(CsrfTokenBadge)


# The token


async def test_a_proven_code_hands_back_the_first_factors_token() -> None:
    pending = _pending()

    token = await _authenticator().create_token(_proven(pending), "main")

    assert token is pending.get_authenticated_token()


async def test_the_first_factors_token_is_marked_complete_once_the_login_succeeded() -> None:
    authenticator = _authenticator()
    token = await authenticator.create_token(_proven(_pending()), "main")

    _ = await authenticator.on_authentication_success(a_submission(), token, "main")

    assert token.get_attribute(TwoFactorTokenAttributes.COMPLETE) is True


async def test_a_login_failing_after_the_code_leaves_the_wrapped_token_unmarked() -> None:
    # The post-check refused the account: the success never came, and the
    # pending sign-in still wraps the first factor's token.
    pending = _pending()

    _ = await _authenticator().create_token(_proven(pending), "main")

    assert not pending.get_authenticated_token().has_attribute(TwoFactorTokenAttributes.COMPLETE)


async def test_a_finished_sign_in_of_another_token_is_not_marked() -> None:
    authenticator = _authenticator()
    _ = await authenticator.create_token(_proven(_pending()), "main")
    other = a_first_factor_token()

    _ = await authenticator.on_authentication_success(a_submission(), other, "main")

    assert not other.has_attribute(TwoFactorTokenAttributes.COMPLETE)


async def test_one_factor_proven_completes_a_sign_in_owing_several() -> None:
    pending = _pending(("totp", "email"))

    token = await _authenticator().create_token(_proven(pending), "main")

    assert token is pending.get_authenticated_token()


async def test_a_factor_still_owed_keeps_the_pending_token_when_all_are_asked_for() -> None:
    pending = _pending(("totp", "email"))

    token = await _authenticator(multi_factor=True).create_token(_proven(pending), "main")

    assert token is pending


async def test_the_last_factor_proven_completes_the_sign_in_when_all_are_asked_for() -> None:
    pending = _pending(("email",))

    token = await _authenticator(multi_factor=True).create_token(_proven(pending), "main")

    assert token is pending.get_authenticated_token()


async def test_the_proven_provider_is_not_recorded_while_the_login_may_still_fail() -> None:
    pending = _pending(("totp", "email"))

    _ = await _authenticator(multi_factor=True).create_token(_proven(pending), "main")

    assert pending.get_two_factor_providers() == ("totp", "email")


async def test_a_passport_it_did_not_build_is_refused() -> None:
    with pytest.raises(AuthenticationServiceError, match="no two-factor code"):
        _ = await _authenticator().create_token(a_passport(), "main")


# The answers


async def test_a_finished_sign_in_is_answered_by_the_success_handler() -> None:
    response = await _authenticator().on_authentication_success(
        a_submission(),
        a_first_factor_token(),
        "main",
    )

    assert response is not None
    assert response.get_status_code() == FINISHED


async def test_a_finished_sign_in_records_the_proven_provider_on_the_pending_token() -> None:
    pending = _pending(("totp", "email"))
    authenticator = _authenticator()
    token = await authenticator.create_token(_proven(pending), "main")

    _ = await authenticator.on_authentication_success(a_submission(), token, "main")

    assert pending.get_two_factor_providers() == ("email",)


async def test_a_finished_sign_in_of_another_token_records_nothing() -> None:
    pending = _pending(("totp",))
    authenticator = _authenticator()
    _ = await authenticator.create_token(_proven(pending), "main")

    other = a_first_factor_token()

    _ = await authenticator.on_authentication_success(a_submission(), other, "main")

    assert pending.get_two_factor_providers() == ("totp",)


async def test_a_finished_sign_in_is_announced_proven_then_complete() -> None:
    announcements = _announcements()

    _ = await _authenticator(announcements=announcements).on_authentication_success(
        a_submission(),
        a_first_factor_token(),
        "main",
    )

    assert announcements.kinds() == [
        TwoFactorAuthenticationSuccessEvent,
        TwoFactorAuthenticationCompleteEvent,
    ]


async def test_a_sign_in_still_owing_a_code_is_answered_by_the_required_handler() -> None:
    response = await _authenticator().on_authentication_success(
        a_submission(),
        _pending(),
        "main",
    )

    assert response is not None
    assert response.get_status_code() == OWED


async def test_a_sign_in_still_owing_a_code_records_the_proven_provider_first() -> None:
    pending = _pending(("totp", "email"))
    announcements = _announcements()
    authenticator = _authenticator(announcements=announcements, multi_factor=True)
    token = await authenticator.create_token(_proven(pending), "main")

    _ = await authenticator.on_authentication_success(a_submission(), token, "main")

    required = announcements.events[-1]
    assert isinstance(required, TwoFactorAuthenticationRequiredEvent)
    assert required.get_token() is pending
    assert pending.get_current_two_factor_provider() == "email"


async def test_a_sign_in_still_owing_a_code_no_code_proved_records_nothing() -> None:
    pending = _pending(("totp", "email"))

    _ = await _authenticator().on_authentication_success(a_submission(), pending, "main")

    assert pending.get_two_factor_providers() == ("totp", "email")


async def test_a_code_in_place_of_an_unprepared_provider_finishes_the_sign_in() -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["email"], _NOW)
    passport = a_passport(pending.get_user())
    credentials = TwoFactorCodeCredentials(pending, "ABCD-EFGH-IJKL-MNOP")
    _ = passport.add_badge(credentials)
    credentials.mark_resolved(in_place_of_the_provider=True)
    authenticator = _authenticator()
    token = await authenticator.create_token(passport, "main")

    response = await authenticator.on_authentication_success(a_submission(), token, "main")

    assert response is not None
    assert response.get_status_code() == FINISHED
    assert pending.all_two_factor_providers_authenticated()


async def test_a_providers_own_code_for_an_unprepared_provider_is_still_a_logic_error() -> None:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["email"], _NOW)
    authenticator = _authenticator()
    token = await authenticator.create_token(_proven(pending), "main")

    with pytest.raises(TwoFactorProviderLogicError):
        _ = await authenticator.on_authentication_success(a_submission(), token, "main")


async def test_a_sign_in_still_owing_a_code_is_announced_proven_then_required() -> None:
    announcements = _announcements()

    _ = await _authenticator(announcements=announcements).on_authentication_success(
        a_submission(),
        _pending(),
        "main",
    )

    assert announcements.kinds() == [
        TwoFactorAuthenticationSuccessEvent,
        TwoFactorAuthenticationRequiredEvent,
    ]


async def test_a_failure_is_answered_by_the_failure_handler() -> None:
    response = await _authenticator().on_authentication_failure(
        a_submission(),
        InvalidTwoFactorCodeError(),
    )

    assert response.get_status_code() == FAILED


async def test_a_failure_is_announced_once_the_failure_handler_answered() -> None:
    pending = _pending()
    announcements = _announcements()
    request = a_submission()

    _ = await _authenticator(
        _storing(pending),
        announcements=announcements,
        answers=Answers(announcements.events),
    ).on_authentication_failure(request, InvalidTwoFactorCodeError())

    assert announcements.events == [
        "failure handler",
        TwoFactorAuthenticationFailureEvent(request, pending, "main"),
    ]


async def test_a_failure_with_no_pending_sign_in_announces_nothing() -> None:
    announcements = _announcements()

    _ = await _authenticator(
        _storing(None),
        announcements=announcements,
    ).on_authentication_failure(a_submission(), InvalidTwoFactorCodeError())

    assert announcements.events == []


def test_a_sign_in_through_it_is_the_users_own_act() -> None:
    authenticator = _authenticator()

    assert isinstance(authenticator, InteractiveAuthenticatorInterface)
    assert authenticator.is_interactive() is True


@pytest.mark.parametrize("asked", ["1", "on", "true", "YES"])
async def test_a_form_asking_to_trust_the_browser_carries_the_badge(asked: str) -> None:
    passport = await _authenticator(trusted_devices=True).authenticate(
        a_submission(fields={"_auth_code": "123456", "_trusted": asked}),
    )

    assert passport.get_badge(TrustedDeviceBadge) is not None


async def test_a_json_document_asking_to_trust_the_browser_carries_the_badge() -> None:
    passport = await _authenticator(trusted_devices=True).authenticate(
        a_submission(fields={"_auth_code": "123456", "_trusted": True}, media_type=JSON),
    )

    assert passport.get_badge(TrustedDeviceBadge) is not None


@pytest.mark.parametrize("asked", [None, "", "0", "no", 2, ["1"]])
async def test_a_form_not_asking_to_trust_the_browser_carries_no_badge(asked: object) -> None:
    fields: dict[str, object] = {"_auth_code": "123456"}
    if asked is not None:
        fields["_trusted"] = asked

    passport = await _authenticator(trusted_devices=True).authenticate(
        a_submission(fields=fields),
    )

    assert passport.get_badge(TrustedDeviceBadge) is None


async def test_where_users_trust_no_browser_no_ask_carries_the_badge() -> None:
    passport = await _authenticator().authenticate(
        a_submission(fields={"_auth_code": "123456", "_trusted": "1"}),
    )

    assert passport.get_badge(TrustedDeviceBadge) is None


async def test_the_ask_to_trust_is_read_off_the_query_when_any_method_submits() -> None:
    passport = await _authenticator(trusted_devices=True, post_only=False).authenticate(
        a_submission(method="GET", query={"_auth_code": "123456", "_trusted": "1"}),
    )

    assert passport.get_badge(TrustedDeviceBadge) is not None


async def test_asking_to_be_remembered_trusts_the_browser_where_the_firewall_says_so() -> None:
    pending = _pending()
    pending.set_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME, value=True)

    passport = await _authenticator(
        _storing(pending),
        trusted_devices=True,
        remember_me_sets_trusted=True,
    ).authenticate(a_submission(fields={"_auth_code": "123456"}))

    assert passport.get_badge(TrustedDeviceBadge) is not None


async def test_asking_to_be_remembered_alone_trusts_nothing_unless_the_firewall_says_so() -> None:
    pending = _pending()
    pending.set_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME, value=True)

    passport = await _authenticator(_storing(pending), trusted_devices=True).authenticate(
        a_submission(fields={"_auth_code": "123456"}),
    )

    assert passport.get_badge(TrustedDeviceBadge) is None
