"""Offering the providers and the conditions the container holds to the step's registries.

A provider is a service tagged :data:`~xtr_security_two_factor.decorator.TWO_FACTOR_PROVIDER_TAG`
under the name a pending token waits on it by and the method its proof is
recorded under; a condition is a service tagged
:data:`TWO_FACTOR_CONDITION_TAG`. Once every bundle and the application have
registered theirs, each is aliased under its interface with a qualifier of its
own, and the registry building them is handed those qualifiers in the order the
services were registered: it builds them when it is built, and is never handed
the container.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,
)
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.decorator.as_two_factor_provider import TWO_FACTOR_PROVIDER_TAG
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceKey

__all__ = [
    "TWO_FACTOR_CONDITION_TAG",
    "offer_conditions",
    "offer_providers",
    "provider_qualifier",
]

TWO_FACTOR_CONDITION_TAG: Final = "two_factor.condition"
"""The tag a condition's service carries to be asked whether a second step starts.

A service whose class derives from
:class:`~xtr_security_two_factor.condition.TwoFactorConditionInterface` carries it
without being told; a bundle tagging one explicitly writes
``services.set(OfficeHoursCondition).add_tag(TWO_FACTOR_CONDITION_TAG)``.
"""

#: What the qualifier a provider is offered to the registry under starts with,
#: its name following.
_PROVIDER_PREFIX: Final = "two_factor.provider."

#: What the qualifier a condition is offered to the registry under starts with,
#: its place following.
_CONDITION_PREFIX: Final = "two_factor.condition."


def provider_qualifier(provider_name: str) -> str:
    """Return the qualifier a provider named ``provider_name`` is offered to the registry under."""
    return f"{_PROVIDER_PREFIX}{provider_name}"


def offer_providers(builder: ContainerBuilder) -> dict[str, str]:
    """Offer every tagged provider to the registry, under the name its tag gives it.

    The providers keep the order their services were registered in: the order
    each is asked whether the user has its factor. A service decorating
    another is offered as the service it decorates, which carries the tag; a
    service tagged twice under one name is offered once. The registry is told
    the method each provider's tag declares, which every tag must name.

    Returns:
        The method each provider offered records its proof under, by its
        name, in the order they are offered.

    Raises:
        InvalidConfigurationError: When a tag names no provider, or no method
            its proof is recorded under, or ``pwd`` — the method a password
            records — or two providers answer to one name.
    """
    offered: dict[str, ServiceKey] = {}
    recorded: dict[str, str] = {}
    for key, attribute_list in builder.find_tagged_service_ids(TWO_FACTOR_PROVIDER_TAG).items():
        service, qualifier = key
        if builder.get_definition(service, qualifier).decorates is not None:
            continue
        for attributes in attribute_list:
            name = _provider_name(key, attributes)
            first = offered.get(name)
            if first == key:
                continue
            if first is not None:
                raise InvalidConfigurationError(
                    f'Two providers of the second step answer to the name "{name}": '
                    f"{_described(first)} and {_described(key)}. A pending token waits on a "
                    "provider by its name, so give each a name of its own.",
                )
            builder.set_alias(
                TwoFactorProviderInterface,
                service,
                alias_qualifier=provider_qualifier(name),
                target_qualifier=qualifier,
            )
            offered[name] = key
            recorded[name] = _provider_method(key, name, attributes)
    _ = builder.get_definition(TwoFactorProviderRegistry).set_argument(
        "provider_methods",
        dict(recorded),
    )
    return recorded


def offer_conditions(builder: ContainerBuilder) -> None:
    """Offer every tagged condition to the registry, after its built-in ones.

    The conditions keep the order their services were registered in. A
    service decorating another is asked as the service it decorates, which
    carries the tag.
    """
    qualifiers: list[str] = []
    for service, qualifier in builder.find_tagged_service_ids(TWO_FACTOR_CONDITION_TAG):
        if builder.get_definition(service, qualifier).decorates is not None:
            continue
        offered = f"{_CONDITION_PREFIX}{len(qualifiers)}"
        builder.set_alias(
            TwoFactorConditionInterface,
            service,
            alias_qualifier=offered,
            target_qualifier=qualifier,
        )
        qualifiers.append(offered)
    _ = builder.get_definition(TwoFactorConditionRegistry).set_argument(
        "condition_qualifiers",
        tuple(qualifiers),
    )


def _provider_name(key: ServiceKey, attributes: dict[str, object]) -> str:
    """Return the name a provider's tag gives it.

    Raises:
        InvalidConfigurationError: When the tag names none.
    """
    name = attributes.get("alias")
    if not isinstance(name, str) or name == "":
        raise InvalidConfigurationError(
            f'{_described(key)} is tagged "{TWO_FACTOR_PROVIDER_TAG}" with no name; tag it with '
            "alias=<name>, the name a pending token waits on it by — or declare its class with "
            "@as_two_factor_provider(<name>, method=<method>).",
        )
    return name


def _provider_method(key: ServiceKey, name: str, attributes: dict[str, object]) -> str:
    """Return the method a provider's tag declares its proof is recorded under.

    Raises:
        InvalidConfigurationError: When the tag names none, naming the
            service and the provider's name; or names ``pwd``, the method a
            password records.
    """
    method = attributes.get("method")
    if not isinstance(method, str) or method == "":
        raise InvalidConfigurationError(
            f'{_described(key)} is tagged "{TWO_FACTOR_PROVIDER_TAG}" as "{name}" with no method '
            "its proof is recorded under; tag it with method=<method>, the one its "
            "get_authentication_method returns — or declare its class with "
            f'@as_two_factor_provider("{name}", method=<method>).',
        )
    if method == AuthenticationMethod.PASSWORD:
        raise InvalidConfigurationError(
            f'{_described(key)} is tagged "{TWO_FACTOR_PROVIDER_TAG}" as "{name}" with the method '
            f'"{method}", the one a password records: a sign-in proven by its password alone '
            "would pass for one that proved its second factor too. Tag it with the method its "
            "get_authentication_method returns, one no first factor records.",
        )
    return method


def _described(key: ServiceKey) -> str:
    """Return how a refusal names the service registered under ``key``."""
    service, qualifier = key
    return service.__qualname__ + ("" if qualifier is None else f"[{qualifier!r}]")
