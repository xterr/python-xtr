"""Answering a denial of a pending sign-in through its firewall's own required handler, per call."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_http_kernel import ExceptionEvent
from xtr_http_kernel.bridge import ResponseFactory, StarletteHttpFactory
from xtr_security_core.exception import AccessDeniedError, BadCredentialsError

from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in
from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.firewall.answer_denied_pending_sign_in import (
    answer_denied_pending_sign_in,
    required_answer_name,
)

if TYPE_CHECKING:
    from collections.abc import Hashable, Mapping

    from xtr_dependency_injection import ServiceLocator
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface

pytestmark = pytest.mark.anyio


@final
class _Answer(AuthenticationRequiredHandlerInterface):
    """A firewall's required handler, answering with a status of its own."""

    def __init__(self, status: int) -> None:
        self.status = status

    @override
    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        del request, token
        return ResponseFactory().create_response(self.status)


@final
class _RecordingLocator:
    """Hands out the required handlers it holds, recording every key asked for."""

    def __init__(self, handlers: Mapping[Hashable, AuthenticationRequiredHandlerInterface]) -> None:
        self._handlers = dict(handlers)
        self.asked: list[Hashable] = []

    async def get(self, key: Hashable) -> AuthenticationRequiredHandlerInterface:
        self.asked.append(key)
        if key not in self._handlers:
            message = f"No service is held under {key!r}."
            raise LookupError(message)
        return self._handlers[key]

    def as_locator(self) -> ServiceLocator[AuthenticationRequiredHandlerInterface]:
        return cast("ServiceLocator[AuthenticationRequiredHandlerInterface]", cast("object", self))


def _locator(*firewall_names: str) -> _RecordingLocator:
    """Return a locator holding a required handler for each firewall, answering 400 + its index."""
    return _RecordingLocator(
        {
            required_answer_name(name): _Answer(400 + index)
            for index, name in enumerate(firewall_names)
        },
    )


def _parked_by(firewall_name: str) -> dict[str, object]:
    """Return a request's state bag ``firewall_name``'s step parked a pending sign-in on."""
    bag: dict[str, object] = {}
    park_sign_in(
        bag,
        ParkedSignIn(
            TwoFactorToken(a_first_factor_token(), firewall_name, ["totp"], 1_700_000_000),
            TwoFactorFormContext(
                firewall_name=firewall_name,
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


async def _answer(event: ExceptionEvent, locator: _RecordingLocator) -> None:
    await answer_denied_pending_sign_in(
        event,
        locator.as_locator(),
        EventDispatcher(),
        StarletteHttpFactory(),
    )


async def test_a_denied_pending_sign_in_is_answered_by_its_firewall_s_handler() -> None:
    event = ExceptionEvent(a_request("/admin"), _parked_by("main"), AccessDeniedError())

    await _answer(event, _locator("main"))

    assert event.response is not None
    assert event.response.status_code == 400


async def test_each_firewall_s_pending_sign_in_is_answered_by_its_own_handler() -> None:
    locator = _locator("main", "other")
    event = ExceptionEvent(a_request("/admin"), _parked_by("other"), AccessDeniedError())

    await _answer(event, locator)

    assert locator.asked == [required_answer_name("other")]
    assert event.response is not None
    assert event.response.status_code == 401


async def test_a_failure_denying_no_access_builds_no_handler() -> None:
    locator = _locator("main")
    event = ExceptionEvent(a_request("/admin"), _parked_by("main"), BadCredentialsError())

    await _answer(event, locator)

    assert locator.asked == []
    assert event.response is None


async def test_a_request_no_sign_in_was_parked_on_builds_no_handler() -> None:
    locator = _locator("main")
    event = ExceptionEvent(a_request("/admin"), {}, AccessDeniedError())

    await _answer(event, locator)

    assert locator.asked == []
    assert event.response is None


async def test_a_firewall_whose_handler_is_not_reachable_fails_loudly() -> None:
    event = ExceptionEvent(a_request("/admin"), _parked_by("main"), AccessDeniedError())

    with pytest.raises(LookupError, match="main#two_factor_required_answer"):
        await _answer(event, _locator("other"))
