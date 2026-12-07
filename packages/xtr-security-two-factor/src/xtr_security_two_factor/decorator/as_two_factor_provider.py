"""Declaring, on a provider class itself, the name it is registered under."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

from xtr_security_core.exception import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_security_two_factor.provider.two_factor_provider_interface import (
        TwoFactorProviderInterface,
    )

__all__ = ["TWO_FACTOR_PROVIDER_TAG", "as_two_factor_provider", "two_factor_providers_declared_on"]

TWO_FACTOR_PROVIDER_TAG: Final = "two_factor.provider"
"""The tag a declared provider's service carries, its name under the tag's ``alias``."""

_PROVIDERS_ATTRIBUTE: Final = "__xtr_two_factor_providers__"
"""Where the names a class was declared a provider under are recorded, on the class."""


def as_two_factor_provider[ProviderT: "type[TwoFactorProviderInterface]"](
    alias: str,
) -> Callable[[ProviderT], ProviderT]:
    """Declare the decorated class a provider of the second step, registered as ``alias``.

    For example::

        @as_two_factor_provider("sms")
        class SmsTwoFactorProvider:
            async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
                ...

    The alias is the name a pending token waits on the provider by. The
    declaration is only recorded, on the class itself rather than in a
    registry of this module's, so whatever gathers providers finds it where
    it finds the class: the bundle reads it back with
    :func:`two_factor_providers_declared_on` and tags the class's service
    :data:`TWO_FACTOR_PROVIDER_TAG` under the alias, and a test declaring one
    leaves nothing behind for the next. Without a container, hand the
    provider to a
    :class:`~xtr_security_two_factor.provider.two_factor_provider_registry.TwoFactorProviderRegistry`
    under the same name.

    Stacked, the decorator declares one class under several names, recorded
    in the order the decorators run — from the one nearest the class outwards.

    Raises:
        InvalidArgumentError: When ``alias`` is empty: a pending token names
            the providers it waits on, and an empty name names none. Refused
            where the declaration is written rather than when the first
            sign-in needs it.
    """
    if not alias:
        raise InvalidArgumentError("A two-factor provider is registered under a non-empty alias.")

    def declare(provider: ProviderT) -> ProviderT:
        declared = two_factor_providers_declared_on(provider)
        setattr(provider, _PROVIDERS_ATTRIBUTE, (*declared, alias))
        return provider

    return declare


def two_factor_providers_declared_on(obj: object) -> tuple[str, ...]:
    """Return the names ``obj`` itself was declared a provider under.

    Only what was written on ``obj``, never what a base class carries: a
    subclass of a provider declares nothing until it is decorated too. An
    inherited declaration would have two classes answering to one name, and
    a pending token waiting on whichever was gathered last.
    """
    recorded: object = vars(obj).get(_PROVIDERS_ATTRIBUTE, ()) if hasattr(obj, "__dict__") else ()
    declared = cast("tuple[object, ...]", recorded) if isinstance(recorded, tuple) else ()
    return tuple(alias for alias in declared if isinstance(alias, str))
