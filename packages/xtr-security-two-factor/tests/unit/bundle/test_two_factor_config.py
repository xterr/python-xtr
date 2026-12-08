"""What every firewall's second step shares, and the settings refused as it is written."""

from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from typing import cast

import pytest
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.token.token_interface import TokenInterface
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)

from tests.fixtures.bundle_settings.services import OfficeNetworks
from xtr_security_two_factor.bundle import (
    BackupCodeConfig,
    EnrollmentConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
    TotpCredentialConfig,
    TrustedDeviceConfig,
    TwoFactorConfig,
)
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_it_builds_with_no_arguments() -> None:
    config = TwoFactorConfig()

    assert config.security_tokens == (UsernamePasswordToken, PostAuthenticationToken)
    assert config.ip_whitelist == ()
    assert config.ip_whitelist_provider is None
    assert config.two_factor_condition is None
    assert config.two_factor_provider_decider is None
    assert config.two_factor_token_factory is None
    assert config.recency_requires_second_factor is False
    assert config.second_factor_methods is None
    assert config.persistence is None
    assert config.totp_credential == TotpCredentialConfig()
    assert config.backup_code == BackupCodeConfig()
    assert config.trusted_device == TrustedDeviceConfig()
    assert config.encryption_keys == ()


def test_it_is_frozen() -> None:
    config = TwoFactorConfig()

    with pytest.raises(FrozenInstanceError):
        config.recency_requires_second_factor = True  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point


def test_no_token_class_at_all_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match='"security_tokens"'):
        _ = TwoFactorConfig(security_tokens=())


def test_a_token_class_named_by_something_else_is_refused() -> None:
    named = cast("tuple[type[TokenInterface], ...]", ("UsernamePasswordToken",))

    with pytest.raises(InvalidConfigurationError, match='"security_tokens"'):
        _ = TwoFactorConfig(security_tokens=named)


def test_an_allow_list_and_its_provider_together_are_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match='"ip_whitelist_provider" are both set'):
        _ = TwoFactorConfig(ip_whitelist=("10.0.0.0/8",), ip_whitelist_provider=OfficeNetworks)


@pytest.mark.parametrize(
    "setting",
    [
        "ip_whitelist_provider",
        "two_factor_condition",
        "two_factor_provider_decider",
        "two_factor_token_factory",
    ],
)
def test_a_class_setting_naming_something_else_is_refused(setting: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=f'"{setting}"'):
        _ = replace(TwoFactorConfig(), **{setting: "OfficeNetworks"})


@pytest.mark.parametrize("methods", [(), ("otp", "")])
def test_second_factor_methods_naming_none_or_an_empty_one_are_refused(
    methods: tuple[str, ...],
) -> None:
    with pytest.raises(InvalidConfigurationError, match='"second_factor_methods"'):
        _ = TwoFactorConfig(second_factor_methods=methods)


def test_second_factor_methods_naming_the_method_a_password_records_are_refused() -> None:
    methods = (AuthenticationMethod.ONE_TIME_PASSWORD, AuthenticationMethod.PASSWORD)

    with pytest.raises(InvalidConfigurationError, match='"second_factor_methods"') as refused:
        _ = TwoFactorConfig(second_factor_methods=methods)

    assert '"pwd"' in str(refused.value)


def test_a_persistence_is_kept() -> None:
    for persistence in (InMemoryPersistenceConfig(), OrmPersistenceConfig()):
        assert TwoFactorConfig(persistence=persistence).persistence is persistence


def test_a_persistence_that_is_none_of_the_places_is_refused() -> None:
    named = cast("InMemoryPersistenceConfig", cast("object", "in_memory"))

    with pytest.raises(InvalidConfigurationError, match='"persistence"'):
        _ = TwoFactorConfig(persistence=named)


def test_the_encryption_keys_are_kept_in_order() -> None:
    config = TwoFactorConfig(encryption_keys=("new-key", "old-key"))

    assert config.encryption_keys == ("new-key", "old-key")


def test_one_string_for_every_encryption_key_is_refused() -> None:
    named = cast("tuple[str, ...]", cast("object", "new-key"))

    with pytest.raises(InvalidConfigurationError, match='"encryption_keys" takes a tuple'):
        _ = TwoFactorConfig(encryption_keys=named)


def test_the_encryption_keys_are_left_out_of_its_text_form() -> None:
    reading = repr(TwoFactorConfig(encryption_keys=("a-key-nobody-may-read",)))

    assert "a-key-nobody-may-read" not in reading
    assert "encryption_keys" not in reading


def test_the_enrolment_routes_are_off_by_default() -> None:
    assert TwoFactorConfig().enrollment == EnrollmentConfig()


def test_the_enrolment_routes_without_a_recent_second_factor_are_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        _ = TwoFactorConfig(enrollment=EnrollmentConfig(enabled=True))

    assert "enrollment.enabled" in str(refused.value)
    assert "recency_requires_second_factor" in str(refused.value)


def test_the_enrolment_routes_asking_a_recent_second_factor_build() -> None:
    config = TwoFactorConfig(
        recency_requires_second_factor=True,
        enrollment=EnrollmentConfig(enabled=True),
    )

    assert config.enrollment.enabled is True


def test_the_enrolment_routes_beside_browsers_trusted_on_re_authentication_are_refused() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        _ = TwoFactorConfig(
            recency_requires_second_factor=True,
            enrollment=EnrollmentConfig(enabled=True),
            trusted_device=TrustedDeviceConfig(honored_on_re_authentication=True),
        )

    assert "enrollment.enabled" in str(refused.value)
    assert "trusted_device.honored_on_re_authentication" in str(refused.value)
