"""Offering the tagged providers and conditions to the registries, and what is refused."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_dependency_injection import Kernel

from tests.fixtures.tagged_services.bundles import (
    MethodlessProviderBundle,
    NamelessProviderBundle,
    PasswordMethodProviderBundle,
    TwiceTaggedProviderBundle,
)
from tests.fixtures.tagged_services.decorated_condition import (
    CountedCondition,
    CountingCondition,
)
from tests.support.sign_in import a_context
from xtr_security_two_factor import TwoFactorConditionRegistry, TwoFactorProviderRegistry
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.bundle._tagged_services import provider_qualifier
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.tagged_services"


def _kernel(*modules: str, bundles: tuple[type[AnyBundle], ...] = ()) -> Kernel:
    """Return a kernel scanning the fixture's ``modules`` alone, listing ``bundles`` too."""
    return Kernel(
        _FIXTURE,
        env="test",
        bundles={TwoFactorBundle: {"all": True}, **{bundle: {"all": True} for bundle in bundles}},
        resources=tuple(f"{_FIXTURE}.{module}" for module in modules),
    )


def test_a_provider_is_offered_under_a_qualifier_its_name_gives_it() -> None:
    assert provider_qualifier("totp") == "two_factor.provider.totp"


def test_a_provider_tagged_with_no_name_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="SilentProvider") as refused:
        _ = _kernel(bundles=(NamelessProviderBundle,)).build()

    assert "alias=<name>" in str(refused.value)


def test_a_provider_tagged_with_no_method_is_refused_naming_its_service_and_name() -> None:
    with pytest.raises(InvalidConfigurationError, match="SilentProvider") as refused:
        _ = _kernel(bundles=(MethodlessProviderBundle,)).build()

    assert '"sms"' in str(refused.value)
    assert "method=<method>" in str(refused.value)


def test_a_provider_tagged_with_the_method_a_password_records_is_refused_naming_it() -> None:
    with pytest.raises(InvalidConfigurationError, match="SilentProvider") as refused:
        _ = _kernel(bundles=(PasswordMethodProviderBundle,)).build()

    assert '"sms"' in str(refused.value)
    assert '"pwd"' in str(refused.value)


def test_two_providers_answering_to_one_name_are_refused_both_named() -> None:
    with pytest.raises(InvalidConfigurationError, match='"sms"') as refused:
        _ = _kernel("same_name").build()

    assert "SmsProvider" in str(refused.value)
    assert "OtherSmsProvider" in str(refused.value)


async def test_a_provider_tagged_twice_under_one_name_is_one_provider() -> None:
    async with await _kernel(bundles=(TwiceTaggedProviderBundle,)).boot() as booted:
        registry = await booted.container.get(TwoFactorProviderRegistry)

    assert list(registry.get_all_providers()) == ["sms"]


async def test_a_decorated_condition_is_asked_once_through_its_decoration() -> None:
    async with await _kernel("decorated_condition").boot() as booted:
        registry = await booted.container.get(TwoFactorConditionRegistry)
        started = await registry.should_perform_two_factor_authentication(a_context())
        condition = await booted.container.get(CountedCondition)

    assert started
    assert isinstance(condition, CountingCondition)
    assert condition.inner.asked == 1
