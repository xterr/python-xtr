"""Starting a second step, when the user a first factor authenticated has a factor to prove."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock

from tests.support.providers import FakeProvider
from tests.support.sign_in import a_context, a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)
from xtr_security_two_factor.provider.two_factor_provider_decider import (
    TwoFactorProviderDecider,
)
from xtr_security_two_factor.provider.two_factor_provider_decider_interface import (
    TwoFactorProviderDeciderInterface,
)
from xtr_security_two_factor.provider.two_factor_provider_initiator import (
    TwoFactorProviderInitiator,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )
    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )
    from xtr_security_two_factor.provider.two_factor_provider_interface import (
        TwoFactorProviderInterface,
    )

pytestmark = pytest.mark.anyio

_NOW = 1_700_000_000


@final
class _UnreachableProvider:
    """A provider whose store cannot be reached: asked about the user, it raises."""

    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        del context
        raise ConnectionError("The second factors' store is unreachable.")

    def needs_preparation(self) -> bool:
        return False

    async def prepare_authentication(self, user: UserInterface, realm: str) -> None:
        del user, realm

    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str,
    ) -> bool:
        del user, authentication_code, realm
        return False

    def get_authentication_method(self) -> str:
        return "otp"


@final
class _Decider(TwoFactorProviderDeciderInterface):
    """Prefers the provider it was told to, and records what it was asked about."""

    def __init__(self, preferred: str | None = None) -> None:
        self._preferred = preferred
        self.asked: list[
            tuple[tuple[str, ...], TwoFactorTokenInterface, AuthenticationContextInterface]
        ] = []

    @override
    async def get_preferred_two_factor_provider(
        self,
        active_providers: Sequence[str],
        token: TwoFactorTokenInterface,
        context: AuthenticationContextInterface,
    ) -> str | None:
        self.asked.append((tuple(active_providers), token, context))
        return self._preferred


def _initiator(
    providers: Mapping[str, TwoFactorProviderInterface],
    decider: TwoFactorProviderDeciderInterface | None = None,
) -> TwoFactorProviderInitiator:
    return TwoFactorProviderInitiator(
        TwoFactorProviderRegistry(providers),
        TwoFactorTokenFactory(MockClock(datetime.fromtimestamp(_NOW, tz=UTC))),
        decider if decider is not None else TwoFactorProviderDecider(),
    )


async def _begun(
    providers: Mapping[str, TwoFactorProviderInterface],
    decider: TwoFactorProviderDeciderInterface | None = None,
) -> TwoFactorTokenInterface:
    token = await _initiator(providers, decider).begin_two_factor_authentication(a_context())
    assert token is not None
    return token


async def test_no_step_starts_for_a_user_with_no_factor() -> None:
    initiator = _initiator({"totp": FakeProvider(enrolled=())})

    assert await initiator.begin_two_factor_authentication(a_context()) is None


async def test_the_step_waits_on_every_factor_the_user_has_in_registration_order() -> None:
    token = await _begun(
        {
            "totp": FakeProvider(),
            "email": FakeProvider(enrolled=()),
            "backup_code": FakeProvider(),
        },
    )

    assert token.get_two_factor_providers() == ("totp", "backup_code")


async def test_the_step_holds_back_the_first_factors_token_on_its_firewall() -> None:
    first_factor = a_first_factor_token(firewall_name="admin")
    context = a_context(first_factor, firewall_name="admin")

    token = await _initiator({"totp": FakeProvider()}).begin_two_factor_authentication(context)

    assert token is not None
    assert token.get_authenticated_token() is first_factor
    assert token.get_firewall_name() == "admin"


async def test_the_pending_token_is_created_by_the_factory_handed_in() -> None:
    token = await _begun({"totp": FakeProvider()})

    assert token.get_started_at() == _NOW


async def test_a_factor_with_nothing_to_send_is_counted_prepared_at_once() -> None:
    token = await _begun({"totp": FakeProvider()})

    assert token.is_two_factor_provider_prepared("totp")


async def test_a_factor_that_sends_something_waits_to_be_prepared() -> None:
    token = await _begun({"email": FakeProvider(preparation=True)})

    assert not token.is_two_factor_provider_prepared("email")


async def test_the_factor_the_decider_prefers_is_asked_for_first() -> None:
    token = await _begun(
        {"totp": FakeProvider(), "backup_code": FakeProvider()},
        _Decider("backup_code"),
    )

    assert token.get_two_factor_providers() == ("backup_code", "totp")


async def test_a_preference_for_a_factor_the_user_does_not_have_is_ignored() -> None:
    token = await _begun(
        {"totp": FakeProvider(), "email": FakeProvider(enrolled=())},
        _Decider("email"),
    )

    assert token.get_two_factor_providers() == ("totp",)


async def test_the_decider_is_handed_the_factors_due_the_pending_token_and_the_context() -> None:
    decider = _Decider()
    context = a_context()
    initiator = _initiator({"totp": FakeProvider(), "backup_code": FakeProvider()}, decider)

    token = await initiator.begin_two_factor_authentication(context)

    assert decider.asked == [(("totp", "backup_code"), token, context)]


async def test_the_decider_is_not_asked_when_no_step_starts() -> None:
    decider = _Decider("totp")
    initiator = _initiator({"totp": FakeProvider(enrolled=())}, decider)

    _ = await initiator.begin_two_factor_authentication(a_context())

    assert decider.asked == []


async def test_a_provider_that_cannot_answer_fails_the_sign_in() -> None:
    """An error is no "no": a user is never let past the step for want of an answer."""
    initiator = _initiator({"totp": FakeProvider(), "email": _UnreachableProvider()})

    with pytest.raises(ConnectionError, match="unreachable"):
        _ = await initiator.begin_two_factor_authentication(a_context())
