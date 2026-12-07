"""The providers an application registered, by the name each is known under."""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, final

from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .two_factor_provider_interface import TwoFactorProviderInterface

__all__ = ["TwoFactorProviderRegistry"]


@final
class TwoFactorProviderRegistry:
    """Finds a provider by the name it was registered under.

    A pending token names the providers it waits on, so whatever prepares a
    provider or checks a code with it finds the provider here by that name.
    The order is the order of registration: the order each provider is asked
    whether the user has its factor, and so the order a pending sign-in
    offers them in.
    """

    __slots__ = ("_providers",)

    def __init__(self, providers: Mapping[str, TwoFactorProviderInterface]) -> None:
        """Record every provider under the name it was registered with.

        Args:
            providers: Every provider, keyed by its name, in the order they are
                offered. Copied, so a mapping changed afterwards changes
                nothing here.
        """
        self._providers: Mapping[str, TwoFactorProviderInterface] = MappingProxyType(
            dict(providers),
        )

    def get_all_providers(self) -> Mapping[str, TwoFactorProviderInterface]:
        """Return every provider, keyed by name, in the order they were registered."""
        return self._providers

    def get_provider(self, provider_name: str) -> TwoFactorProviderInterface:
        """Return the provider registered as ``provider_name``.

        Raises:
            UnknownTwoFactorProviderError: When no provider is registered under
                that name.
        """
        provider = self._providers.get(provider_name)
        if provider is None:
            raise UnknownTwoFactorProviderError(provider_name)
        return provider
