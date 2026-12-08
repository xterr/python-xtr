"""Starting a second step, when the user a first factor authenticated has a factor to prove."""

from __future__ import annotations

import contextlib
from typing import TYPE_CHECKING, final

from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)

if TYPE_CHECKING:
    from xtr_security_two_factor.authentication.token.two_factor_token_factory_interface import (
        TwoFactorTokenFactoryInterface,
    )
    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )
    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

    from .two_factor_provider_decider_interface import TwoFactorProviderDeciderInterface
    from .two_factor_provider_registry import TwoFactorProviderRegistry

__all__ = ["TwoFactorProviderInitiator"]


@final
class TwoFactorProviderInitiator:
    """Holds a first factor's token back while the user has a second factor to prove.

    Every registered provider is asked, in registration order, whether the
    user has its factor. When none has, there is no second step, and the
    sign-in keeps the first factor's token. When some have, a pending token
    takes its place, waiting on those providers — the one the decider
    prefers asked for first, the others in registration order.

    A provider with nothing to send before it checks a code is counted
    prepared at once: no request for its form has to come first, so a client
    that never asks for one — an application speaking JSON — submits its code
    straight away. A provider that sends something is prepared when its form
    is first shown.

    A provider that cannot answer — its store unreachable — raises, and the
    login fails with it: an error is never read as "no factor", so a user is
    never let past the second step because nobody could tell whether they
    hold one.
    """

    __slots__ = ("_provider_registry", "_two_factor_provider_decider", "_two_factor_token_factory")

    def __init__(
        self,
        provider_registry: TwoFactorProviderRegistry,
        two_factor_token_factory: TwoFactorTokenFactoryInterface,
        two_factor_provider_decider: TwoFactorProviderDeciderInterface,
    ) -> None:
        """Record the providers, the factory of the pending token, and the decider.

        Args:
            provider_registry: The providers asked whether the user has their
                factor.
            two_factor_token_factory: Creates the pending token.
            two_factor_provider_decider: Chooses the provider asked for first.
        """
        self._provider_registry = provider_registry
        self._two_factor_token_factory = two_factor_token_factory
        self._two_factor_provider_decider = two_factor_provider_decider

    async def begin_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> TwoFactorTokenInterface | None:
        """Return the pending token holding the first factor's back, or ``None`` when none is due.

        Args:
            context: The outcome of the first factor.

        Raises:
            InvalidArgumentError: When the factory refuses to create the
                pending token — a provider registered under an empty name.
        """
        active = [
            (provider_name, provider)
            for provider_name, provider in self._provider_registry.get_all_providers().items()
            if await provider.begin_authentication(context)
        ]
        if not active:
            return None
        provider_names = tuple(provider_name for provider_name, _provider in active)
        token = self._two_factor_token_factory.create(
            context.get_token(),
            context.get_firewall_name(),
            provider_names,
        )
        for provider_name, provider in active:
            if not provider.needs_preparation():
                token.set_two_factor_provider_prepared(provider_name)
        preferred = await self._two_factor_provider_decider.get_preferred_two_factor_provider(
            provider_names,
            token,
            context,
        )
        if preferred is not None:
            # A preference for a factor the user does not have keeps the
            # registration order: the user is never asked for it.
            with contextlib.suppress(UnknownTwoFactorProviderError):
                token.prefer_two_factor_provider(preferred)
        return token
