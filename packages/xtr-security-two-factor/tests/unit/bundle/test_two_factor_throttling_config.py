"""The throttling of the codes a firewall's second step checks."""

from __future__ import annotations

import pytest

from xtr_security_two_factor.bundle.two_factor_throttling_config import TwoFactorThrottlingConfig
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_five_codes_a_quarter_of_an_hour_are_let_through_unless_told_otherwise() -> None:
    throttling = TwoFactorThrottlingConfig()

    assert (throttling.limit, throttling.interval) == (5, "15 minutes")


def test_no_secret_is_supplied_on_the_applications_behalf() -> None:
    assert TwoFactorThrottlingConfig().secret is None


@pytest.mark.parametrize("limit", [0, -1])
def test_a_limit_accepting_no_code_is_refused_naming_it(limit: int) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"throttling\.limit"):
        _ = TwoFactorThrottlingConfig(limit=limit)


def test_a_window_naming_no_span_is_refused_naming_it() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"throttling\.interval"):
        _ = TwoFactorThrottlingConfig(interval="")
