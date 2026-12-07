"""The providers an application registered, by the name each is known under."""

from __future__ import annotations

import pytest

from tests.support.providers import FakeProvider
from xtr_security_two_factor.exception.unknown_two_factor_provider_error import (
    UnknownTwoFactorProviderError,
)
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)


def test_it_lists_every_provider_in_the_order_they_were_registered() -> None:
    totp, backup_code = FakeProvider(), FakeProvider()

    registry = TwoFactorProviderRegistry({"totp": totp, "backup_code": backup_code})

    assert list(registry.get_all_providers().items()) == [
        ("totp", totp),
        ("backup_code", backup_code),
    ]


def test_it_finds_a_provider_by_the_name_it_was_registered_under() -> None:
    backup_code = FakeProvider()

    registry = TwoFactorProviderRegistry({"totp": FakeProvider(), "backup_code": backup_code})

    assert registry.get_provider("backup_code") is backup_code


def test_a_name_no_provider_was_registered_under_is_refused_naming_it() -> None:
    registry = TwoFactorProviderRegistry({"totp": FakeProvider()})

    with pytest.raises(UnknownTwoFactorProviderError) as raised:
        _ = registry.get_provider("email")

    assert raised.value.provider_name == "email"


def test_a_mapping_changed_after_registration_changes_nothing() -> None:
    providers: dict[str, TwoFactorProviderInterface] = {"totp": FakeProvider()}
    registry = TwoFactorProviderRegistry(providers)

    providers["email"] = FakeProvider()

    assert list(registry.get_all_providers()) == ["totp"]
