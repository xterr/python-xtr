"""Telling whether a configuration may name a value as a redirect target."""

from __future__ import annotations

import pytest
from xtr_dependency_injection import env

from xtr_security.bundle import is_configured_redirect_target


@pytest.mark.parametrize("value", ["/", "/after", "https://app.example.com", "/a%%b"])
def test_a_path_or_an_absolute_web_url_may_be_named(value: str) -> None:
    assert is_configured_redirect_target(value) is True


@pytest.mark.parametrize("value", ["after", "//evil.example", "javascript:alert(1)", "/caf\u00e9"])
def test_a_value_no_redirect_can_carry_may_not_be_named(value: str) -> None:
    assert is_configured_redirect_target(value) is False


@pytest.mark.parametrize("value", ["%app.home%", "/accounts/%app.tenant%/home"])
def test_a_value_naming_a_parameter_waits_for_the_container(value: str) -> None:
    assert is_configured_redirect_target(value) is True


def test_a_value_read_from_the_environment_waits_for_the_container() -> None:
    assert is_configured_redirect_target(env("WEB_APP_HOME")) is True


def test_an_escaped_percent_names_no_parameter() -> None:
    assert is_configured_redirect_target("javascript:%%x%%") is False


@pytest.mark.parametrize("value", [8080, None, b"/after"])
def test_a_value_that_is_no_string_may_not_be_named(value: object) -> None:
    assert is_configured_redirect_target(value) is False
