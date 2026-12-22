"""A firewall's second sign-in step, described as inert data."""

from __future__ import annotations

from dataclasses import replace

import pytest
from xtr_dependency_injection import env

from xtr_security_two_factor.bundle.two_factor_authenticator_config import (
    TwoFactorAuthenticatorConfig,
)
from xtr_security_two_factor.bundle.two_factor_throttling_config import TwoFactorThrottlingConfig
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_it_builds_with_no_argument() -> None:
    config = TwoFactorAuthenticatorConfig()

    assert config.check_path == "/2fa_check"
    assert config.auth_form_path == "/2fa"


def test_the_code_form_is_submitted_by_post_alone_unless_told_otherwise() -> None:
    assert TwoFactorAuthenticatorConfig().post_only is True


def test_a_code_proves_one_factor_unless_every_one_is_asked_for() -> None:
    assert TwoFactorAuthenticatorConfig().multi_factor is False


def test_the_step_answers_with_redirects_unless_told_to_answer_in_json() -> None:
    assert TwoFactorAuthenticatorConfig().json is False


def test_the_second_factors_are_kept_in_the_default_realm_unless_told_otherwise() -> None:
    assert TwoFactorAuthenticatorConfig().realm == "default"


def test_the_codes_are_throttled_unless_told_otherwise() -> None:
    assert TwoFactorAuthenticatorConfig().throttling == TwoFactorThrottlingConfig()


def test_the_throttling_can_be_turned_off() -> None:
    assert TwoFactorAuthenticatorConfig(throttling=None).throttling is None


def test_the_default_answers_are_used_unless_the_application_names_its_own() -> None:
    config = TwoFactorAuthenticatorConfig()

    assert config.success_handler is None
    assert config.failure_handler is None
    assert config.authentication_required_handler is None


@pytest.mark.parametrize(
    "setting",
    [
        "check_path",
        "auth_form_path",
        "default_target_path",
        "auth_code_parameter_name",
        "trusted_parameter_name",
        "csrf_parameter",
        "csrf_token_id",
        "realm",
    ],
)
def test_a_setting_naming_nothing_is_refused_by_name(setting: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=f'"{setting}"'):
        _ = replace(TwoFactorAuthenticatorConfig(), **{setting: ""})


@pytest.mark.parametrize("lifetime", [0, -1])
def test_a_pending_lifetime_below_a_second_is_refused(lifetime: int) -> None:
    with pytest.raises(InvalidConfigurationError, match='"pending_lifetime"'):
        _ = TwoFactorAuthenticatorConfig(pending_lifetime=lifetime)


def test_it_is_immutable() -> None:
    config = TwoFactorAuthenticatorConfig()

    with pytest.raises(AttributeError):
        config.check_path = "/elsewhere"  # pyright: ignore[reportAttributeAccessIssue]  # ty: ignore[invalid-assignment] -- the refusal is what is tested


@pytest.mark.parametrize("target", ["home", "//evil.example", "javascript:alert(1)", "/caf\u00e9"])
def test_a_default_target_no_redirect_can_carry_is_refused(target: str) -> None:
    with pytest.raises(InvalidConfigurationError, match="default_target_path"):
        _ = TwoFactorAuthenticatorConfig(default_target_path=target)


def test_a_default_target_read_from_the_environment_waits_for_its_value() -> None:
    _ = TwoFactorAuthenticatorConfig(default_target_path=env("WEB_APP_ORIGIN"))


def test_a_default_target_naming_a_parameter_waits_for_its_value() -> None:
    _ = TwoFactorAuthenticatorConfig(default_target_path="%app.web_app_home%")
