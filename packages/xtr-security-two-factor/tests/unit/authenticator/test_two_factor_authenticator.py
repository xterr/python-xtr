"""The authenticator of the second step: a code submitted for a pending sign-in."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_http_message.factory import HttpFactory
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.exception import AuthenticationServiceError
from xtr_security_http.authentication.authentication_failure_handler_interface import (
    AuthenticationFailureHandlerInterface,
)
from xtr_security_http.authentication.authentication_success_handler_interface import (
    AuthenticationSuccessHandlerInterface,
)
from xtr_security_http.authenticator.debug.unsupported_reasons import UnsupportedReasons
from xtr_security_http.authenticator.interactive_authenticator_interface import (
    InteractiveAuthenticatorInterface,
)
from xtr_security_http.authenticator.passport.badge.csrf_token_badge import CsrfTokenBadge
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.announcements import Announcements
from tests.support.sign_in import a_first_factor_token, a_passport, a_user
from tests.support.submissions import JSON, a_submission
from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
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
from xtr_security_two_factor.exception import InvalidTwoFactorCodeError

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.exception import AuthenticationError
    from xtr_security_http.authenticator.passport.passport import Passport

pytestmark = pytest.mark.anyio

#: When the pending steps of these tests started.
_NOW = 1_700_000_000

#: The status each answer of these tests carries, so a test tells them apart.
_FINISHED, _OWED, _FAILED = 200, 401, 403


@final
class _Answers(
    AuthenticationSuccessHandlerInterface,
    AuthenticationFailureHandlerInterface,
    AuthenticationRequiredHandlerInterface,
):
    """Answers each outcome with a status of its own, noting each answer where it is told to."""

    def __init__(self, noted: list[object] | None = None) -> None:
        self._noted = noted if noted is not None else []

    @override
    async def on_authentication_success(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        self._noted.append("success handler")
        return HttpFactory().create_response(_FINISHED)

    @override
    async def on_authentication_failure(
        self,
        request: ServerRequestInterface,
        error: AuthenticationError,
    ) -> ResponseInterface:
        self._noted.append("failure handler")
        return HttpFactory().create_response(_FAILED)

    @override
    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        self._noted.append("required handler")
        return HttpFactory().create_response(_OWED)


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
    return TwoFactorToken(a_first_factor_token(), firewall_name, provider_names, _NOW)


def _storing(token: TokenInterface | None) -> TokenStorage:
    storage = TokenStorage()
    storage.set_token(token)
    return storage


def _authenticator(
    storage: TokenStorage | None = None,
    *,
    announcements: Announcements | None = None,
    answers: _Answers | None = None,
    post_only: bool = True,
    multi_factor: bool = False,
    enable_csrf: bool = False,
) -> TwoFactorAuthenticator:
    answering = answers if answers is not None else _Answers()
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
        enable_csrf=enable_csrf,
        csrf_parameter="_csrf_token",
        csrf_token_id="two_factor",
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


async def test_a_submission_for_another_firewalls_pending_sign_in_is_refused() -> None:
    authenticator = _authenticator(_storing(_pending(firewall_name="admin")))

    with pytest.raises(AuthenticationServiceError, match="no two-factor authentication"):
        _ = await authenticator.authenticate(a_submission())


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


async def test_the_first_factors_token_is_marked_complete() -> None:
    token = await _authenticator().create_token(_proven(_pending()), "main")

    assert token.get_attribute(TwoFactorTokenAttributes.COMPLETE) is True


async def test_one_factor_proven_completes_a_sign_in_owing_several() -> None:
    pending = _pending(("totp", "email"))
    pending.set_two_factor_provider_prepared("totp")
    pending.set_two_factor_provider_complete("totp")

    token = await _authenticator().create_token(_proven(pending), "main")

    assert token is pending.get_authenticated_token()


async def test_a_factor_still_owed_keeps_the_pending_token_when_all_are_asked_for() -> None:
    pending = _pending(("totp", "email"))
    pending.set_two_factor_provider_prepared("totp")
    pending.set_two_factor_provider_complete("totp")

    token = await _authenticator(multi_factor=True).create_token(_proven(pending), "main")

    assert token is pending


async def test_the_last_factor_proven_completes_the_sign_in_when_all_are_asked_for() -> None:
    pending = _pending(("totp",))
    pending.set_two_factor_provider_prepared("totp")
    pending.set_two_factor_provider_complete("totp")

    token = await _authenticator(multi_factor=True).create_token(_proven(pending), "main")

    assert token is pending.get_authenticated_token()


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
    assert response.get_status_code() == _FINISHED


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
    assert response.get_status_code() == _OWED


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

    assert response.get_status_code() == _FAILED


async def test_a_failure_is_announced_once_the_failure_handler_answered() -> None:
    pending = _pending()
    announcements = _announcements()
    request = a_submission()

    _ = await _authenticator(
        _storing(pending),
        announcements=announcements,
        answers=_Answers(announcements.events),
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
