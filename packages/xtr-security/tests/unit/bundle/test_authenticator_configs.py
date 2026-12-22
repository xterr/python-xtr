"""The access-token authenticator configuration validates its extractors."""

from __future__ import annotations

from dataclasses import replace

import pytest
from xtr_dependency_injection import env

from tests.support.environment import resolved
from xtr_security.bundle import (
    AccessTokenConfig,
    FormLoginConfig,
    HttpBasicConfig,
    JsonLoginConfig,
    ServiceTokenHandlerConfig,
)
from xtr_security.exception import InvalidConfigurationError


class _Handler:
    """A stand-in handler class."""


def test_it_defaults_to_the_header_extractor() -> None:
    config = AccessTokenConfig(token_handler=ServiceTokenHandlerConfig(_Handler))

    assert config.token_extractors == ("header",)


def test_it_accepts_the_known_extractors() -> None:
    config = AccessTokenConfig(
        token_handler=ServiceTokenHandlerConfig(_Handler),
        token_extractors=("header", "query", "body"),
    )

    assert config.token_extractors == ("header", "query", "body")


def test_it_defaults_to_no_resource_metadata_and_no_sender_constraint() -> None:
    config = AccessTokenConfig(token_handler=ServiceTokenHandlerConfig(_Handler))

    assert config.resource_metadata_uri is None
    assert config.sender_constraint is None


def test_it_keeps_the_resource_metadata_uri_and_the_sender_constraint_name() -> None:
    config = AccessTokenConfig(
        token_handler=ServiceTokenHandlerConfig(_Handler),
        resource_metadata_uri="/.well-known/oauth-protected-resource",
        sender_constraint="api.constraint",
    )

    assert config.resource_metadata_uri == "/.well-known/oauth-protected-resource"
    assert config.sender_constraint == "api.constraint"


def test_an_http_basic_authenticator_defaults_to_the_secured_realm() -> None:
    config = HttpBasicConfig()

    assert config.realm == "Secured"


def test_an_http_basic_authenticator_keeps_its_realm() -> None:
    config = HttpBasicConfig(realm="api")

    assert config.realm == "api"


def test_an_http_basic_authenticator_needs_a_realm() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = HttpBasicConfig(realm="")


def test_it_refuses_no_extractor() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = AccessTokenConfig(
            token_handler=ServiceTokenHandlerConfig(_Handler),
            token_extractors=(),
        )


def test_it_refuses_an_unknown_extractor() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = AccessTokenConfig(
            token_handler=ServiceTokenHandlerConfig(_Handler),
            token_extractors=("cookie",),  # pyright: ignore[reportArgumentType]  # ty: ignore[invalid-argument-type]  -- a bad name is rejected at runtime
        )


def test_a_form_login_needs_the_path_of_its_page() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = FormLoginConfig(login_path="")


def test_a_form_login_defaults_its_targets_to_the_handlers_own() -> None:
    config = FormLoginConfig(login_path="/login")

    assert config.default_target_path == "/"
    assert config.always_use_default_target_path is False
    assert config.target_path_parameter == "_target_path"
    assert config.use_referer is False
    assert config.failure_path is None
    assert config.failure_path_parameter == "_failure_path"


@pytest.mark.parametrize(
    "setting",
    ["default_target_path", "target_path_parameter", "failure_path", "failure_path_parameter"],
)
def test_a_form_login_refuses_a_target_setting_naming_nothing(setting: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=setting):
        _ = replace(FormLoginConfig(login_path="/login"), **{setting: ""})


def test_a_form_login_default_target_may_be_read_from_the_environment() -> None:
    config = FormLoginConfig(login_path="/login", default_target_path=env("WEB_APP_ORIGIN"))

    built = resolved(config, {"WEB_APP_ORIGIN": "https://app.example.com"})

    assert built.default_target_path == "https://app.example.com"


def test_a_json_login_refuses_a_check_path_that_names_nothing() -> None:
    with pytest.raises(InvalidConfigurationError):
        _ = JsonLoginConfig(check_path="")


def test_an_http_basic_realm_may_be_read_from_the_environment() -> None:
    config = HttpBasicConfig(realm=env("REALM"))

    assert resolved(config, {"REALM": "Shop"}).realm == "Shop"


@pytest.mark.parametrize("setting", ["default_target_path", "failure_path"])
@pytest.mark.parametrize("target", ["home", "//evil.example", "javascript:alert(1)", "/caf\u00e9"])
def test_a_form_login_target_no_redirect_can_carry_is_refused(setting: str, target: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=setting):
        _ = replace(FormLoginConfig(login_path="/login"), **{setting: target})


@pytest.mark.parametrize("setting", ["default_target_path", "failure_path"])
def test_a_form_login_target_read_from_the_environment_waits_for_its_value(setting: str) -> None:
    _ = replace(FormLoginConfig(login_path="/login"), **{setting: env("WEB_APP_ORIGIN")})


@pytest.mark.parametrize("setting", ["default_target_path", "failure_path"])
def test_a_form_login_target_naming_a_parameter_waits_for_its_value(setting: str) -> None:
    _ = replace(FormLoginConfig(login_path="/login"), **{setting: "%app.web_app_home%"})


def test_a_form_login_target_hiding_behind_an_escaped_percent_is_refused() -> None:
    # "%%" is an escaped "%" to the container, not a parameter reference: the
    # value is read as written, and weighed as it is.
    with pytest.raises(InvalidConfigurationError, match="default_target_path"):
        _ = replace(FormLoginConfig(login_path="/login"), default_target_path="javascript:%%x%%")
