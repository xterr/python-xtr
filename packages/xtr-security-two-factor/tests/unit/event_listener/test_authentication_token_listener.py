"""Starting the second step as a first factor's login creates its token."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_security_core.exception import InvalidArgumentError
from xtr_security_http.event.authentication_token_created_event import (
    AuthenticationTokenCreatedEvent,
)
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.providers import FakeProvider
from tests.support.sign_in import a_first_factor_token, a_passport, a_request
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)
from xtr_security_two_factor.authentication_context_factory import AuthenticationContextFactory
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,
)
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.event_listener.authentication_token_listener import (
    AuthenticationTokenListener,
)
from xtr_security_two_factor.provider.two_factor_provider_decider import (
    TwoFactorProviderDecider,
)
from xtr_security_two_factor.provider.two_factor_provider_initiator import (
    TwoFactorProviderInitiator,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_security_core.authentication.token.token_interface import TokenInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )
    from xtr_security_two_factor.provider.two_factor_provider_interface import (
        TwoFactorProviderInterface,
    )

pytestmark = pytest.mark.anyio

#: When the pending steps of these tests start.
_NOW = 1_700_000_000


@final
class _Condition(TwoFactorConditionInterface):
    """Answers what it was told to, and records the contexts it was asked about."""

    def __init__(self, *, answer: bool = True) -> None:
        self._answer = answer
        self.asked: list[AuthenticationContextInterface] = []

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        self.asked.append(context)
        return self._answer


def _listener(
    condition: TwoFactorConditionInterface | None = None,
    providers: Mapping[str, TwoFactorProviderInterface] | None = None,
    firewall_name: str = "main",
    realm: str = "default",
) -> AuthenticationTokenListener:
    """Return the listener of ``firewall_name``, over one condition and the providers given."""
    return AuthenticationTokenListener(
        firewall_name,
        TwoFactorConditionRegistry(
            [condition if condition is not None else _Condition()],
            EventDispatcher(),
        ),
        TwoFactorProviderInitiator(
            TwoFactorProviderRegistry(
                providers if providers is not None else {"totp": FakeProvider()},
            ),
            TwoFactorTokenFactory(MockClock(datetime.fromtimestamp(_NOW, tz=UTC))),
            TwoFactorProviderDecider(),
        ),
        AuthenticationContextFactory(),
        realm=realm,
    )


def _created(token: TokenInterface | None = None) -> AuthenticationTokenCreatedEvent:
    """Return the announcement of ``token``, created by a login at ``/login``."""
    created = token if token is not None else a_first_factor_token()
    return AuthenticationTokenCreatedEvent(
        created,
        a_passport(created.get_user()),
        a_request("/login"),
    )


def _pending_of(event: AuthenticationTokenCreatedEvent) -> TwoFactorToken:
    """Return the pending token ``event`` now carries, failing the test unless it carries one."""
    token = event.get_authenticated_token()
    assert isinstance(token, TwoFactorToken)
    return token


def test_it_listens_to_a_created_token_at_the_default_priority() -> None:
    assert AuthenticationTokenListener.get_subscribed_events() == {
        AuthenticationTokenCreatedEvent: ("on_authentication_token_created", 0),
    }


async def test_a_user_with_a_second_factor_is_held_back_in_a_pending_token() -> None:
    first_factor = a_first_factor_token()
    event = _created(first_factor)

    await _listener().on_authentication_token_created(event)

    assert _pending_of(event).get_authenticated_token() is first_factor


async def test_the_pending_token_waits_on_the_factors_the_user_has() -> None:
    event = _created()

    await _listener(
        providers={"totp": FakeProvider(), "email": FakeProvider(enrolled=())},
    ).on_authentication_token_created(event)

    assert _pending_of(event).get_two_factor_providers() == ("totp",)


async def test_the_pending_token_is_created_for_the_listeners_firewall() -> None:
    event = _created()

    await _listener(firewall_name="admin").on_authentication_token_created(event)

    assert _pending_of(event).get_firewall_name() == "admin"


async def test_a_user_with_no_second_factor_keeps_the_first_factors_token() -> None:
    first_factor = a_first_factor_token()
    event = _created(first_factor)

    await _listener(providers={"totp": FakeProvider(enrolled=())}).on_authentication_token_created(
        event,
    )

    assert event.get_authenticated_token() is first_factor


async def test_a_condition_saying_no_keeps_the_first_factors_token() -> None:
    first_factor = a_first_factor_token()
    event = _created(first_factor)

    await _listener(_Condition(answer=False)).on_authentication_token_created(event)

    assert event.get_authenticated_token() is first_factor


async def test_the_conditions_weigh_the_login_as_it_arrived() -> None:
    condition = _Condition()
    event = _created()

    await _listener(condition, firewall_name="admin").on_authentication_token_created(event)

    [context] = condition.asked
    assert context.get_request() is event.get_request()
    assert context.get_passport() is event.get_passport()
    assert context.get_firewall_name() == "admin"


async def test_the_conditions_and_the_providers_weigh_the_login_in_the_firewalls_realm() -> None:
    condition, provider = _Condition(), FakeProvider()

    await _listener(condition, {"totp": provider}, realm="staff").on_authentication_token_created(
        _created(),
    )

    assert condition.asked[0].get_realm() == "staff"
    assert provider.realms == ["staff"]


async def test_the_conditions_weigh_the_first_factors_token() -> None:
    condition = _Condition()
    first_factor = a_first_factor_token()

    await _listener(condition).on_authentication_token_created(_created(first_factor))

    assert condition.asked[0].get_token() is first_factor


async def test_a_token_the_second_step_completed_is_left_alone() -> None:
    condition = _Condition()
    completed = a_first_factor_token()
    completed.set_attribute(TwoFactorTokenAttributes.COMPLETE, value=True)
    event = _created(completed)

    await _listener(condition).on_authentication_token_created(event)

    assert event.get_authenticated_token() is completed
    assert condition.asked == []


async def test_a_pending_token_is_never_wrapped_again() -> None:
    condition = _Condition()
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp", "email"], _NOW)
    event = _created(pending)

    await _listener(condition).on_authentication_token_created(event)

    assert event.get_authenticated_token() is pending
    assert condition.asked == []


async def test_a_token_the_second_steps_own_code_created_is_left_alone() -> None:
    # The token it completes carries no mark yet: that comes once the login
    # succeeded, after the token is announced.
    condition = _Condition()
    finished = a_first_factor_token()
    passport = a_passport(finished.get_user())
    _ = passport.add_badge(
        TwoFactorCodeCredentials(TwoFactorToken(finished, "main", ["totp"], _NOW), "123456"),
    )
    event = AuthenticationTokenCreatedEvent(finished, passport, a_request("/2fa_check"))

    await _listener(condition).on_authentication_token_created(event)

    assert event.get_authenticated_token() is finished
    assert condition.asked == []


async def test_a_token_announced_without_its_request_is_refused_rather_than_signed_in() -> None:
    """No condition or provider can be weighed without the request: the login fails closed."""
    condition = _Condition()
    first_factor = a_first_factor_token()
    event = AuthenticationTokenCreatedEvent(first_factor, a_passport(first_factor.get_user()))

    with pytest.raises(InvalidArgumentError, match="carries no request"):
        await _listener(condition).on_authentication_token_created(event)

    assert condition.asked == []


async def test_a_dispatcher_it_subscribes_to_settles_on_the_pending_token() -> None:
    dispatcher = EventDispatcher()
    dispatcher.add_subscriber(_listener())

    event = await dispatcher.dispatch(_created())

    assert isinstance(event.get_authenticated_token(), TwoFactorToken)


async def test_a_first_factor_answering_a_re_authentication_marks_the_pending_token() -> None:
    first_factor = a_first_factor_token()
    event = AuthenticationTokenCreatedEvent(
        first_factor,
        a_passport(first_factor.get_user()),
        a_request("/login").with_attribute(
            SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE,
            "oidc_prompt_login",
        ),
    )

    await _listener().on_authentication_token_created(event)

    pending = _pending_of(event)
    assert pending.get_attribute(TwoFactorTokenAttributes.RE_AUTHENTICATION) == "oidc_prompt_login"


async def test_a_first_factor_answering_no_re_authentication_leaves_no_mark() -> None:
    event = _created()

    await _listener().on_authentication_token_created(event)

    assert not _pending_of(event).has_attribute(TwoFactorTokenAttributes.RE_AUTHENTICATION)
