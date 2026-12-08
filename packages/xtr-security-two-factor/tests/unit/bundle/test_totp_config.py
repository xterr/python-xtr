"""Codes from an authenticator app as a second factor, described as inert data."""

from __future__ import annotations

import re

import pytest

from xtr_security_two_factor.bundle.totp_config import TotpConfig
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_it_is_off_unless_switched_on() -> None:
    assert not TotpConfig().enabled


def test_its_codes_are_the_shape_every_app_reads_by_default() -> None:
    config = TotpConfig()

    assert (config.algorithm, config.digits, config.period, config.leeway_steps) == (
        "sha1",
        6,
        30,
        1,
    )


def test_it_names_no_issuer_by_default() -> None:
    assert (TotpConfig().issuer, TotpConfig().server_name) == (None, None)


def test_another_hash_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"totp.algorithm"')):
        _ = TotpConfig(algorithm="md5")


@pytest.mark.parametrize("digits", [5, 9])
def test_digits_out_of_range_are_refused_naming_the_setting(digits: int) -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"totp.digits"')):
        _ = TotpConfig(digits=digits)


def test_a_period_of_no_time_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"totp.period"')):
        _ = TotpConfig(period=0)


def test_a_negative_leeway_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"totp.leeway_steps"')):
        _ = TotpConfig(leeway_steps=-1)
