"""Firewalls the second step cannot serve are refused as the application is built.

Each refusal names the firewall and the setting at fault, ahead of anything the
container would otherwise fail on later — or not fail on at all.
"""

from __future__ import annotations

from typing import Final

import pytest
from xtr_dependency_injection import Kernel

from tests.fixtures.refused_firewalls.config import (
    CHECKED_CSRF_ENV,
    LISTED_TWICE_ENV,
    SHARED_CONTEXT_ENV,
    STATELESS_ENV,
    UNCHECKED_CSRF_ENV,
    UNCOUNTED_ENV,
    UNTHROTTLED_ENV,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.exception import InvalidConfigurationError

_FIXTURE: Final = "tests.fixtures.refused_firewalls"


def _built_in(env: str) -> None:
    """Build the fixture's application in ``env``."""
    _ = Kernel(_FIXTURE, env=env, debug=True, bundles={TwoFactorBundle: {"all": True}}).build()


def test_a_firewall_the_step_serves_builds() -> None:
    _built_in("test")


def test_a_firewall_listing_the_step_twice_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match='firewall "main" lists 2'):
        _built_in(LISTED_TWICE_ENV)


def test_a_step_on_a_stateless_firewall_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="stateless=False"):
        _built_in(STATELESS_ENV)


def test_a_step_counting_codes_with_no_storage_is_refused_naming_its_throttling() -> None:
    with pytest.raises(InvalidConfigurationError, match='"throttling"') as refused:
        _built_in(UNCOUNTED_ENV)

    assert "StorageInterface" in str(refused.value)


def test_a_step_counting_nothing_needs_no_storage() -> None:
    _built_in(UNTHROTTLED_ENV)


def test_a_forgery_token_nothing_on_the_firewall_checks_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="enable_csrf") as refused:
        _built_in(UNCHECKED_CSRF_ENV)

    assert "FormLoginConfig" in str(refused.value)


def test_a_forgery_token_the_login_forms_check_also_settles_builds() -> None:
    _built_in(CHECKED_CSRF_ENV)


def test_a_context_a_firewall_without_the_step_shares_is_refused_naming_it() -> None:
    with pytest.raises(InvalidConfigurationError, match='"admin"') as refused:
        _built_in(SHARED_CONTEXT_ENV)

    assert "context_key" in str(refused.value)
