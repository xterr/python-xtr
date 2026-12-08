"""Declaring, on a provider class itself, the name it is registered under and its method."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast

from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.exception import InvalidArgumentError

from .two_factor_provider_declaration import TwoFactorProviderDeclaration

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_security_two_factor.provider.two_factor_provider_interface import (
        TwoFactorProviderInterface,
    )

__all__ = ["TWO_FACTOR_PROVIDER_TAG", "as_two_factor_provider", "two_factor_providers_declared_on"]

TWO_FACTOR_PROVIDER_TAG: Final = "two_factor.provider"
"""The tag a provider's service carries, its name as ``alias`` and the method its proof is
recorded under as ``method`` — both required."""

_PROVIDERS_ATTRIBUTE: Final = "__xtr_two_factor_providers__"
"""Where the declarations a class was made under are recorded, on the class."""


def as_two_factor_provider[ProviderT: "type[TwoFactorProviderInterface]"](
    alias: str,
    *,
    method: str,
) -> Callable[[ProviderT], ProviderT]:
    """Declare the decorated class a provider of the second step, registered as ``alias``.

    For example::

        @as_two_factor_provider("sms", method=AuthenticationMethod.SMS)
        class SmsTwoFactorProvider:
            async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
                ...

    The alias is the name a pending token waits on the provider by;
    ``method`` is the method its proof is recorded under — the one its
    ``get_authentication_method`` returns. The bundle takes the methods a
    second factor is proven by from these declarations, and checks
    ``second_factor_methods`` against them when the application names its
    own; a provider recording its proof under another method fails the step
    as its code is checked. The declaration is only recorded, on the class
    itself rather than in a registry of this module's, so whatever gathers
    providers finds it where it finds the class: the bundle reads it back with
    :func:`two_factor_providers_declared_on` and tags the class's service
    :data:`TWO_FACTOR_PROVIDER_TAG` under the alias and the method, and a test
    declaring one leaves nothing behind for the next. Without a container,
    hand the provider to a
    :class:`~xtr_security_two_factor.provider.two_factor_provider_registry.TwoFactorProviderRegistry`
    under the same name and method.

    Stacked, the decorator declares one class under several names, recorded
    in the order the decorators run — from the one nearest the class outwards.

    Raises:
        InvalidArgumentError: When ``alias`` or ``method`` is empty: a pending
            token names the providers it waits on, and a proof is recorded
            under its method, and an empty one names nothing. Refused where the
            declaration is written rather than when the first sign-in needs it.
            Or when ``method`` is ``pwd``, the method a password records: a
            sign-in proven by its password alone would pass for one that
            proved its second factor too.
    """
    if not alias:
        raise InvalidArgumentError("A two-factor provider is registered under a non-empty alias.")
    if not method:
        raise InvalidArgumentError(
            "A two-factor provider records its proof under a non-empty method.",
        )
    if method == AuthenticationMethod.PASSWORD:
        raise InvalidArgumentError(
            f'The two-factor provider "{alias}" is declared with the method "{method}", the one a '
            "password records: a sign-in proven by its password alone would pass for one that "
            "proved its second factor too.",
        )
    declaration = TwoFactorProviderDeclaration(alias, method)

    def declare(provider: ProviderT) -> ProviderT:
        declared = two_factor_providers_declared_on(provider)
        setattr(provider, _PROVIDERS_ATTRIBUTE, (*declared, declaration))
        return provider

    return declare


def two_factor_providers_declared_on(obj: object) -> tuple[TwoFactorProviderDeclaration, ...]:
    """Return the declarations ``obj`` itself was made a provider under.

    Only what was written on ``obj``, never what a base class carries: a
    subclass of a provider declares nothing until it is decorated too. An
    inherited declaration would have two classes answering to one name, and
    a pending token waiting on whichever was gathered last.
    """
    recorded: object = vars(obj).get(_PROVIDERS_ATTRIBUTE, ()) if hasattr(obj, "__dict__") else ()
    declared = cast("tuple[object, ...]", recorded) if isinstance(recorded, tuple) else ()
    return tuple(item for item in declared if isinstance(item, TwoFactorProviderDeclaration))
