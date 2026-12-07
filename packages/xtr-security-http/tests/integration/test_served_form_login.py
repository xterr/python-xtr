"""A form login served the way a browser submits one: a POST carrying the form as its body.

The request goes through the kernel's lifecycle middleware, so the chain is
handed the request the kernel serves — connected to its wire, the body unread
— and the real manager runs the real form login over it, its credentials
checked by the real credentials listener.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from starlette.applications import Starlette
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from xtr_event_dispatcher import EventDispatcher
from xtr_http_foundation import MemorySessionStorage, PathRequestMatcher, Session
from xtr_http_kernel import RequestLifecycleMiddleware
from xtr_http_kernel.bridge import ResponseFactory, StarletteHttpFactory
from xtr_password_hasher import PasswordHasherFactory, PlaintextPasswordHasher, UserPasswordHasher
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.user import InMemoryUser

from tests.support.contexts import FakeFirewallContext
from tests.support.served import message_factory, send
from xtr_security_http._security_state import security_state_of
from xtr_security_http.authentication.authentication_utils import AuthenticationUtils
from xtr_security_http.authentication.authenticator_manager import AuthenticatorManager
from xtr_security_http.authentication.default_authentication_failure_handler import (
    DefaultAuthenticationFailureHandler,
)
from xtr_security_http.authentication.default_authentication_success_handler import (
    DefaultAuthenticationSuccessHandler,
)
from xtr_security_http.authenticator.form_login_authenticator import FormLoginAuthenticator
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)
from xtr_security_http.event_listener.check_credentials_listener import CheckCredentialsListener
from xtr_security_http.firewall.abstract_listener import AbstractListener
from xtr_security_http.firewall.authenticator_manager_listener import (
    AuthenticatorManagerListener,
)
from xtr_security_http.firewall.firewall import Firewall
from xtr_security_http.firewall_map import FirewallMap
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from starlette.requests import Request
    from starlette.types import ASGIApp
    from xtr_http_kernel import RequestEvent
    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_http.authentication.authentication_success_handler_interface import (
        AuthenticationSuccessHandlerInterface,
    )

pytestmark = pytest.mark.anyio

_FORM = "application/x-www-form-urlencoded"


@final
class _Users:
    """Hands back a user whose password is ``secret``, for any identifier."""

    async def load_user_by_identifier(self, identifier: str) -> UserInterface:
        return InMemoryUser(identifier, password=PlaintextPasswordHasher().hash("secret"))

    async def refresh_user(self, user: UserInterface) -> UserInterface:
        return user

    def supports_class(self, user_class: type) -> bool:
        del user_class
        return True


@final
class _ContinuingSuccess:
    """Lets the request go on to its route after the login."""

    async def on_authentication_success(
        self, request: ServerRequestInterface, token: TokenInterface
    ) -> ResponseInterface | None:
        del request, token
        return None


@final
class _SessionStep(AbstractListener):
    """Parks a session on the request's state, the way the context step does.

    A fresh one, unless the test hands over the session the request reattached.
    """

    def __init__(self, session: Session | None = None) -> None:
        self._session = session

    @override
    async def supports(self, request: ServerRequestInterface) -> bool | None:
        return True

    @override
    async def authenticate(self, request_event: RequestEvent) -> None:
        security_state_of(request_event.state).attributes[SecurityRequestAttributes.SESSION] = (
            self._session if self._session is not None else Session(MemorySessionStorage())
        )


async def _echo_username(request: Request) -> PlainTextResponse:
    """Answer with the username the route itself reads out of the posted form."""
    form = await request.form()
    return PlainTextResponse(f"route read {form.get('_username')}")


def _application(
    success_handler: AuthenticationSuccessHandlerInterface,
    options: dict[str, object] | None = None,
    *,
    session: Session | None = None,
    on_token_created: Callable[[AuthenticationTokenCreatedEvent], Awaitable[None]] | None = None,
) -> ASGIApp:
    """Return an application whose one firewall logs in through a real form login."""
    http_utils = HttpUtils(ResponseFactory())
    form_login = FormLoginAuthenticator(
        http_utils,
        _Users(),
        success_handler,
        DefaultAuthenticationFailureHandler(http_utils, {"login_path": "/login"}),
        {"login_path": "/login", **(options or {})},
    )
    credentials = EventDispatcher()
    hasher = UserPasswordHasher(PasswordHasherFactory({InMemoryUser: PlaintextPasswordHasher()}))
    credentials.add_subscriber(CheckCredentialsListener(hasher, PlaintextPasswordHasher()))
    if on_token_created is not None:
        credentials.add_listener(AuthenticationTokenCreatedEvent, on_token_created)
    manager = AuthenticatorManager([form_login], TokenStorage(), credentials, "main")
    firewall_map = FirewallMap(
        [
            (
                PathRequestMatcher("^/"),
                FakeFirewallContext(
                    name="main",
                    authenticator_manager=manager,
                    access_listener=object(),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]
                    listeners=(
                        _SessionStep(session),
                        AuthenticatorManagerListener(manager, StarletteHttpFactory()),
                    ),
                ),
            ),
        ],
    )
    dispatcher = EventDispatcher()
    dispatcher.add_subscriber(Firewall(firewall_map))
    routes = [Route("/login_check", _echo_username, methods=["GET", "POST"])]
    return RequestLifecycleMiddleware(
        Starlette(routes=routes), dispatcher=dispatcher, message_factory=message_factory()
    )


def _redirecting() -> DefaultAuthenticationSuccessHandler:
    return DefaultAuthenticationSuccessHandler(
        HttpUtils(ResponseFactory()), {"default_target_path": "/home"}
    )


async def test_a_login_form_posted_as_its_body_logs_the_user_in() -> None:
    status, headers, _content = await send(
        _application(_redirecting()),
        "POST",
        "/login_check",
        b"_username=alice&_password=secret&_target_path=%2Fafter",
        content_type=_FORM,
    )

    assert status == 302
    assert headers["location"] == "/after"


async def test_a_re_authentication_asked_for_is_still_read_when_the_token_is_created() -> None:
    # A step deciding, as the token is created, whether a fresh sign-in was
    # demanded reads the attribute the re-authentication left in the session:
    # the form login removes it only once the login has succeeded.
    session = Session(MemorySessionStorage())
    await session.set(
        SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE, "IS_AUTHENTICATED_FULLY"
    )
    read: list[str | None] = []

    async def read_the_re_authentication(event: AuthenticationTokenCreatedEvent) -> None:
        request = event.get_request()
        assert request is not None
        read.append(await AuthenticationUtils(request).get_re_authentication_attribute())

    status, _headers, _content = await send(
        _application(_redirecting(), session=session, on_token_created=read_the_re_authentication),
        "POST",
        "/login_check",
        b"_username=alice&_password=secret",
        content_type=_FORM,
    )

    assert status == 302
    assert read == ["IS_AUTHENTICATED_FULLY"]
    assert await session.has(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE) is False


async def test_a_posted_target_on_another_origin_lands_on_the_default_target() -> None:
    status, headers, _content = await send(
        _application(_redirecting()),
        "POST",
        "/login_check",
        b"_username=alice&_password=secret&_target_path=https%3A%2F%2Fevil.example%2F",
        content_type=_FORM,
    )

    assert status == 302
    assert headers["location"] == "/home"


async def test_a_wrong_password_posted_as_the_body_returns_to_the_login_page() -> None:
    status, headers, _content = await send(
        _application(_redirecting()),
        "POST",
        "/login_check",
        b"_username=alice&_password=wrong",
        content_type=_FORM,
    )

    assert status == 302
    assert headers["location"] == "/login"


async def test_the_route_still_reads_the_posted_form_after_the_login() -> None:
    status, _headers, content = await send(
        _application(_ContinuingSuccess()),
        "POST",
        "/login_check",
        b"_username=alice&_password=secret",
        content_type=_FORM,
    )

    assert status == 200
    assert content == b"route read alice"


async def test_a_login_in_the_query_string_still_logs_in_once_post_only_is_off() -> None:
    status, headers, _content = await send(
        _application(_redirecting(), {"post_only": False}),
        "GET",
        "/login_check",
        query="_username=alice&_password=secret&_target_path=%2Fafter",
    )

    assert status == 302
    assert headers["location"] == "/after"
