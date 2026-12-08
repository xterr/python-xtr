"""The second step's factory, wired through the security bundle's seam in a real kernel.

The fixture's ``main`` firewall lists the step beside its form login, and its
``other`` firewall a form login alone. The step's listeners join the
dispatcher of ``main`` only, each at the priority it declares, and its
authenticator runs on ``main`` after the form login, built per request.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
from xtr_dependency_injection import unit_of_work
from xtr_dependency_injection.testing import boot_for_test
from xtr_event_dispatcher import EventDispatcher, LazyListener
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security.bundle import firewall_dispatcher_name
from xtr_security_core.event.authentication_success_event import AuthenticationSuccessEvent
from xtr_security_http import FormLoginAuthenticator
from xtr_security_http.authenticator.authenticator_interface import AuthenticatorInterface
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from tests.fixtures.two_factor_firewalls.app import kernel
from xtr_security_two_factor.authenticator.two_factor_authenticator import TwoFactorAuthenticator
from xtr_security_two_factor.event_listener.authentication_success_event_suppressor import (
    AuthenticationSuccessEventSuppressor,
)
from xtr_security_two_factor.event_listener.authentication_token_listener import (
    AuthenticationTokenListener,
)
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    CheckTwoFactorCodeListener,
)
from xtr_security_two_factor.event_listener.suppress_remember_me_listener import (
    SuppressRememberMeListener,
)

if TYPE_CHECKING:
    from collections.abc import AsyncIterator

    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

#: Each listener of the step, the event it hears, and the priority it hears it at.
_LISTENERS = (
    (AuthenticationTokenListener, AuthenticationTokenCreatedEvent, 0),
    (AuthenticationSuccessEventSuppressor, AuthenticationSuccessEvent, 255),
    (SuppressRememberMeListener, LoginSuccessEvent, -48),
    (CheckTwoFactorCodeListener, CheckPassportEvent, 48),
)


@pytest.fixture
async def container() -> AsyncIterator[ContainerInterface]:
    """Boot the fixture the way the kernel boots an application."""
    async with await boot_for_test(kernel) as booted:
        yield booted.container


async def _priorities_of(
    container: ContainerInterface,
    firewall_name: str,
    event: type,
) -> dict[type, int | None]:
    """Return the priority of each listener of ``event`` on the firewall's dispatcher, by class."""
    async with unit_of_work(container) as unit:
        dispatcher = cast(
            "EventDispatcher",
            await unit.get(EventDispatcherInterface, firewall_dispatcher_name(firewall_name)),
        )
        priorities: dict[type, int | None] = {}
        for listener in dispatcher.get_listeners(event):
            built = await listener.resolve() if isinstance(listener, LazyListener) else listener
            owner = cast("object", getattr(built, "__self__", built))
            priorities[type(owner)] = dispatcher.get_listener_priority(event, listener)
        return priorities


@pytest.mark.parametrize(
    ("listener_class", "event", "priority"),
    _LISTENERS,
    ids=[listener_class.__name__ for listener_class, _, _ in _LISTENERS],
)
async def test_each_listener_hears_the_firewall_listing_the_step_at_its_priority(
    container: ContainerInterface,
    listener_class: type,
    event: type,
    priority: int,
) -> None:
    priorities = await _priorities_of(container, "main", event)

    assert priorities[listener_class] == priority


@pytest.mark.parametrize(
    ("listener_class", "event"),
    [(listener_class, event) for listener_class, event, _ in _LISTENERS],
    ids=[listener_class.__name__ for listener_class, _, _ in _LISTENERS],
)
async def test_a_firewall_without_the_step_hears_none_of_its_listeners(
    container: ContainerInterface,
    listener_class: type,
    event: type,
) -> None:
    priorities = await _priorities_of(container, "other", event)

    assert listener_class not in priorities


async def test_the_authenticator_runs_after_the_first_factor_on_its_firewall(
    container: ContainerInterface,
) -> None:
    async with unit_of_work(container) as unit:
        authenticators = [
            await unit.get(AuthenticatorInterface, f"main#authenticator#{index}")
            for index in range(2)
        ]

    assert [type(authenticator) for authenticator in authenticators] == [
        FormLoginAuthenticator,
        TwoFactorAuthenticator,
    ]


async def test_the_authenticator_is_built_anew_for_every_request(
    container: ContainerInterface,
) -> None:
    async with unit_of_work(container) as first:
        built_first = await first.get(TwoFactorAuthenticator, "main")
    async with unit_of_work(container) as second:
        built_second = await second.get(TwoFactorAuthenticator, "main")

    assert built_first is not built_second
