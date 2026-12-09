"""How long a ceremony gives the browser, and so how long its options wait."""

from __future__ import annotations

import pytest

from xtr_security_webauthn._timeouts import (
    DEFAULT_TIMEOUT,
    MAX_TIMEOUT,
    MIN_TIMEOUT,
    is_allowed_timeout,
)


def test_the_default_is_five_minutes_within_the_range() -> None:
    assert (MIN_TIMEOUT, DEFAULT_TIMEOUT, MAX_TIMEOUT) == (30_000, 300_000, 600_000)


@pytest.mark.parametrize("timeout", [MIN_TIMEOUT, DEFAULT_TIMEOUT, MAX_TIMEOUT])
def test_a_timeout_within_the_range_is_allowed(timeout: int) -> None:
    assert is_allowed_timeout(timeout)


@pytest.mark.parametrize("timeout", [0, MIN_TIMEOUT - 1, MAX_TIMEOUT + 1])
def test_a_timeout_outside_it_is_not(timeout: int) -> None:
    assert not is_allowed_timeout(timeout)
