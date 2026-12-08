"""Answering a denial of a pending sign-in with its code form."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_http_kernel import ExceptionEvent
from xtr_http_kernel.bridge import ResponseFactory, StarletteHttpFactory
from xtr_security_core.exception import AccessDeniedError, BadCredentialsError
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.announcements import Announcements
from tests.support.answers import OWED, Answers
from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in
from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.event import TwoFactorAuthenticationRequiredEvent
from xtr_security_two_factor.firewall.two_factor_exception_listener import (
    TwoFactorExceptionListener,
)

if TYPE_CHECKING:
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

pytestmark = pytest.mark.anyio


@final
class _KernelAnswer(AuthenticationRequiredHandlerInterface):
    """Answers with the kernel's own response: a message the framework sends as it is."""

    def __init__(self) -> None:
        self.response = ResponseFactory().create_response(OWED)

    @override
    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        return self.response


def _pending(firewall_name: str = "main") -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), firewall_name, ["totp"], 1_700_000_000)


def _parked(token: TwoFactorToken, parked_by: str | None = None) -> dict[str, object]:
    """Return a request's state bag the step of ``parked_by`` parked ``token`` on.

    The token's own firewall parks it, unless another is named.
    """
    bag: dict[str, object] = {}
    park_sign_in(
        bag,
        ParkedSignIn(
            token,
            TwoFactorFormContext(
                firewall_name=parked_by if parked_by is not None else token.get_firewall_name(),
                provider_name="totp",
                other_provider_names=(),
                auth_code_parameter_name="_auth_code",
                trusted_parameter_name="_trusted",
                csrf_parameter_name="_csrf_token",
                csrf_token_id=None,
                check_path="/2fa_check",
                logout_path=None,
            ),
            realm="default",
            auth_form_path="/2fa",
        ),
    )
    return bag


def _listener(
    answer: AuthenticationRequiredHandlerInterface | None = None,
    announcements: Announcements | None = None,
) -> TwoFactorExceptionListener:
    return TwoFactorExceptionListener(
        "main",
        answer if answer is not None else Answers(),
        (
            announcements
            if announcements is not None
            else Announcements(TwoFactorAuthenticationRequiredEvent)
        ).dispatcher,
        StarletteHttpFactory(),
    )


def _failed(bag: dict[str, object], error: BaseException) -> ExceptionEvent:
    return ExceptionEvent(a_request("/admin"), bag, error)


def test_it_answers_just_ahead_of_the_firewall() -> None:
    assert TwoFactorExceptionListener.get_subscribed_events() == {
        ExceptionEvent: ("on_kernel_exception", 2),
    }


async def test_a_pending_sign_in_refused_access_is_sent_to_its_code_form() -> None:
    event = _failed(_parked(_pending()), AccessDeniedError())

    await _listener().on_kernel_exception(event)

    assert event.response is not None
    assert event.response.status_code == OWED


async def test_a_denial_caused_by_the_access_refused_is_answered_too() -> None:
    error = RuntimeError("A route failed over a denial.")
    error.__cause__ = AccessDeniedError()
    event = _failed(_parked(_pending()), error)

    await _listener().on_kernel_exception(event)

    assert event.response is not None


async def test_the_sign_in_is_announced_required_with_the_requests_state() -> None:
    pending = _pending()
    announcements = Announcements(TwoFactorAuthenticationRequiredEvent)
    event = _failed(_parked(pending), AccessDeniedError())

    await _listener(announcements=announcements).on_kernel_exception(event)

    [announced] = announcements.events
    assert isinstance(announced, TwoFactorAuthenticationRequiredEvent)
    assert (announced.get_token(), announced.get_firewall_name()) == (pending, "main")
    bag = announced.get_request().get_attribute(SecurityRequestAttributes.STATE_BAG)
    assert bag is event.state


async def test_the_kernels_own_response_is_answered_as_it_is() -> None:
    answer = _KernelAnswer()
    event = _failed(_parked(_pending()), AccessDeniedError())

    await _listener(answer).on_kernel_exception(event)

    assert event.response is answer.response


async def test_a_failure_denying_no_access_is_left_to_the_firewall() -> None:
    event = _failed(_parked(_pending()), BadCredentialsError())

    await _listener().on_kernel_exception(event)

    assert event.response is None


async def test_a_request_no_pending_sign_in_made_is_left_to_the_firewall() -> None:
    event = _failed({}, AccessDeniedError())

    await _listener().on_kernel_exception(event)

    assert event.response is None


async def test_another_firewalls_pending_sign_in_is_left_to_its_own_listener() -> None:
    event = _failed(_parked(_pending("admin")), AccessDeniedError())

    await _listener().on_kernel_exception(event)

    assert event.response is None


async def test_a_sign_in_a_firewall_sharing_its_context_began_is_answered_where_parked() -> None:
    event = _failed(_parked(_pending("admin"), parked_by="main"), AccessDeniedError())

    await _listener().on_kernel_exception(event)

    assert event.response is not None
    assert event.response.status_code == OWED


async def test_a_sign_in_this_firewall_began_parked_by_another_is_left_to_it() -> None:
    event = _failed(_parked(_pending("main"), parked_by="admin"), AccessDeniedError())

    await _listener().on_kernel_exception(event)

    assert event.response is None
