"""The refusals a firewall's second step is checked against, one at a time."""

from __future__ import annotations

import pytest
from xtr_security.bundle import FirewallConfig, FormLoginConfig, JsonLoginConfig

from xtr_security_two_factor.bundle import TwoFactorAuthenticatorConfig
from xtr_security_two_factor.bundle._refusals import (
    refuse_a_second_step_on_a_stateless_firewall,
    refuse_an_unchecked_forgery_token,
    refuse_throttling_without_storage,
)
from xtr_security_two_factor.exception import InvalidConfigurationError


def _firewall(*authenticators: object, stateless: bool = False) -> FirewallConfig:
    return FirewallConfig(pattern=r"^/", stateless=stateless, authenticators=authenticators)


def test_a_step_on_a_stateless_firewall_is_refused_naming_the_firewall() -> None:
    firewall = _firewall(JsonLoginConfig(), TwoFactorAuthenticatorConfig(), stateless=True)

    with pytest.raises(InvalidConfigurationError, match=r'firewall "api".*stateless=False'):
        refuse_a_second_step_on_a_stateless_firewall("api", firewall)


def test_a_step_on_a_stateful_firewall_is_let_be() -> None:
    firewall = _firewall(FormLoginConfig(login_path="/login"), TwoFactorAuthenticatorConfig())

    refuse_a_second_step_on_a_stateless_firewall("main", firewall)


def test_counting_codes_with_no_storage_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match='"throttling"'):
        refuse_throttling_without_storage(
            "main",
            TwoFactorAuthenticatorConfig(),
            storage_registered=False,
        )


def test_counting_codes_in_a_registered_storage_is_let_be() -> None:
    refuse_throttling_without_storage(
        "main",
        TwoFactorAuthenticatorConfig(),
        storage_registered=True,
    )


def test_counting_nothing_needs_no_storage() -> None:
    refuse_throttling_without_storage(
        "main",
        TwoFactorAuthenticatorConfig(throttling=None),
        storage_registered=False,
    )


def test_a_forgery_token_no_login_form_of_the_firewall_carries_is_refused() -> None:
    step = TwoFactorAuthenticatorConfig(enable_csrf=True)
    firewall = _firewall(FormLoginConfig(login_path="/login"), step)

    with pytest.raises(InvalidConfigurationError, match="enable_csrf=True on the firewall's"):
        refuse_an_unchecked_forgery_token("main", firewall, step)


def test_a_forgery_token_beside_a_json_login_alone_is_refused() -> None:
    step = TwoFactorAuthenticatorConfig(enable_csrf=True)
    firewall = _firewall(JsonLoginConfig(), step)

    with pytest.raises(InvalidConfigurationError, match="FormLoginConfig"):
        refuse_an_unchecked_forgery_token("main", firewall, step)


def test_a_forgery_token_a_login_form_of_the_firewall_also_carries_is_let_be() -> None:
    step = TwoFactorAuthenticatorConfig(enable_csrf=True)
    firewall = _firewall(FormLoginConfig(login_path="/login", enable_csrf=True), step)

    refuse_an_unchecked_forgery_token("main", firewall, step)


def test_a_code_form_carrying_no_forgery_token_is_let_be() -> None:
    step = TwoFactorAuthenticatorConfig()
    firewall = _firewall(FormLoginConfig(login_path="/login"), step)

    refuse_an_unchecked_forgery_token("main", firewall, step)
