"""How the options endpoints count each client."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.bundle.options_throttling_config import OptionsThrottlingConfig
from xtr_security_webauthn.exception import InvalidConfigurationError


def test_sixty_requests_a_minute_by_default_and_no_secret() -> None:
    config = OptionsThrottlingConfig()

    assert (config.secret, config.limit, config.interval) == (None, 60, "1 minute")


def test_its_text_form_shows_no_secret() -> None:
    assert "hidden" not in repr(OptionsThrottlingConfig(secret="hidden"))


@pytest.mark.parametrize("limit", [0, -1])
def test_a_limit_counting_nothing_is_refused_naming_the_setting(limit: int) -> None:
    with pytest.raises(InvalidConfigurationError, match=r"options_throttling\.limit"):
        _ = OptionsThrottlingConfig(limit=limit)


def test_an_interval_naming_nothing_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=r"options_throttling\.interval"):
        _ = OptionsThrottlingConfig(interval="")
