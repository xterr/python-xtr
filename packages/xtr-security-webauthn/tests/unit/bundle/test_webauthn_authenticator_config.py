"""A firewall's passkey sign-in: its paths, its profiles and its answers."""

from __future__ import annotations

from dataclasses import replace

import pytest
from xtr_dependency_injection import env

from xtr_security_webauthn.bundle.options_throttling_config import OptionsThrottlingConfig
from xtr_security_webauthn.bundle.webauthn_authenticator_config import WebauthnAuthenticatorConfig
from xtr_security_webauthn.exception import InvalidConfigurationError


def test_the_defaults_sign_in_on_the_default_profiles_remembering_nothing() -> None:
    config = WebauthnAuthenticatorConfig()

    assert config.options_path == "/login/passkey/options"
    assert config.check_path == "/login/passkey/check"
    assert config.login_path is None
    assert (config.request_profile, config.creation_profile) == ("default", "default")
    assert config.user_verification is None
    assert config.realm == "default"
    assert config.identifier_normalizer is None
    assert config.remember_me is False
    assert config.options_throttling == OptionsThrottlingConfig()
    assert config.default_target_path == "/"
    assert config.always_use_default_target_path is False
    assert (config.success_answer, config.failure_answer) == (None, None)


def test_options_throttling_can_be_switched_off() -> None:
    assert WebauthnAuthenticatorConfig(options_throttling=None).options_throttling is None


@pytest.mark.parametrize(
    ("options_path", "check_path"),
    [
        ("/passkey", "/passkey"),
        ("/passkey", "/passkey/check"),
        ("/passkey/options/", "/passkey/options/check"),
        ("/passkey/check/more", "/passkey/check"),
    ],
    ids=["equal", "check-under-options", "trailing-slash", "options-under-check"],
)
def test_overlapping_options_and_check_paths_are_refused(
    options_path: str, check_path: str
) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"options_path.*check_path"):
        _ = WebauthnAuthenticatorConfig(options_path=options_path, check_path=check_path)


def test_paths_sharing_only_a_prefix_of_text_are_kept() -> None:
    config = WebauthnAuthenticatorConfig(options_path="/passkey", check_path="/passkeys")

    assert config.check_path == "/passkeys"


@pytest.mark.parametrize(
    "setting",
    [
        "options_path",
        "check_path",
        "login_path",
        "realm",
        "request_profile",
        "creation_profile",
        "default_target_path",
    ],
)
def test_a_setting_naming_nothing_is_refused_naming_it(setting: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=setting):
        _ = replace(WebauthnAuthenticatorConfig(), **{setting: ""})


@pytest.mark.parametrize("target", ["home", "//evil.example", "javascript:alert(1)", "/caf\u00e9"])
def test_a_default_target_no_redirect_can_carry_is_refused(target: str) -> None:
    with pytest.raises(InvalidConfigurationError, match="default_target_path"):
        _ = WebauthnAuthenticatorConfig(default_target_path=target)


def test_a_default_target_read_from_the_environment_waits_for_its_value() -> None:
    _ = WebauthnAuthenticatorConfig(default_target_path=env("WEB_APP_ORIGIN"))


def test_a_default_target_naming_a_parameter_waits_for_its_value() -> None:
    _ = WebauthnAuthenticatorConfig(default_target_path="%app.web_app_home%")
