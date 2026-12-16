from __future__ import annotations

import pytest

from xtr_gotenberg.bundle._chromium_options_config import ChromiumOptionsConfig
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import Cookie

_PLANTED = "planted-secret"


@pytest.mark.parametrize("delay", ["2s", "1m30s", "0", ""])
def test_a_wait_delay_gotenberg_reads_is_taken(delay: str) -> None:
    assert ChromiumOptionsConfig(wait_delay=delay).wait_delay == delay


@pytest.mark.parametrize("delay", ["2", "soon", "2 s"])
def test_a_wait_delay_that_is_no_duration_is_refused(delay: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"wait_delay .* must be a duration"):
        _ = ChromiumOptionsConfig(wait_delay=delay)


def test_the_extra_headers_are_kept_out_of_its_repr() -> None:
    config = ChromiumOptionsConfig(extra_http_headers={"Authorization": _PLANTED})

    assert _PLANTED not in repr(config)


def test_the_cookies_are_kept_out_of_its_repr() -> None:
    config = ChromiumOptionsConfig(cookies=(Cookie("session", _PLANTED, "example.com"),))

    assert _PLANTED not in repr(config)
