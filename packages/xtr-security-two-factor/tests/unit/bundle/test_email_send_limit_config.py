"""How many codes may be emailed in a window, described as inert data."""

from __future__ import annotations

import re

import pytest

from xtr_security_two_factor.bundle.email_send_limit_config import EmailSendLimitConfig
from xtr_security_two_factor.exception import InvalidConfigurationError


def test_a_window_lasts_an_hour_unless_told_otherwise() -> None:
    assert EmailSendLimitConfig(5).interval == "1 hour"


def test_a_limit_sending_nothing_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape("at least one")):
        _ = EmailSendLimitConfig(0)


def test_a_window_naming_no_span_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="must not be empty"):
        _ = EmailSendLimitConfig(5, interval="")
