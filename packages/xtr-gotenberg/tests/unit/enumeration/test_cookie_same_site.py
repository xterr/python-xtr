from __future__ import annotations

import pytest

from xtr_gotenberg.enumeration import CookieSameSite


@pytest.mark.parametrize("same_site", list(CookieSameSite))
def test_a_policy_is_sent_as_the_value_chromium_reads(same_site: CookieSameSite) -> None:
    assert f"{same_site}" == same_site.value


def test_a_policy_is_read_back_from_its_value() -> None:
    assert CookieSameSite("None") is CookieSameSite.NONE
