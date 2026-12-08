"""The second step's factory, wired through the security bundle's seam in a real kernel.

The fixture's ``main`` firewall lists the step beside its form login, and its
``other`` firewall a form login alone. The step's listeners join the
dispatcher of ``main`` only, each at the priority it declares, and its
authenticator runs on ``main`` after the form login, built per request. Its
step joins the chain of ``main`` alone, just ahead of the access rules, and
its listeners of the lifecycle join the main dispatcher.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
from xtr_dependency_injection import unit_of_work
from xtr_dependency_injection.testing import boot_for_test
from xtr_event_dispatcher import EventDispatcher, LazyListener
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_http_kernel import ExceptionEvent, ResponseEvent
from xtr_security.bundle import firewall_dispatcher_name
from xtr_security.bundle.firewall_context import FirewallContext
from xtr_security_core.event.authentication_success_event import AuthenticationSuccessEvent
from xtr_security_http import AccessListener, FormLoginAuthenticator
from xtr_security_http.authenticator.authenticator_interface import AuthenticatorInterface
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)
from xtr_security_http.event.check_passport_event import CheckPassportEvent
from xtr_security_http.event.login_success_event import LoginSuccessEvent

from tests.fixtures.two_factor_firewalls.app import kernel
from xtr_security_two_factor.authenticator.two_factor_authenticator import TwoFactorAuthenticator
from xtr_security_two_factor.event import TwoFactorAuthenticationFormEvent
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
from xtr_security_two_factor.event_listener.two_factor_throttling_listener import (
    TwoFactorThrottlingListener,
)
from xtr_security_two_factor.firewall.two_factor_access_listener import TwoFactorAccessListener
from xtr_security_two_factor.firewall.two_factor_exception_listener import (
    TwoFactorExceptionListener,
)
from xtr_security_two_factor.provider.prepare_two_factor_provider import (
    prepare_two_factor_provider,
    prepare_two_factor_provider_for_the_form,
)
from xtr_security_two_factor.provider.two_factor_provider_preparation_listener import (
    TwoFactorProviderPreparationListener,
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
    (TwoFactorThrottlingListener, CheckPassportEvent, 2072),
    (TwoFactorThrottlingListener, LoginSuccessEvent, 0),
)

#: The id of each listener's case: the listener, and the event it hears.
_IDS = [f"{listener_class.__name__}-{event.__name__}" for listener_class, event, _ in _LISTENERS]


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


async def _main_listeners_of(
    container: ContainerInterface,
    event: type,
) -> list[tuple[object, int | None]]:
    """Return what listens to ``event`` on the main dispatcher, in order, with each priority.

    A listener service is named by the object it is built as, a function
    filled per call by the function itself.
    """
    async with unit_of_work(container) as unit:
        dispatcher = cast("EventDispatcher", await unit.get(EventDispatcherInterface))
        listed: list[tuple[object, int | None]] = []
        for listener in dispatcher.get_listeners(event):
            built = await listener.resolve() if isinstance(listener, LazyListener) else listener
            owner = cast("object", getattr(built, "__self__", getattr(built, "__wrapped__", built)))
            listed.append((owner, dispatcher.get_listener_priority(event, listener)))
        return listed


@pytest.mark.parametrize(
    ("listener_class", "event", "priority"),
    _LISTENERS,
    ids=_IDS,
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
    ids=_IDS,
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
            for index in range(3)
        ]

    ordered = [type(authenticator) for authenticator in authenticators]
    assert ordered[-1] is TwoFactorAuthenticator
    assert ordered.index(FormLoginAuthenticator) < ordered.index(TwoFactorAuthenticator)


async def test_the_authenticator_is_built_anew_for_every_request(
    container: ContainerInterface,
) -> None:
    async with unit_of_work(container) as first:
        built_first = await first.get(TwoFactorAuthenticator, "main")
    async with unit_of_work(container) as second:
        built_second = await second.get(TwoFactorAuthenticator, "main")

    assert built_first is not built_second


async def test_the_step_holds_pending_sign_ins_just_ahead_of_the_access_rules(
    container: ContainerInterface,
) -> None:
    async with unit_of_work(container) as unit:
        context = await unit.get(FirewallContext, "main")

    steps = [type(step) for step in context.listeners]
    assert steps.index(TwoFactorAccessListener) == steps.index(AccessListener) - 1


async def test_a_firewall_without_the_step_holds_no_pending_sign_in(
    container: ContainerInterface,
) -> None:
    async with unit_of_work(container) as unit:
        context = await unit.get(FirewallContext, "other")

    assert TwoFactorAccessListener not in [type(step) for step in context.listeners]


async def test_a_denied_pending_sign_in_is_answered_ahead_of_the_firewall(
    container: ContainerInterface,
) -> None:
    listed = await _main_listeners_of(container, ExceptionEvent)

    owners = [type(owner) for owner, _ in listed]
    step = owners.index(TwoFactorExceptionListener)
    # The firewall routes the failure to its own exception listener at 1.
    assert [priority for _, priority in listed[step:]][:1] == [2]
    assert 1 in [priority for _, priority in listed[step + 1 :]]


async def test_the_form_shown_is_heard_by_the_preparation_on_the_main_dispatcher(
    container: ContainerInterface,
) -> None:
    listed = await _main_listeners_of(container, TwoFactorAuthenticationFormEvent)

    assert [type(owner) for owner, _ in listed][:1] == [TwoFactorProviderPreparationListener]
    assert listed[1:] == [(prepare_two_factor_provider_for_the_form, -16)]


async def test_a_login_reaches_the_preparation_through_the_firewalls_dispatcher(
    container: ContainerInterface,
) -> None:
    priorities = await _priorities_of(container, "main", LoginSuccessEvent)

    assert TwoFactorProviderPreparationListener in priorities


async def test_the_provider_asked_for_is_prepared_as_the_response_is_decided(
    container: ContainerInterface,
) -> None:
    listed = await _main_listeners_of(container, ResponseEvent)

    assert (prepare_two_factor_provider, 16) in listed
