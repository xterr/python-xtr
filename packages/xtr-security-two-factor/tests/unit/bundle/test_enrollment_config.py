"""The step's enrolment routes, described as inert data."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.bundle import EnrollmentConfig
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_the_routes_are_off_unless_switched_on() -> None:
    config = EnrollmentConfig()

    assert config.enabled is False
    assert config.page == "/account/two-factor"
    assert (config.csrf_token_id, config.csrf_parameter, config.csrf_header) == (
        "two_factor_enrollment",
        "_csrf_token",
        "X-CSRF-Token",
    )
    assert (config.result_lifetime, config.secret_display_lifetime) == (60, 600)


def test_a_page_that_is_no_path_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"enrollment\.page"):
        _ = EnrollmentConfig(page="account")


@pytest.mark.parametrize("page", ["//evil.example/account", "/\\evil.example/account"])
def test_a_page_a_browser_follows_to_another_host_is_refused(page: str) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"enrollment\.page"):
        _ = EnrollmentConfig(page=page)


def test_a_result_lifetime_that_is_not_positive_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"enrollment\.result_lifetime"):
        _ = EnrollmentConfig(result_lifetime=0)


def test_a_secret_display_lifetime_that_is_not_positive_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"enrollment\.secret_display_lifetime"):
        _ = EnrollmentConfig(secret_display_lifetime=0)
