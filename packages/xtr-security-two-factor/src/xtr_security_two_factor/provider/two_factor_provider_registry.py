"""The providers an application registered, by the name each is known under."""

from __future__ import annotations

from types import MappingProxyType
from typing import TYPE_CHECKING, final

from xtr_security_two_factor.exception.invalid_argument_error import InvalidArgumentError
from xtr_security_two_factor.exception.two_factor_provider_method_mismatch_error import (
    TwoFactorProviderMethodMismatchError,
)
from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from .two_factor_provider_interface import TwoFactorProviderInterface

__all__ = ["TwoFactorProviderRegistry"]


@final
class TwoFactorProviderRegistry:
    """Finds a provider by the name it was registered under, and the method it is declared with.

    A pending token names the providers it waits on, so whatever prepares a
    provider or checks a code with it finds the provider here by that name.
    The order is the order of registration: the order each provider is asked
    whether the user has its factor, and so the order a pending sign-in
    offers them in.

    Every provider is registered with the method it was declared to record
    its proof under — the one the step weighs a second factor by. The method
    a proof is recorded under is read from here, and a provider whose own
    method is another fails the step rather than record a proof nobody
    declared.
    """

    __slots__ = ("_declared_methods", "_providers")

    def __init__(
        self,
        providers: Mapping[str, TwoFactorProviderInterface],
        *,
        declared_methods: Mapping[str, str],
    ) -> None:
        """Record every provider under the name it was registered with, and its method.

        Args:
            providers: Every provider, keyed by its name, in the order they are
                offered. Copied, so a mapping changed afterwards changes
                nothing here.
            declared_methods: The method each provider was declared to record
                its proof under, keyed by its name.

        Raises:
            InvalidArgumentError: When a provider is registered with no
                declared method, naming it.
        """
        undeclared = [name for name in providers if not declared_methods.get(name)]
        if undeclared:
            raise InvalidArgumentError(
                f'The two-factor provider "{undeclared[0]}" is registered with no method its '
                "proof is recorded under; declare one for every provider.",
            )
        self._providers: Mapping[str, TwoFactorProviderInterface] = MappingProxyType(
            dict(providers),
        )
        self._declared_methods: Mapping[str, str] = MappingProxyType(
            {name: declared_methods[name] for name in providers},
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

    def get_authentication_method(self, provider_name: str) -> str:
        """Return the method a proof of ``provider_name`` is recorded under: the one declared.

        Raises:
            UnknownTwoFactorProviderError: When no provider is registered under
                that name.
            TwoFactorProviderMethodMismatchError: When the provider's own
                method is not the one it was declared with — an
                authentication error, so the step fails closed.
        """
        actual = self.get_provider(provider_name).get_authentication_method()
        declared = self._declared_methods[provider_name]
        if actual != declared:
            raise TwoFactorProviderMethodMismatchError(
                provider_name,
                declared_method=declared,
                actual_method=actual,
            )
        return declared
