"""The providers an application registered, by the name each is known under."""

from __future__ import annotations

import pytest
from xtr_security_core.exception import AuthenticationError

from tests.support.providers import FakeProvider
from xtr_security_two_factor.exception import (
    InvalidArgumentError,
    TwoFactorProviderMethodMismatchError,
)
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

    registry = TwoFactorProviderRegistry(
        {"totp": totp, "backup_code": backup_code},
        declared_methods={"totp": "otp", "backup_code": "otp"},
    )

    assert list(registry.get_all_providers().items()) == [
        ("totp", totp),
        ("backup_code", backup_code),
    ]


def test_it_finds_a_provider_by_the_name_it_was_registered_under() -> None:
    backup_code = FakeProvider()

    registry = TwoFactorProviderRegistry(
        {"totp": FakeProvider(), "backup_code": backup_code},
        declared_methods={"totp": "otp", "backup_code": "otp"},
    )

    assert registry.get_provider("backup_code") is backup_code


def test_a_name_no_provider_was_registered_under_is_refused_naming_it() -> None:
    registry = TwoFactorProviderRegistry({"totp": FakeProvider()}, declared_methods={"totp": "otp"})

    with pytest.raises(UnknownTwoFactorProviderError) as raised:
        _ = registry.get_provider("email")

    assert raised.value.provider_name == "email"


def test_a_mapping_changed_after_registration_changes_nothing() -> None:
    providers: dict[str, TwoFactorProviderInterface] = {"totp": FakeProvider()}
    registry = TwoFactorProviderRegistry(providers, declared_methods={"totp": "otp"})

    providers["email"] = FakeProvider()

    assert list(registry.get_all_providers()) == ["totp"]


def test_a_provider_registered_with_no_declared_method_is_refused_naming_it() -> None:
    with pytest.raises(InvalidArgumentError, match='"sms"'):
        _ = TwoFactorProviderRegistry(
            {"totp": FakeProvider(), "sms": FakeProvider(method="sms")},
            declared_methods={"totp": "otp"},
        )


def test_the_method_a_provider_records_its_proof_under_is_the_one_declared() -> None:
    registry = TwoFactorProviderRegistry(
        {"sms": FakeProvider(method="sms")},
        declared_methods={"sms": "sms"},
    )

    assert registry.get_authentication_method("sms") == "sms"


def test_a_provider_recording_another_method_than_declared_fails_the_step_naming_both() -> None:
    registry = TwoFactorProviderRegistry(
        {"sms": FakeProvider(method="otp")},
        declared_methods={"sms": "sms"},
    )

    with pytest.raises(TwoFactorProviderMethodMismatchError) as refused:
        _ = registry.get_authentication_method("sms")

    assert isinstance(refused.value, AuthenticationError)
    assert (
        refused.value.provider_name,
        refused.value.declared_method,
        refused.value.actual_method,
    ) == ("sms", "sms", "otp")
    assert all(name in str(refused.value) for name in ('"sms"', '"otp"'))


def test_the_method_of_a_name_no_provider_was_registered_under_is_refused() -> None:
    registry = TwoFactorProviderRegistry({"totp": FakeProvider()}, declared_methods={"totp": "otp"})

    with pytest.raises(UnknownTwoFactorProviderError):
        _ = registry.get_authentication_method("email")
