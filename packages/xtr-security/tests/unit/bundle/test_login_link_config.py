"""The login-link configuration: required paths and defaults."""

from __future__ import annotations

from dataclasses import replace

import pytest
from xtr_dependency_injection import env

from tests.support.environment import resolved
from xtr_security.bundle import LoginLinkConfig
from xtr_security.exception import InvalidConfigurationError


def test_the_defaults_are_the_link_shape_the_handler_reads() -> None:
    config = LoginLinkConfig(check_path="/login_link", path="/login")

    assert config.lifetime == 600
    assert config.check_post_only is False
    assert tuple(config.signature_properties) == ("password",)
    assert config.secret is None
    assert config.success_handler is None
    assert config.failure_handler is None
    # Unlimited until the application opts in.
    assert config.max_uses is None


@pytest.mark.parametrize("max_uses", [0, -1])
def test_a_link_usable_no_times_is_refused(max_uses: int) -> None:
    with pytest.raises(InvalidConfigurationError, match="max_uses"):
        _ = LoginLinkConfig(check_path="/login_link", path="/login", max_uses=max_uses)


def test_an_empty_check_path_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="check path"):
        _ = LoginLinkConfig(check_path="", path="/login")


def test_an_empty_link_path_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="path every minted link"):
        _ = LoginLinkConfig(check_path="/login_link", path="")


def test_both_paths_may_be_read_from_the_environment() -> None:
    config = LoginLinkConfig(check_path=env("LINK_CHECK_PATH"), path=env("LINK_PATH"))

    built = resolved(config, {"LINK_CHECK_PATH": "/login_link", "LINK_PATH": "/login"})

    assert (built.check_path, built.path) == ("/login_link", "/login")


def test_the_target_settings_default_to_the_handlers_own() -> None:
    config = LoginLinkConfig(check_path="/login_link", path="/login")

    assert config.login_path == "/login"
    assert config.default_target_path == "/"
    assert config.always_use_default_target_path is False
    assert config.target_path_parameter == "_target_path"
    assert config.use_referer is False
    assert config.failure_path is None
    assert config.failure_path_parameter == "_failure_path"


@pytest.mark.parametrize(
    "setting",
    [
        "login_path",
        "default_target_path",
        "target_path_parameter",
        "failure_path",
        "failure_path_parameter",
    ],
)
def test_a_target_setting_naming_nothing_is_refused(setting: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=setting):
        _ = replace(LoginLinkConfig(check_path="/login_link", path="/login"), **{setting: ""})


def test_the_default_target_may_be_read_from_the_environment() -> None:
    config = LoginLinkConfig(
        check_path="/login_link", path="/login", default_target_path=env("WEB_APP_ORIGIN")
    )

    built = resolved(config, {"WEB_APP_ORIGIN": "https://app.example.com"})

    assert built.default_target_path == "https://app.example.com"


@pytest.mark.parametrize("setting", ["default_target_path", "failure_path"])
@pytest.mark.parametrize("target", ["home", "//evil.example", "javascript:alert(1)", "/caf\u00e9"])
def test_a_link_target_no_redirect_can_carry_is_refused(setting: str, target: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=setting):
        _ = replace(LoginLinkConfig(check_path="/link", path="/login"), **{setting: target})


@pytest.mark.parametrize("setting", ["default_target_path", "failure_path"])
def test_a_link_target_read_from_the_environment_waits_for_its_value(setting: str) -> None:
    _ = replace(
        LoginLinkConfig(check_path="/link", path="/login"), **{setting: env("WEB_APP_ORIGIN")}
    )


@pytest.mark.parametrize("setting", ["default_target_path", "failure_path"])
def test_a_link_target_naming_a_parameter_waits_for_its_value(setting: str) -> None:
    _ = replace(
        LoginLinkConfig(check_path="/link", path="/login"), **{setting: "%app.web_app_home%"}
    )
